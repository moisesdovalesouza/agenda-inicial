"""Abrir arquivos no celular pela nuvem (Google Drive e OneDrive) e pesquisar o conteúdo dos que estão só na nuvem.
Sem a pasta Documentos, o arquivo vem da nuvem direto para o leitor da agenda (antes, abria a página do Drive).
Uso: python3 -m http.server 8765 na raiz do repositório e, noutro terminal, python3 testes/teste_nuvem_celular.py"""
import os, asyncio, tempfile, json
from playwright.async_api import async_playwright
SH = os.environ.get('SHOTS', tempfile.gettempdir()) + '/'
URL = os.environ.get('AGENDA_URL', 'http://localhost:8765/index.html')
INIT = "localStorage.setItem('agendaInicial.conta','teste');"
IPH = 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
falhas = []
def ok(c, m):
    print(('OK  ' if c else 'FALHA ') + m)
    if not c: falhas.append(m)

PREPARA = r"""async () => {
  // o cliente do Supabase avisa "sem sessão" ao iniciar e zera CLOUD.user: inicia antes de pôr o usuário de mentira
  try { await cloudClient(); await new Promise(r => setTimeout(r, 300)); } catch(e){}
  CLOUD.user = { id: 'u-teste', email: 'teste@exemplo.com' };
  const agora = Date.now() + 3600e3;
  NUV.tok.gdrive = { access: 'tk-g', expira: agora }; NUV.tok.onedrive = { access: 'tk-o', expira: agora };
  const d = today(), mes = d.slice(0, 7);
  S.files.push(
    { id: 'fg', name: 'Parecer.txt', path: `arquivos/${mes}/Parecer.txt`, size: 40, date: d, addedAt: Date.now(), entries: [], nuvem: { prov: 'gdrive', id: 'g1', url: 'https://drive.google.com/file/d/g1/view' } },
    { id: 'fo', name: 'Planilha.csv', path: `arquivos/${mes}/Planilha.csv`, size: 30, date: d, addedAt: Date.now() - 1000, entries: [], nuvem: { prov: 'onedrive', id: 'o1', url: 'https://onedrive.live.com/?id=o1' } },
    { id: 'fl', name: 'Só no PC.txt', path: `arquivos/${mes}/Só no PC.txt`, size: 10, date: d, addedAt: Date.now() - 2000, entries: [] });
  S.settings.nuvemProv = 'gdrive'; NUV.conectadas = [{ provedor: 'gdrive' }]; NUV.pronto = { gdrive: true };
  ui.view = 'arquivos'; render();
}"""

