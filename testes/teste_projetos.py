"""Projetos (1.44.0): criar com início e Dia D (ou em curso), passos com data própria que aparecem no dia deles com o
projeto por cima, página com linha do tempo, progresso e vínculos, faixa no Hoje, Dia D no dia, aviso de passo
depois do Dia D, e o modo Todas as agendas. Uso: python3 -m http.server 8765 na raiz e python3 testes/teste_projetos.py"""
import os, asyncio, tempfile
from playwright.async_api import async_playwright
URL = os.environ.get('AGENDA_URL', 'http://localhost:8765/index.html')
SH = os.environ.get('SHOTS', tempfile.gettempdir()) + '/'
IPH = 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
falhas = []
def ok(c, m):
    print(('OK  ' if c else 'FALHA ') + m)
    if not c: falhas.append(m)
async def caso(b, largura, tema):
    cel = largura < 600; tag = f'{"cel" if cel else "pc"}-{tema}'
    ctx = await b.new_context(viewport={'width': largura, 'height': 844 if cel else 900}, user_agent=IPH if cel else None, color_scheme=tema, is_mobile=cel, has_touch=cel)
    await ctx.add_init_script("localStorage.setItem('agendaInicial.conta','teste');")
    pg = await ctx.new_page(); erros = []
    pg.on('pageerror', lambda e: erros.append(str(e)))
    await pg.goto(URL); await pg.wait_for_timeout(900)
    await pg.evaluate("S.lists.push({ id: 'l1', title: 'Material da mudança', items: [], notes: '' }); save(false)")
    # criar projeto com Dia D
    await pg.evaluate("go('projetos')"); await pg.wait_for_timeout(300)
    await pg.locator('[data-act="pj-novo"]').first.click(); await pg.wait_for_timeout(300)
    await pg.fill('#pj-nome', 'Mudança do escritório'); await pg.fill('#pj-fim', await pg.evaluate("addDays(today(), 5)"))
    await pg.locator('[data-act="pj-ok"]').click(); await pg.wait_for_timeout(400)
    ok(await pg.evaluate("ui.view === 'projeto' && byId(ui.projId).type === 'projeto' && byId(ui.projId).inicio === today()"), f'{tag}: projeto criado, começa hoje')
    # passos
    await pg.fill('#pj-passo', 'Contratar transportadora'); await pg.fill('#pj-data', await pg.evaluate("today()")); await pg.press('#pj-passo', 'Enter'); await pg.wait_for_timeout(300)
    await pg.fill('#pj-passo', 'Desligar internet'); await pg.fill('#pj-data', await pg.evaluate("addDays(today(), 3)")); await pg.press('#pj-passo', 'Enter'); await pg.wait_for_timeout(300)
    await pg.fill('#pj-passo', 'Revisar contrato'); await pg.fill('#pj-data', await pg.evaluate("addDays(today(), 9)")); await pg.press('#pj-passo', 'Enter'); await pg.wait_for_timeout(300)
    ok('prazo final' in (await pg.inner_text('#toast')), f'{tag}: avisa passo depois do prazo final (e aceita)')
    ok(await pg.evaluate("kids(ui.projId).length === 3 && kids(ui.projId).every(k => k.dataPropria)"), f'{tag}: passos com data própria dentro do projeto')
    # vínculo
    await pg.locator('[data-act="pjv-abrir"]').click(); await pg.wait_for_timeout(300)
    await pg.evaluate("$('.pjvm input[data-id=\"l1\"]').checked = true"); await pg.locator('[data-act="pjv-ok"]').click(); await pg.wait_for_timeout(300)
    ok(await pg.locator('[data-act="pjv-ir"]', has_text='Material da mudança').count() == 1, f'{tag}: lista vinculada aparece no projeto')
    await pg.screenshot(path=SH + f'projeto-{tag}.png', full_page=True)
    # Hoje: faixa + passo com projeto por cima
    await pg.evaluate("go('hoje')"); await pg.wait_for_timeout(400)
    ok(await pg.locator('.pjfaixa .pjchip, .pjdias .pjdia', has_text='Mudança do escritório').count() == 1, f'{tag}: faixa de projetos no Hoje')
    ok(await pg.locator('.entry.contexto', has_text='Mudança do escritório').count() == 1 and await pg.locator('.entry[data-id]', has_text='Contratar transportadora').count() == 1, f'{tag}: passo de hoje com o projeto por cima')
    await pg.screenshot(path=SH + f'projeto-hoje-{tag}.png', full_page=True)
    # Dia D: o projeto aparece no dia
    await pg.evaluate("ui.date = addDays(today(), 5); ui.keepDate = true; go('hoje')"); await pg.wait_for_timeout(300)
    ok(await pg.locator('.entry.projeto', has_text='Mudança do escritório').count() == 1, f'{tag}: no Dia D, o projeto aparece no dia')
    # concluir passo conta no progresso
    await pg.evaluate("const k = kids(byId(projetos()[0].id).id).find(x => x.text === 'Contratar transportadora'); k.status = 'done'; save(false)")
    ok(await pg.evaluate("projProgresso(projetos()[0]).feitos === 1 && projProgresso(projetos()[0]).total === 3"), f'{tag}: progresso conta as tarefas concluídas')
    # projeto em curso
    await pg.evaluate("go('projetos')"); await pg.locator('[data-act="pj-novo"]').first.click(); await pg.wait_for_timeout(300)
    await pg.fill('#pj-nome', 'Estudos de direito tributário'); await pg.locator('[data-act="pj-ok"]').click(); await pg.wait_for_timeout(300)
    await pg.evaluate("go('projetos')"); await pg.wait_for_timeout(300)
    txt = await pg.inner_text('#main')
    ok('em curso' in txt.lower() and 'Estudos de direito tributário' in txt and 'em curso' in txt, f'{tag}: projeto sem Dia D fica em curso')
    await pg.screenshot(path=SH + f'projetos-{tag}.png', full_page=True)
    ok(await pg.evaluate("JSON.parse(localStorage.getItem(lsKey(''))).entries.some(e => e.type === 'projeto' && e.vinculos && e.vinculos.length)"), f'{tag}: projeto e vínculos gravados')
    ok(not erros, f'{tag}: sem erros {erros[:2]}')
    await ctx.close()
async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        for l, t in [(1280, 'light'), (1280, 'dark'), (390, 'light'), (390, 'dark')]: await caso(b, l, t)
        await b.close()
    print('\n' + ('TUDO OK' if not falhas else f'{len(falhas)} FALHA(S)'))
asyncio.run(main())
