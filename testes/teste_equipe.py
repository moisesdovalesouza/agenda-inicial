"""Página Equipe na agenda pessoal: sem ambientes, mostra como começar (botão Criar ambiente, ou Entrar com o Google sem conta)
e os convites recebidos. Uso: python3 -m http.server 8765 na raiz e python3 testes/teste_equipe.py. Capturas em testes/saida/."""
import os, asyncio
from playwright.async_api import async_playwright
URL = os.environ.get('AGENDA_URL', 'http://localhost:8765/index.html')
SAIDA = os.environ.get('SAIDA', os.path.join(os.path.dirname(__file__), 'saida'))
INIT = "localStorage.setItem('agendaInicial.conta','teste');"
UA = 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
falhas = []
def ok(c, m):
    print(('OK  ' if c else 'FALHA ') + m)
    if not c: falhas.append(m)
async def roda(b, cel, esquema):
    nome = ('cel' if cel else 'pc') + ' ' + esquema; arq = nome.replace(' ', '-')
    kw = dict(viewport={'width': 390, 'height': 844}, user_agent=UA, is_mobile=True, has_touch=True) if cel else dict(viewport={'width': 1440, 'height': 900})
    c = await b.new_context(color_scheme=esquema, **kw); await c.add_init_script(INIT)
    pg = await c.new_page(); erros = []
    pg.on('pageerror', lambda e: erros.append(str(e))); pg.on('console', lambda m: erros.append(m.text) if m.type == 'error' else None)
    await pg.goto(URL); await pg.wait_for_timeout(900)
    await pg.evaluate("go('equipe')"); await pg.wait_for_timeout(300)
    ok(await pg.locator('.eqvazio [data-act=go][data-v=config]').is_visible(), f'{nome}: sem conta, botão Entrar com o Google')
    await pg.evaluate("CLOUD.user = { id: 'u', email: 'maria@exemplo.com' }; render()"); await pg.wait_for_timeout(300)
    bt = pg.locator('.eqvazio [data-act=amb-criar]')
    ok(await bt.is_visible() and 'Criar ambiente' in await bt.inner_text(), f'{nome}: botão Criar ambiente')
    await pg.screenshot(path=os.path.join(SAIDA, f'equipe-vazia-{arq}.png'))
    await bt.click(); await pg.wait_for_timeout(400)
    ok('Criar ambiente de trabalho' in await pg.inner_text('body'), f'{nome}: o botão abre a janela de criar')
    await pg.evaluate('closeModal()'); await pg.wait_for_timeout(300)
    await pg.evaluate("AMB.convites = [{ id: 'c1', ambiente: 'Empresa Exemplo', funcao: 'colaborador', setor: 'Jurídico' }]; render()"); await pg.wait_for_timeout(300)
    ok(await pg.locator('.page [data-act=conv-abrir][data-id=c1]').is_visible() and not await pg.locator('.eqvazio').count() and await pg.locator('.topbar [data-act=amb-criar], header [data-act=amb-criar]').count() >= 1, f'{nome}: convite recebido aparece com Ver convite e o Criar ambiente vai para o alto')
    await pg.screenshot(path=os.path.join(SAIDA, f'equipe-convite-{arq}.png'))
    ok(await pg.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth"), f'{nome}: sem rolagem lateral')
    ok(not erros, f'{nome}: sem erros {erros}')
    await c.close()
async def main():
    os.makedirs(SAIDA, exist_ok=True)
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for cel in (False, True):
            for e in ('light', 'dark'): await roda(b, cel, e)
        await b.close()
    print('\nFALHAS:', len(falhas)) if falhas else print('\nTUDO CERTO')
    if falhas: raise SystemExit(1)
asyncio.run(main())