async def caso(b, largura, tema):
    cel = largura < 600
    ctx = await b.new_context(viewport={'width': largura, 'height': 844 if cel else 900}, user_agent=IPH if cel else None, color_scheme=tema, has_touch=cel, is_mobile=cel)
    await ctx.add_init_script(INIT)
    if not cel:   # no computador, simula "outro computador, sem a pasta" (navegador sem acesso a pastas)
        await ctx.add_init_script("delete window.showDirectoryPicker;")
    p = await ctx.new_page(); erros = []; pedidos = []
    p.on('console', lambda m: erros.append(m.text) if m.type == 'error' else None)
    p.on('pageerror', lambda e: erros.append(str(e)))
    async def gd(r):
        pedidos.append(('gdrive', r.request.headers.get('authorization')))
        await r.fulfill(status=200, content_type='text/plain', body='Parecer sobre a cláusula de reajuste.')
    async def od(r):
        pedidos.append(('onedrive', r.request.headers.get('authorization')))
        await r.fulfill(status=200, content_type='application/json', body=json.dumps({'id': 'o1', '@microsoft.graph.downloadUrl': 'https://dl.exemplo.invalid/o1'}))
    async def dl(r):
        pedidos.append(('download', r.request.headers.get('authorization')))
        await r.fulfill(status=200, content_type='text/csv', body='Nome;Valor\nMedição;1.234,56\n')
    await p.route('https://www.googleapis.com/drive/v3/files/**', gd)
    await p.route('https://graph.microsoft.com/v1.0/me/drive/items/**', od)
    await p.route('https://dl.exemplo.invalid/**', dl)
    # o usuário é de mentira: a nuvem da agenda responde vazio (sem isso, o 401 real do Supabase desconecta a conta no meio do teste)
    await p.route('https://*.supabase.co/**', lambda r: r.fulfill(status=200, content_type='application/json', body='[]'))
    await p.goto(URL); await p.wait_for_timeout(1200)
    await p.evaluate(PREPARA); await p.wait_for_timeout(400)
    tag = f'{largura}-{tema}'

    # Google Drive
    await p.locator('tr[data-fid="fg"] [data-act="f-abrir"]').click(); await p.wait_for_timeout(700)
    ok(await p.locator('#viewer').is_visible(), f'{tag}: leitor abre (não leva para a página do Drive)')
    ok('cláusula de reajuste' in await p.locator('#vbody').inner_text(), f'{tag}: arquivo do Google Drive aparece no leitor')
    ok(('gdrive', 'Bearer tk-g') in pedidos, f'{tag}: baixado do Drive com o acesso da conta')
    ok(await p.locator('#vbar [data-act="v-nuvem"]').count() == 1, f'{tag}: botão "Abrir no Google Drive" no leitor')
    ok(await p.locator('#vbar [data-act="o-open"]').count() == 0, f'{tag}: sem botão de programa do computador')
    await p.screenshot(path=SH + f'nuvem-leitor-{tag}.png')
    await p.locator('#vbar [data-act="v-close"]').click(); await p.wait_for_timeout(300)
    # segunda abertura usa a cópia da memória
    n = len(pedidos); await p.locator('tr[data-fid="fg"] [data-act="f-abrir"]').click(); await p.wait_for_timeout(500)
    ok(len(pedidos) == n and 'reajuste' in await p.locator('#vbody').inner_text(), f'{tag}: reabrir não baixa de novo')
    await p.locator('#vbar [data-act="v-close"]').click(); await p.wait_for_timeout(300)

    # OneDrive (endereço de download, sem o acesso no pedido do arquivo)
    await p.locator('tr[data-fid="fo"] [data-act="f-abrir"]').click(); await p.wait_for_timeout(1200)
    ok('Medição' in await p.locator('#vbody').inner_text(), f'{tag}: arquivo do OneDrive aparece no leitor (planilha)')
    ok(('onedrive', 'Bearer tk-o') in pedidos and ('download', None) in pedidos, f'{tag}: OneDrive pelo endereço de download do Graph')
    await p.locator('#vbar [data-act="v-close"]').click(); await p.wait_for_timeout(300)

    # Arquivo que ainda não subiu
    await p.locator('tr[data-fid="fl"] [data-act="f-abrir"]').click(); await p.wait_for_timeout(600)
    ok('ainda não foi para a nuvem' in await p.locator('#vbody').inner_text(), f'{tag}: arquivo fora da nuvem explica o que fazer')
    await p.screenshot(path=SH + f'nuvem-fora-{tag}.png')
    await p.locator('#vbar [data-act="v-close"]').click(); await p.wait_for_timeout(300)

    # Pesquisa no conteúdo dos arquivos que estão só na nuvem
    await p.evaluate("NUV.cache.clear()")
    await p.locator('#fq').fill('reajuste'); await p.wait_for_timeout(1800)
    ok(await p.locator('#fres tr[data-fid="fg"]').count() == 1, f'{tag}: pesquisa acha pelo conteúdo do arquivo na nuvem')
    ok('no conteúdo' in (await p.locator('#fres').inner_text()).lower(), f'{tag}: trecho marcado "no conteúdo"')
    await p.screenshot(path=SH + f'nuvem-busca-{tag}.png')

    if cel: ok(await p.locator('.banner:has-text("pasta do sistema")').count() == 0, f'{tag}: no celular com a nuvem, sem o aviso da pasta')
    else:
        await p.evaluate("FS.state = 'none'; ui.fq = ''; render()"); await p.wait_for_timeout(300)
        await p.screenshot(path=SH + f'nuvem-aviso-{tag}.png')
        ok(await p.locator('.banner:has-text("Arquivos pela nuvem")').count() == 1, f'{tag}: no computador sem a pasta, aviso de que os arquivos vêm da nuvem')
    ok(not erros, f'{tag}: sem erros no console {erros[:3]}')
    await ctx.close()

async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        for larg in (1440, 390):
            for tema in ('light', 'dark'):
                await caso(b, larg, tema)
        await b.close()
    print('\nFALHAS:', len(falhas)) if falhas else print('\nTUDO OK')
    raise SystemExit(1 if falhas else 0)
asyncio.run(main())
