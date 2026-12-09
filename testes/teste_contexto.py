"""Subregistro com data própria e o registro principal como contexto (1.43.0).
Confere: Quando de um subregistro dá data própria (continua ligado); no dia dele o principal aparece esmaecido por cima
e só leva ao dia do principal; no dia do principal o subregistro aparece com a data ao lado; mover o principal não
mexe na data própria; subregistro vencido entra nas Pendências com o principal e muda de data sem sair dele.
Uso: python3 -m http.server 8765 na raiz e python3 testes/teste_contexto.py"""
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
    await pg.evaluate("""(() => { const t = today();
      const p = addEntry({ type: 'event', text: 'Audiência de instrução', date: addDays(t, 5), time: '09:00' });
      const s = addEntry({ type: 'task', text: 'Avisar o cliente', parent: p.id });
      addEntry({ type: 'note', text: 'Levar documentos', parent: s.id });
      const v = addEntry({ type: 'task', text: 'Separar provas', parent: p.id });
      window.__ids = { p: p.id, s: s.id, v: v.id }; save(false); })()""")
    # Quando no subregistro: data própria = hoje
    await pg.evaluate("ui.date = addDays(today(), 5); ui.keepDate = true; go('hoje')"); await pg.wait_for_timeout(300)
    await pg.evaluate("quandoAbrir(byId(__ids.s), document.body)"); await pg.wait_for_timeout(300)
    await pg.evaluate("$('#qd-data').value = today(); quandoAplicar()"); await pg.wait_for_timeout(300)
    ok(await pg.evaluate("byId(__ids.s).date === today() && byId(__ids.s).parent === __ids.p && byId(__ids.s).dataPropria === true"), f'{tag}: subregistro ganha data própria e continua ligado')
    ok(await pg.evaluate("subtree(byId(__ids.s)).every(x => x.date === today())"), f'{tag}: o que está dentro dele vai junto')
    ok(await pg.locator(f'.entry[data-id] .meta span[title="Data própria deste subregistro"]').count() >= 1, f'{tag}: no dia do principal, o subregistro mostra a data')
    # no dia do subregistro (hoje): principal esmaecido por cima
    await pg.evaluate("go('hoje')"); await pg.wait_for_timeout(400)
    ok(await pg.locator('.entry.contexto', has_text='Audiência de instrução').count() == 1, f'{tag}: principal aparece por cima, esmaecido')
    ok(await pg.locator('.entry[data-id]', has_text='Avisar o cliente').count() == 1 and await pg.locator('.entry[data-id]', has_text='Separar provas').count() == 0, f'{tag}: embaixo, só o que é do dia')
    await pg.screenshot(path=SH + f'contexto-{tag}.png', full_page=True)
    await pg.locator('.entry.contexto').click(); await pg.wait_for_timeout(400)
    ok(await pg.evaluate("ui.date === addDays(today(), 5)"), f'{tag}: clicar no principal leva ao dia dele')
    # mover o principal não mexe na data própria
    await pg.evaluate("moverData(byId(__ids.p), addDays(today(), 7)); save(false)")
    ok(await pg.evaluate("byId(__ids.s).date === today() && byId(__ids.v).date === addDays(today(), 7)"), f'{tag}: mover o principal mantém a data própria e leva os demais')
    # pendências: subregistro vencido
    await pg.evaluate("moverData(byId(__ids.s), addDays(today(), -2)); save(false); go('pendencias')"); await pg.wait_for_timeout(400)
    ok(await pg.locator('.prow', has_text='Avisar o cliente').locator('.pctx', has_text='Audiência de instrução').count() == 1, f'{tag}: subregistro vencido nas Pendências, com o principal')
    await pg.locator('.prow', has_text='Avisar o cliente').locator('[data-k="hoje"]').click(); await pg.wait_for_timeout(300)
    ok(await pg.evaluate("byId(__ids.s).date === today() && byId(__ids.s).parent === __ids.p && S.entries.filter(e => e.text === 'Avisar o cliente').length === 1"), f'{tag}: levar para hoje não tira do principal nem duplica')
    ok(not erros, f'{tag}: sem erros {erros[:2]}')
    await ctx.close()
async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        for l, t in [(1280, 'light'), (1280, 'dark'), (390, 'light'), (390, 'dark')]: await caso(b, l, t)
        await b.close()
    print('\n' + ('TUDO OK' if not falhas else f'{len(falhas)} FALHA(S)'))
asyncio.run(main())
