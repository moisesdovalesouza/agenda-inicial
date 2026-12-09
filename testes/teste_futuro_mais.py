"""Registro futuro (1.44.1): cada mês mostra no máximo FUT_MAX itens e um botão "Ver todos (n)", que abre um popup com
a lista completa, funcional e atualizada após cada ação. Uso: python3 -m http.server 8765 na raiz e
python3 testes/teste_futuro_mais.py"""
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
    # 9 itens no mês que vem (sem dia) e 2 no seguinte
    await pg.evaluate("""(() => { const m1 = addMonths(today().slice(0,7), 1), m2 = addMonths(today().slice(0,7), 2);
      for (let i = 1; i <= 9; i++) addEntry({ text: 'Item futuro ' + i, month: m1 });
      addEntry({ text: 'Outro A', month: m2 }); addEntry({ text: 'Outro B', month: m2 }); save(false); })()""")
    await pg.evaluate("go('futuro')"); await pg.wait_for_timeout(400)
    cel1 = pg.locator('.fcell').nth(1); cel2 = pg.locator('.fcell').nth(2)
    ok(await cel1.locator('.entry').count() == 5, f'{tag}: mês cheio mostra só 5 itens')
    ok(await cel1.locator('[data-act="fut-mais"]', has_text='Ver todos (9)').count() == 1, f'{tag}: botão Ver todos (9)')
    ok(await cel2.locator('[data-act="fut-mais"]').count() == 0 and await cel2.locator('.entry').count() == 2, f'{tag}: mês com poucos itens sem botão')
    await pg.screenshot(path=SH + f'futuro-{tag}.png', full_page=True)
    await cel1.locator('[data-act="fut-mais"]').click(); await pg.wait_for_timeout(400)
    ok(await pg.locator('#modalbox .futpop .entry').count() == 9, f'{tag}: popup lista os 9')
    await pg.screenshot(path=SH + f'futuro-pop-{tag}.png')
    # ação dentro do popup: concluir o item 8 pelo marcador
    await pg.locator('#modalbox .futpop .entry', has_text='Item futuro 8').locator('[data-act="e-bullet"]').first.click(); await pg.wait_for_timeout(400)
    ok(not await pg.evaluate("$('#modal').hidden") and await pg.locator('#modalbox .futpop').count() == 1, f'{tag}: popup continua aberto após ação')
    ok(await pg.evaluate("S.entries.find(e => e.text === 'Item futuro 8').status") != 'open', f'{tag}: ação no popup altera o item ({await pg.evaluate("S.entries.find(e => e.text === \'Item futuro 8\').status")})')
    # popup se atualiza quando um item sai da lista
    await pg.evaluate("S.entries.find(e => e.text === 'Item futuro 9').status = 'migrated'; save()"); await pg.wait_for_timeout(300)
    ok(await pg.locator('#modalbox .futpop .entry', has_text='Item futuro 9').count() == 0, f'{tag}: popup se atualiza')
    await pg.locator('#modalbox [data-act="m-close"]').click(); await pg.wait_for_timeout(300)
    ok(await pg.evaluate("$('#modal').hidden"), f'{tag}: fecha')
    ok(not erros, f'{tag}: sem erros {erros[:2]}')
    await ctx.close()
async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        for l, t in [(1280, 'light'), (1280, 'dark'), (390, 'light'), (390, 'dark')]: await caso(b, l, t)
        await b.close()
    print('\n' + ('TUDO OK' if not falhas else f'{len(falhas)} FALHA(S)'))
asyncio.run(main())
