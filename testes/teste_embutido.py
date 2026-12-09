"""Modo embutido (1.45.0): a Agenda dentro do Termo Inicial. Esconde a navegação própria, manda o menu e o lugar,
obedece ao menu do Termo, segue o tema dele e manda os links do Termo para o próprio Termo.
Uso: python3 -m http.server 8765 na raiz e python3 testes/teste_embutido.py"""
import os, asyncio, tempfile, json
from playwright.async_api import async_playwright
BASE = os.environ.get('AGENDA_BASE', 'http://localhost:8765')
SH = os.environ.get('SHOTS', tempfile.gettempdir()) + '/'
IPH = 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
falhas = []
def ok(c, m):
    print(('OK  ' if c else 'FALHA ') + m)
    if not c: falhas.append(m)
async def caso(b, largura, tema):
    cel = largura < 600; tag = f'{"cel" if cel else "pc"}-{tema}'
    ctx = await b.new_context(viewport={'width': largura, 'height': 844 if cel else 900}, user_agent=IPH if cel else None, is_mobile=cel, has_touch=cel)
    await ctx.add_init_script("localStorage.setItem('agendaInicial.conta','teste');")
    pg = await ctx.new_page(); erros = []
    pg.on('pageerror', lambda e: erros.append(str(e)))
    await pg.add_init_script(f"window.TEMA = '{tema}'")
    await pg.goto(BASE + '/testes/host_emb.html'); await pg.wait_for_timeout(1800)
    fr = pg.frame_locator('#f'); fw = pg.frames[1]
    msgs = await pg.evaluate('window.msgs')
    tipos = [m['tipo'] for m in msgs]
    ok('pronto' in tipos and 'menu' in tipos and 'local' in tipos, f'{tag}: manda pronto, menu e local ({tipos})')
    menu = [m for m in msgs if m['tipo'] == 'menu'][-1]
    ids = [i['id'] for g in menu['grupos'] for i in g['itens']]
    ok('v:hoje' in ids and 'v:futuro' in ids and 'v:config' in ids and 'a:amb-menu' in ids, f'{tag}: itens do menu')
    ok(('a:m-novo' in ids) == cel, f'{tag}: Novo registro só no celular')
    ok(await fw.evaluate("getComputedStyle(document.querySelector('#side')).display") == 'none', f'{tag}: barra lateral própria escondida')
    ok(await fw.evaluate("getComputedStyle(document.querySelector('#tabbar')).display") == 'none', f'{tag}: abas do celular escondidas')
    ok(await fw.evaluate("document.documentElement.dataset.theme") == tema, f'{tag}: tema do Termo')
    # navegação pelo menu do Termo
    await pg.evaluate("enviar({ tipo: 'ir', id: 'v:futuro' })"); await pg.wait_for_timeout(400)
    ok(await fw.evaluate("ui.view") == 'futuro', f'{tag}: ir para Registro futuro')
    msgs = await pg.evaluate('window.msgs')
    ok([m for m in msgs if m['tipo'] == 'local'][-1]['hash'] == '#futuro', f'{tag}: local atualizado')
    m2 = [m for m in msgs if m['tipo'] == 'menu'][-1]
    ok(any(i['id'] == 'v:futuro' and i['ativo'] for g in m2['grupos'] for i in g['itens']), f'{tag}: item ativo no menu')
    n = len(msgs); await fw.evaluate("render()"); await pg.wait_for_timeout(200)
    ok(len([m for m in await pg.evaluate('window.msgs') if m['tipo'] == 'menu']) == len([m for m in msgs if m['tipo'] == 'menu']), f'{tag}: não repete o menu sem mudança')
    # lista
    await fw.evaluate("S.lists.push({ id: 'lx', title: 'Compras', items: [{ id: 'i1', text: 'pão', done: false }] }); save()"); await pg.wait_for_timeout(300)
    await pg.evaluate("enviar({ tipo: 'ir', id: 'l:lx' })"); await pg.wait_for_timeout(300)
    ok(await fw.evaluate("ui.view + ':' + ui.listId") == 'lista:lx', f'{tag}: abre lista')
    # ação: trocar agenda abre o menu de ambientes
    await pg.evaluate("enviar({ tipo: 'ir', id: 'a:amb-menu' })"); await pg.wait_for_timeout(300)
    ok(await fw.evaluate("!!document.querySelector('#fmenu.ambmenu')"), f'{tag}: abre a troca de agenda')
    await fw.evaluate("closeMenu()")
    # mudança de tema no Termo
    await pg.evaluate("enviar({ tipo: 'tema', tema: 'light' })"); await pg.wait_for_timeout(200)
    ok(await fw.evaluate("document.documentElement.dataset.theme") == 'light', f'{tag}: acompanha troca de tema')
    ok(await fw.evaluate("S.settings.theme || 'auto'") == 'auto', f'{tag}: tema do Termo não é gravado')
    # link para o Termo vira navegação no Termo
    await fw.evaluate("""(() => { const a = document.createElement('a'); a.href = 'https://termoinicial.vercel.app/processos/abc?x=1'; a.target = '_blank'; a.id = 'lk'; a.textContent = 'x'; document.querySelector('#main').appendChild(a); })()""")
    await fw.click('#lk'); await pg.wait_for_timeout(300)
    ult = (await pg.evaluate('window.msgs'))[-1]
    ok(ult.get('tipo') == 'abrir-no-termo' and ult.get('caminho') == '/processos/abc?x=1', f'{tag}: link do Termo abre no Termo ({ult})')
    ok(len(pg.context.pages) == 1, f'{tag}: sem aba nova')
    # mensagens de outra origem/fonte são ignoradas
    await fw.evaluate("window.postMessage({ fonte: 'termo', tipo: 'ir', id: 'v:config' }, '*')"); await pg.wait_for_timeout(200)
    ok(await fw.evaluate("ui.view") != 'config', f'{tag}: ignora mensagem que não vem do Termo')
    await pg.evaluate("enviar({ tipo: 'ir', id: 'v:hoje' })"); await pg.wait_for_timeout(400)
    await pg.screenshot(path=SH + f'emb-{tag}.png')
    ok(not erros, f'{tag}: sem erros {erros[:2]}')
    await ctx.close()
async def fora(b):
    ctx = await b.new_context(viewport={'width': 1280, 'height': 900})
    await ctx.add_init_script("localStorage.setItem('agendaInicial.conta','teste');")
    pg = await ctx.new_page(); await pg.goto(BASE + '/index.html?embutido=1'); await pg.wait_for_timeout(1200)
    ok(await pg.evaluate("getComputedStyle(document.querySelector('#side')).display") != 'none', 'fora de uma moldura, ?embutido=1 não esconde nada')
    await pg.goto(BASE + '/index.html#projetos'); await pg.wait_for_timeout(1000)
    ok(await pg.evaluate("ui.view") == 'projetos', 'endereço #projetos abre Projetos')
    await ctx.close()
async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        for l, t in [(1280, 'light'), (1280, 'dark'), (390, 'light'), (390, 'dark')]: await caso(b, l, t)
        await fora(b)
        await b.close()
    print('\n' + ('TUDO OK' if not falhas else f'{len(falhas)} FALHA(S)'))
asyncio.run(main())
