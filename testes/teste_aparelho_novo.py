"""Aparelho novo: o tutorial espera a 1ª sincronização (a marca "tutorial feito" vem da nuvem).
Uso: python3 -m http.server 8765 na raiz do repositório e python3 testes/teste_aparelho_novo.py"""
import os, sys, asyncio
from playwright.async_api import async_playwright
URL = os.environ.get('AGENDA_URL', 'http://localhost:8765/index.html')
# conta "x" (não é a de teste) e uma chave da ponte falsa: a agenda se considera logada e espera a sincronização
INIT = "localStorage.setItem('agendaInicial.conta','x'); localStorage.setItem(%s,'AI-falsa');"
falhas = []
def ok(c, m):
    print(('OK  ' if c else 'FALHA ') + m)
    if not c: falhas.append(m)
async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        for caso in ('ja_feito', 'nunca_feito'):
            ctx = await b.new_context(viewport={'width': 1440, 'height': 900})
            pg = await ctx.new_page(); erros = []
            pg.on('pageerror', lambda e: erros.append(str(e)))
            await pg.goto(URL); chave = await pg.evaluate('PONTE_KEY')
            await ctx.add_init_script(INIT % repr(chave))
            await pg.goto(URL); await pg.wait_for_timeout(3500)
            tut = await pg.locator('#modalbox .tutorial').count()
            ok(tut == 0, f'{caso}: tutorial espera a sincronização')
            # simula o fim da 1ª sincronização
            await pg.evaluate(("S.settings.tutorialFeito = Date.now();" if caso == 'ja_feito' else "") + "SYNC.done = true; clearTimeout(TUT.espera); talvezTutorial()")
            await pg.wait_for_timeout(600)
            tut = await pg.locator('#modalbox .tutorial').count()
            ok(tut == (0 if caso == 'ja_feito' else 1), f'{caso}: depois da sincronização, tutorial {"não aparece" if caso == "ja_feito" else "aparece"}')
            if caso == 'nunca_feito':
                await pg.evaluate("talvezTutorial()"); await pg.wait_for_timeout(300)
                ok(await pg.locator('#modalbox .tutorial').count() == 1, f'{caso}: nova sincronização não reinicia o tutorial aberto')
            ok(not erros, f'{caso}: sem erros {erros[:2]}')
            await ctx.close()
        await b.close()
    print('FALHAS:', len(falhas)); sys.exit(1 if falhas else 0)
asyncio.run(main())
