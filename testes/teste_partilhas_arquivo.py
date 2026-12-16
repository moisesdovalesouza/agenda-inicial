"""Etapa 3, passo 3b (1.54.0): arquivos compartilhados. Nuvem falsa (partilhaRpc, gdPedir, odPedir).
Confere: botão de pessoas na linha do arquivo (computador) e "compartilhar com colegas" na ficha (celular); a agenda dá
permissão de leitura no Google Drive (e no OneDrive) para o e-mail do colega e envia tipo 'arquivo' com o link; símbolo
de compartilhado ao lado do nome; Parar tira a permissão (DELETE) e cancela; arquivo que ainda não subiu explica;
quem recebe vê em Arquivos › Compartilhados comigo e abre no Drive.
Uso: python3 -m http.server 8765 na raiz e python3 testes/teste_partilhas_arquivo.py"""
import os, asyncio, tempfile
from playwright.async_api import async_playwright
URL = os.environ.get('AGENDA_URL', 'http://localhost:8765/index.html')
SH = os.environ.get('SHOTS', tempfile.gettempdir()) + '/'
IPH = 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
falhas = []
def ok(c, m):
    print(('OK  ' if c else 'FALHA ') + m)
    if not c: falhas.append(m)
FAKE = """(() => {
  CLOUD.user = { id: 'eu-0000', email: 'eu@x.com' }; cloudSchedule = () => {};
  const joao = { id: 'jo-1', nome: 'João Pereira', email: 'joao@x.com' }, ana = { id: 'an-1', nome: 'Ana Lima', email: 'ana@x.com' };
  PES.lista = [Object.assign({ ambientes: [{ id: 'amb-1', funcao: 'colaborador' }] }, ana), Object.assign({ ambientes: [{ id: 'amb-1', funcao: 'coordenador' }] }, joao)]; PES.em = Date.now();
  window.__db = { ra: { id: 'ra', recebido: true, tipo: 'arquivo', modo: 'compartilhado', estado: 'aceito', ambiente: 'Cagece', pessoa: { id: 'jo-1', nome: 'João Pereira' }, atualizado_em: '2026-12-16T10:00:00Z',
    item: { nome: 'Contrato de PPP', arquivo: 'contrato-ppp.pdf', tamanho: 240000, prov: 'gdrive', url: 'https://drive.google.com/file/d/RX/view', id: 'RX' } } };
  window.__chamadas = []; window.__http = []; let n = 0;
  partilhaRpc = async (acao, d) => { __chamadas.push({ acao, d: JSON.parse(JSON.stringify(d || {})) });
    if (acao === 'caixa') return { agora: new Date().toISOString(), itens: Object.values(__db).map(x => JSON.parse(JSON.stringify(x))) };
    if (acao === 'pessoas') return PES.lista;
    if (acao === 'enviar'){ const r = []; for (const para of [].concat(d.para)){ const pes = PES.lista.find(x => x.id === para);
        const ex = Object.values(__db).find(x => !x.recebido && x.origem_id === d.origem_id && x.pessoa.id === para);
        const x = ex || { id: 'e' + (++n), recebido: false, tipo: d.tipo, modo: 'compartilhado', estado: 'aceito', origem_id: d.origem_id, pessoa: { id: pes.id, nome: pes.nome } };
        x.item = d.item; x.estado = 'aceito'; __db[x.id] = x; r.push(JSON.parse(JSON.stringify(x))); } return { enviados: r }; }
    if (acao === 'cancelar'){ const p = __db[d.id]; p.estado = p.recebido ? 'recusado' : 'cancelado'; return JSON.parse(JSON.stringify(p)); }
    return []; };
  const resp = j => ({ ok: true, json: async () => j });
  gdPedir = async (url, init = {}) => { __http.push({ p: 'g', url, m: init.method || 'GET', body: init.body || '' }); return resp(init.method === 'POST' ? { id: 'perm-' + JSON.parse(init.body).emailAddress } : {}); };
  odPedir = async (url, init = {}) => { __http.push({ p: 'o', url, m: init.method || 'GET', body: init.body || '' }); return resp(init.method === 'POST' ? { value: [{ id: 'odperm-' + JSON.parse(init.body).recipients[0].email }] } : {}); };
  S.files.push({ id: 'F1', name: 'parecer.pdf', title: 'Parecer da PPP', path: 'arquivos/2026-12/parecer.pdf', size: 120000, addedAt: Date.now(), entries: [], nuvem: { prov: 'gdrive', id: 'GD1', url: 'https://drive.google.com/file/d/GD1/view' } });
  S.files.push({ id: 'F2', name: 'planilha.xlsx', path: 'arquivos/2026-12/planilha.xlsx', size: 9000, addedAt: Date.now(), entries: [], nuvem: { prov: 'onedrive', id: 'OD1', url: 'https://onedrive.live.com/x' } });
  S.files.push({ id: 'F3', name: 'foto.jpg', path: 'arquivos/2026-12/foto.jpg', size: 9000, addedAt: Date.now(), entries: [] });
  save(false);
})()"""
async def caso(b, largura, tema):
    cel = largura < 600; tag = f'{"cel" if cel else "pc"}-{tema}'
    ctx = await b.new_context(viewport={'width': largura, 'height': 900}, user_agent=IPH if cel else None, color_scheme=tema, is_mobile=cel, has_touch=cel)
    await ctx.add_init_script("localStorage.setItem('agendaInicial.conta','teste');")
    pg = await ctx.new_page(); erros = []; pg.on('pageerror', lambda e: erros.append(str(e)))
    pg.on('console', lambda m: erros.append(m.text) if m.type == 'error' and 'favicon' not in m.text and 'Failed to load resource' not in m.text else None)
    pg.on('dialog', lambda d: asyncio.ensure_future(d.accept()))
    await pg.goto(URL); await pg.wait_for_timeout(900)
    await pg.evaluate("cloudClient().catch(() => {})"); await pg.wait_for_timeout(300)
    await pg.evaluate(FAKE)
    await pg.evaluate("go('arquivos')"); await pg.wait_for_timeout(400)
    # abrir a janela de compartilhar do F1
    if cel:
        await pg.evaluate("fichaDoc(S.files.find(f => f.id === 'F1'))"); await pg.wait_for_timeout(400)
        ok(await pg.locator('#modal .ficha [data-act="comp-modal"]').count() == 1, f'{tag}: ficha tem "compartilhar com colegas"')
        await pg.locator('#modal .ficha [data-act="comp-modal"]').click()
    else:
        ok(await pg.locator('tr[data-fid="F1"] [data-act="comp-modal"]').count() == 1, f'{tag}: linha do arquivo tem o botão de compartilhar')
        ok(await pg.locator('tr[data-fid="F3"] [data-act="comp-modal"]').count() == 0, f'{tag}: arquivo fora da nuvem sem o botão')
        await pg.locator('tr[data-fid="F1"] [data-act="comp-modal"]').click()
    await pg.wait_for_timeout(400)
    ok(await pg.locator('#modal:not([hidden]) .pick.pes').count() == 2, f'{tag}: janela mostra os 2 colegas')
    ok('Google Drive' in await pg.inner_text('#modal'), f'{tag}: janela explica que abre no Google Drive')
    await pg.screenshot(path=SH + f'comparq-janela-{tag}.png')
    await pg.locator('.pick.pes', has_text='Ana Lima').locator('input').check(); await pg.wait_for_timeout(100)
    await pg.locator('[data-act="comp-ok"]').click(); await pg.wait_for_timeout(600)
    http = await pg.evaluate("__http")
    perm = [h for h in http if h['m'] == 'POST' and '/files/GD1/permissions' in h['url']]
    ok(len(perm) == 1 and 'ana@x.com' in perm[0]['body'] and '"reader"' in perm[0]['body'] and 'sendNotificationEmail=false' in perm[0]['url'], f'{tag}: permissão de leitura no Drive para ana@x.com')
    env = [c for c in await pg.evaluate("__chamadas") if c['acao'] == 'enviar']
    ok(len(env) == 1 and env[0]['d']['tipo'] == 'arquivo' and env[0]['d']['item']['url'].endswith('GD1/view') and env[0]['d']['item']['nome'] == 'Parecer da PPP', f'{tag}: envia o arquivo com o link')
    ok(await pg.evaluate("S.files.find(f => f.id === 'F1').compart.perm['an-1']") == 'perm-ana@x.com', f'{tag}: guarda o id da permissão')
    await pg.evaluate("render(false)"); await pg.wait_for_timeout(300)
    if not cel: ok(await pg.locator('tr[data-fid="F1"] .fcomp').count() == 1, f'{tag}: símbolo de compartilhado ao lado do nome')
    await pg.screenshot(path=SH + f'comparq-tabela-{tag}.png', full_page=True)
    # sem novo pedido de permissão ao reenviar
    await pg.evaluate("S.files.find(f => f.id === 'F1').title = 'Parecer final'; save(false)"); await pg.wait_for_timeout(2300)
    env = [c for c in await pg.evaluate("__chamadas") if c['acao'] == 'enviar']
    perm = [h for h in await pg.evaluate("__http") if h['m'] == 'POST']
    ok(len(env) == 2 and env[1]['d']['item']['nome'] == 'Parecer final' and len(perm) == 1, f'{tag}: mudar o título reenvia sem nova permissão')
    # Parar
    await pg.evaluate("compModal('arquivo', 'F1')"); await pg.wait_for_timeout(300)
    await pg.locator('.compja [data-act="comp-parar"]').click(); await pg.wait_for_timeout(500)
    dels = [h for h in await pg.evaluate("__http") if h['m'] == 'DELETE']
    ok(len(dels) == 1 and dels[0]['url'].endswith('/files/GD1/permissions/perm-ana%40x.com'), f'{tag}: Parar tira a permissão no Drive')
    ok(any(c['acao'] == 'cancelar' for c in await pg.evaluate("__chamadas")), f'{tag}: Parar cancela no banco')
    await pg.evaluate("closeModal()")
    # OneDrive
    await pg.evaluate("compEnviar('arquivo', S.files.find(f => f.id === 'F2'), ['jo-1'])"); await pg.wait_for_timeout(300)
    inv = [h for h in await pg.evaluate("__http") if h['p'] == 'o' and h['url'].endswith('/me/drive/items/OD1/invite')]
    ok(len(inv) == 1 and 'joao@x.com' in inv[0]['body'] and '"read"' in inv[0]['body'] and '"sendInvitation":false' in inv[0]['body'], f'{tag}: OneDrive convida joao@x.com só leitura')
    # fora da nuvem
    await pg.evaluate("compModal('arquivo', 'F3')"); await pg.wait_for_timeout(300)
    t = await pg.inner_text('#modal')
    ok('Google Drive ou OneDrive' in t or 'ainda não subiu' in t, f'{tag}: arquivo fora da nuvem explica')
    await pg.evaluate("closeModal()")
    # quem recebe
    await pg.evaluate("partilhasPuxar()"); await pg.wait_for_timeout(400)
    await pg.evaluate("go('arquivos')"); await pg.wait_for_timeout(400)
    ok(await pg.locator('.compsec .comprow', has_text='Contrato de PPP').count() == 1, f'{tag}: Compartilhados comigo mostra o arquivo')
    await pg.screenshot(path=SH + f'comparq-recebidos-{tag}.png', full_page=True)
    await pg.locator('.comprow', has_text='Contrato de PPP').click(); await pg.wait_for_timeout(400)
    a = pg.locator('.page a.btn.primary', has_text='Abrir no Google Drive')
    ok(await a.count() == 1 and (await a.get_attribute('href')).endswith('RX/view'), f'{tag}: tela do arquivo abre no Google Drive')
    await pg.screenshot(path=SH + f'comparq-ver-{tag}.png', full_page=True)
    ok(not erros, f'{tag}: sem erros {erros[:2]}')
    await ctx.close()
async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        for l, t in [(1440, 'light'), (1440, 'dark'), (390, 'light'), (390, 'dark')]: await caso(b, l, t)
        await b.close()
    print('\n' + ('TUDO OK' if not falhas else f'{len(falhas)} FALHA(S)'))
    raise SystemExit(1 if falhas else 0)
asyncio.run(main())
