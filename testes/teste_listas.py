"""Listas: ações de item no celular (⋯ com folha) e no computador (Alt + setas para mover e mudar de nível).
Uso: python3 -m http.server 8765 na raiz do repositório e python3 testes/teste_listas.py
Capturas em testes/saida/ (fora do repositório, pelo .gitignore, se existir)."""
import os, sys, asyncio
from playwright.async_api import async_playwright
URL = os.environ.get('AGENDA_URL', 'http://localhost:8765/index.html')
SAIDA = os.environ.get('SAIDA', os.path.join(os.path.dirname(__file__), 'saida'))
INIT = "localStorage.setItem('agendaInicial.conta','teste');"
falhas = []
def ok(c, m):
    print(('OK  ' if c else 'FALHA ') + m)
    if not c: falhas.append(m)
MONTA = """(() => { ACT['list-new'](); const l = curList(); l.title = 'Compras';
  l.items = [{id:'a',text:'Arroz',done:false,level:0},{id:'a1',text:'Integral',done:false,level:1},{id:'b',text:'Feijão',done:false,level:0},{id:'c',text:'Café **forte**',done:true,level:0}];
  save(); })()"""
ordem = "curList().items.map(x => x.id + ':' + (x.level||0)).join(' ')"
async def main():
    os.makedirs(SAIDA, exist_ok=True)
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        # ---------- computador ----------
        for tema in ('light', 'dark'):
            ctx = await b.new_context(viewport={'width': 1440, 'height': 900}, color_scheme=tema)
            await ctx.add_init_script(INIT)
            pg = await ctx.new_page(); erros = []
            pg.on('pageerror', lambda e: erros.append(str(e)))
            pg.on('console', lambda m: erros.append(m.text) if m.type == 'error' else None)
            await pg.goto(URL); await pg.wait_for_timeout(800)
            await pg.evaluate(MONTA); await pg.wait_for_timeout(300)
            ok(await pg.locator('#main .check .lmob').count() == 0, f'pc {tema}: sem ⋯ nos itens')
            ok(await pg.locator('.topbar [data-act="li-hide"]').count() == 1, f'pc {tema}: ferramentas da lista na barra de cima')
            if tema == 'light':
                t = pg.locator('#main .check[data-iid="a"] .txt'); await t.click()
                await pg.keyboard.press('Alt+ArrowDown'); await pg.wait_for_timeout(250)
                ok(await pg.evaluate(ordem) == 'b:0 a:0 a1:1 c:0', 'pc: Alt+↓ desce o item com o subitem')
                await pg.keyboard.press('Alt+ArrowUp'); await pg.wait_for_timeout(250)
                ok(await pg.evaluate(ordem) == 'a:0 a1:1 b:0 c:0', 'pc: Alt+↑ sobe de volta')
                t = pg.locator('#main .check[data-iid="b"] .txt'); await t.click()
                await pg.keyboard.press('Alt+ArrowRight'); await pg.wait_for_timeout(250)
                ok(await pg.evaluate(ordem) == 'a:0 a1:1 b:1 c:0', 'pc: Alt+→ põe dentro do de cima')
                ok(await pg.evaluate("document.activeElement.closest('.check')?.dataset.iid") == 'b', 'pc: o foco continua no item')
                await pg.keyboard.press('Alt+ArrowLeft'); await pg.wait_for_timeout(250)
                ok(await pg.evaluate(ordem) == 'a:0 a1:1 b:0 c:0', 'pc: Alt+← volta um nível')
                await pg.keyboard.press('Tab'); await pg.wait_for_timeout(250)
                ok(await pg.evaluate(ordem) == 'a:0 a1:1 b:1 c:0', 'pc: Tab continua funcionando')
                await pg.keyboard.press('Shift+Tab'); await pg.wait_for_timeout(250)
                await pg.locator('#litext').click()
            await pg.screenshot(path=f'{SAIDA}/lista-pc-{tema}.png')
            ok(not erros, f'pc {tema}: sem erros {erros[:2]}')
            await ctx.close()
        # ---------- celular ----------
        iphone = pw.devices['iPhone 13']
        for tema in ('light', 'dark'):
            ctx = await b.new_context(**iphone, color_scheme=tema)
            await ctx.add_init_script(INIT)
            pg = await ctx.new_page(); erros = []
            pg.on('pageerror', lambda e: erros.append(str(e)))
            pg.on('console', lambda m: erros.append(m.text) if m.type == 'error' else None)
            await pg.goto(URL); await pg.wait_for_timeout(800)
            ok(await pg.evaluate("document.documentElement.classList.contains('cel')"), f'cel {tema}: layout de celular')
            await pg.evaluate(MONTA); await pg.wait_for_timeout(300)
            ok(await pg.locator('#main .check .lmob').count() == 4, f'cel {tema}: ⋯ em cada item')
            ok(await pg.locator('#main .check .lmob').first.is_visible(), f'cel {tema}: ⋯ visível')
            ok(await pg.locator('.topbar [data-act="list-folha"]').count() == 1 and await pg.locator('.topbar [data-act="li-hide"]').count() == 0, f'cel {tema}: barra de cima com um ⋯ só')
            larg = await pg.evaluate("document.documentElement.scrollWidth")
            ok(larg <= 390, f'cel {tema}: sem rolagem lateral ({larg})')
            # alinhamento: ⋯ de todas as linhas na mesma coluna
            xs = await pg.evaluate("[...document.querySelectorAll('#main .check .lmob')].map(e => Math.round(e.getBoundingClientRect().right))")
            ok(len(set(xs)) == 1, f'cel {tema}: ⋯ alinhados {xs}')
            await pg.screenshot(path=f'{SAIDA}/lista-cel-{tema}.png')
            await pg.locator('#main .check[data-iid="b"] .lmob').tap(); await pg.wait_for_timeout(400)
            ok(await pg.locator('#folha.facoes').count() == 1, f'cel {tema}: folha de ações do item')
            await pg.screenshot(path=f'{SAIDA}/lista-cel-folha-{tema}.png')
            if tema == 'light':
                ok(await pg.locator('#folha [data-alvo="li-mover"][data-d="1"]').is_disabled() == False, 'cel: Descer disponível para Feijão')
                await pg.locator('#folha [data-alvo="li-mover"][data-d="-1"]').tap(); await pg.wait_for_timeout(400)
                ok(await pg.evaluate(ordem) == 'b:0 a:0 a1:1 c:0', 'cel: Subir leva o item acima do irmão (com subitens do irmão)')
                ok(await pg.locator('#folha').count() == 0, 'cel: folha fecha depois da ação')
                await pg.locator('#main .check[data-iid="b"] .lmob').tap(); await pg.wait_for_timeout(400)
                ok(await pg.locator('#folha [data-alvo="li-mover"][data-d="-1"]').is_disabled(), 'cel: Subir desativado no primeiro')
                ok(await pg.locator('#folha [data-alvo="li-nivel"][data-d="1"]').is_disabled(), 'cel: Pôr dentro desativado sem item acima')
                await pg.locator('#folha [data-alvo="folha-fechar"], .folha-fundo').first.tap(position={'x': 20, 'y': 20}); await pg.wait_for_timeout(400)
                await pg.locator('#main .check[data-iid="a"] .lmob').tap(); await pg.wait_for_timeout(400)
                await pg.locator('#folha [data-alvo="li-nivel"][data-d="1"]').tap(); await pg.wait_for_timeout(400)
                ok(await pg.evaluate(ordem) == 'b:0 a:1 a1:2 c:0', 'cel: Virar subitem leva junto os subitens')
                await pg.locator('#main .check[data-iid="a"] .lmob').tap(); await pg.wait_for_timeout(400)
                await pg.locator('#folha [data-alvo="li-toggle"]').tap(); await pg.wait_for_timeout(400)
                ok(await pg.evaluate("curList().items.filter(x => ['a','a1'].includes(x.id)).every(x => x.done)"), 'cel: Concluir marca o item e os subitens')
                await pg.locator('#main .check[data-iid="b"] .lmob').tap(); await pg.wait_for_timeout(400)
                await pg.locator('#folha [data-alvo="li-sub"]').tap(); await pg.wait_for_timeout(400)
                ok(await pg.evaluate("curList().items.length") == 5, 'cel: Adicionar subitem cria um item')
                ok(await pg.evaluate("!!document.activeElement.closest('.check')"), 'cel: o subitem novo recebe o foco')
                await pg.evaluate("document.activeElement.blur()"); await pg.wait_for_timeout(300)
                ok(await pg.evaluate("curList().items.length") == 4, 'cel: subitem deixado em branco some')
                await pg.locator('#main .check[data-iid="c"] .lmob').tap(); await pg.wait_for_timeout(400)
                await pg.locator('#folha [data-alvo="li-editar"]').tap(); await pg.wait_for_timeout(300)
                ok(await pg.evaluate("document.activeElement.closest('.check')?.dataset.iid") == 'c', 'cel: Editar dá o foco ao texto')
                ok(await pg.locator('#barrafmt').is_visible(), 'cel: barra de formatação aparece ao editar')
                await pg.evaluate("document.activeElement.blur()"); await pg.wait_for_timeout(300)
                # tocar e segurar para editar (como os registros); um toque curto não edita
                cdp = await ctx.new_cdp_session(pg)
                bx = await pg.locator('#main .check[data-iid="b"] .txt').bounding_box()
                pt = [{'x': bx['x'] + 10, 'y': bx['y'] + bx['height'] / 2}]
                await cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': pt}); await pg.wait_for_timeout(80)
                await cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []}); await pg.wait_for_timeout(300)
                ok(await pg.evaluate("!document.activeElement.closest('.check')"), 'cel: toque curto no item não abre a edição')
                ok(await pg.evaluate("document.querySelector('#main .check[data-iid=\"b\"] .txt').contentEditable") == 'false', 'cel: texto do item não editável sem segurar')
                await cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': pt}); await pg.wait_for_timeout(600)
                await cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []}); await pg.wait_for_timeout(300)
                ok(await pg.evaluate("document.activeElement.closest('.check')?.dataset.iid") == 'b', 'cel: tocar e segurar abre a edição do item')
                await pg.keyboard.type(' preto'); await pg.evaluate("document.activeElement.blur()"); await pg.wait_for_timeout(300)
                ok(await pg.evaluate("curList().items.find(x => x.id === 'b').text") == 'Feijão preto', 'cel: texto salvo depois de editar')
                ok(await pg.evaluate("document.querySelector('#main .check[data-iid=\"b\"] .txt').contentEditable") == 'false', 'cel: volta a não editável ao sair')
                # folha da lista
                await pg.locator('.topbar [data-act="list-folha"]').tap(); await pg.wait_for_timeout(400)
                ok(await pg.locator('#folha [data-alvo="li-clear"]').is_enabled(), 'cel: Limpar concluídos disponível')
                await pg.screenshot(path=f'{SAIDA}/lista-cel-folha-lista.png')
                await pg.locator('#folha [data-alvo="li-hide"]').tap(); await pg.wait_for_timeout(400)
                ok(await pg.locator('#main .check.done').count() == 0, 'cel: Ocultar concluídos')
                await pg.locator('.topbar [data-act="list-folha"]').tap(); await pg.wait_for_timeout(400)
                pg.once('dialog', lambda d: asyncio.ensure_future(d.accept()))
                await pg.locator('#folha [data-alvo="list-del"]').tap(); await pg.wait_for_timeout(500)
                ok(await pg.evaluate("!S.lists.some(l => l.title === 'Compras') && ui.view !== 'lista'"), 'cel: Excluir a lista')
            ok(not erros, f'cel {tema}: sem erros {erros[:2]}')
            await ctx.close()
        await b.close()
    print('FALHAS:', len(falhas)); sys.exit(1 if falhas else 0)
asyncio.run(main())
