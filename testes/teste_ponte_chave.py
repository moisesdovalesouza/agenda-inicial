"""Aparelhos sem login do Google (1.49.0, migração 0008): conexão por código de 8 letras, uma chave por aparelho.
Quando a chave deste computador é recusada, a agenda avisa e permite digitar um código novo; a chave longa antiga ainda é aceita.
Uso: python3 -m http.server 8765 na raiz e python3 testes/teste_ponte_chave.py"""
import os, asyncio, json
from playwright.async_api import async_playwright
URL = os.environ.get('AGENDA_URL', 'http://localhost:8765/index.html')
PONTE = 'https://script.google.com/macros/s/**'
falhas = []
def ok(c, m):
    print(('OK  ' if c else 'FALHA ') + m)
    if not c: falhas.append(m)
VELHA = 'AI-' + 'v' * 48; NOVA = 'AI-' + 'n' * 48
async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch(); ctx = await b.new_context(viewport={'width': 1280, 'height': 900})
        await ctx.add_init_script(f"localStorage.setItem('agendaInicial.conta','teste'); localStorage.setItem('agendaInicial.ponte', '{VELHA}');")
        validas = {NOVA}
        async def rota(route):
            c = json.loads(route.request.post_data or '{}')
            if c.get('op') == 'rpc' and c.get('fn') == 'agendainicial_ponte_parear':
                if c.get('chave') == 'K7QP4MZ9' and len(c['args']['p_nova']) >= 40 and c['args'].get('p_nome'):
                    validas.add(c['args']['p_nova']); r = {'ok': True, 'dados': {'usuario': 'u1'}}
                else: r = {'ok': False, 'erro': 'código inválido ou vencido'}
            elif c.get('chave') not in validas: r = {'ok': False, 'erro': 'chave inválida'}
            elif c['op'] == 'ler': r = {'ok': True, 'dados': {'usuario': 'u1', 'itens': []}}
            else: r = {'ok': True, 'dados': {}}
            await route.fulfill(status=200, content_type='application/json', body=json.dumps(r), headers={'access-control-allow-origin': '*'})
        await ctx.route(PONTE, rota)
        pg = await ctx.new_page(); erros = []; pg.on('pageerror', lambda e: erros.append(str(e)))
        await pg.goto(URL); await pg.wait_for_timeout(800)
        k = await pg.evaluate("PONTE_KEY"); await pg.evaluate(f"localStorage.setItem(PONTE_KEY, '{VELHA}')")
        await pg.evaluate("CLOUD.via = 'ponte'; CLOUD.user = { id: 'u1', email: 'ponte' }; SYNC.user = 'u1'; cloudSync()")
        await pg.wait_for_function("!CLOUD.busy", timeout=8000)
        ok(await pg.evaluate("ponteRecusada()"), 'chave recusada é reconhecida')
        ok('desconectado' in (await pg.inner_text('body')), 'aviso de aparelho desconectado aparece')
        await pg.evaluate("go('config')"); await pg.wait_for_timeout(300)
        await pg.evaluate("ui.cx = 'rede'; render(false)"); await pg.wait_for_timeout(300)
        ok(await pg.locator('#ponteIn').count() == 1, 'campo para colar a chave nova com a ponte em uso')
        await pg.fill('#ponteIn', 'AI-errada' + 'x' * 40); await pg.locator('[data-act="ponte-in"]').click(); await pg.wait_for_timeout(600)
        ok(await pg.evaluate("ponteChave()") == VELHA, 'chave errada não apaga a anterior')
        await pg.evaluate("ui.cx = 'rede'; render(false)"); await pg.wait_for_timeout(200)
        await pg.fill('#ponteIn', NOVA); await pg.locator('[data-act="ponte-in"]').click(); await pg.wait_for_timeout(1200)
        await pg.wait_for_function("!CLOUD.busy", timeout=8000)
        ok(await pg.evaluate("ponteChave()") == NOVA and await pg.evaluate("CLOUD.state") == 'ok', 'chave nova conecta e sincroniza')
        ok(not await pg.evaluate("ponteRecusada()"), 'aviso some')
        # código: errado não muda nada; certo cria a chave deste aparelho e conecta
        await pg.evaluate("ui.cx = 'rede'; render(false)"); await pg.wait_for_timeout(200)
        await pg.evaluate("closeModal()"); await pg.evaluate("ui.cx = 'rede'; render(false)"); await pg.wait_for_timeout(200)
        await pg.fill('#ponteIn', 'AAAA-BBBB'); await pg.locator('[data-act="ponte-in"]').click(); await pg.wait_for_timeout(600)
        ok(await pg.evaluate("ponteChave()") == NOVA, 'código errado não troca a chave')
        await pg.evaluate("ui.cx = 'rede'; render(false)"); await pg.wait_for_timeout(200)
        await pg.evaluate("closeModal()"); await pg.evaluate("ui.cx = 'rede'; render(false)"); await pg.wait_for_timeout(200)
        await pg.fill('#ponteIn', 'k7qp-4mz9'); await pg.locator('[data-act="ponte-in"]').click(); await pg.wait_for_timeout(1200)
        await pg.wait_for_function("!CLOUD.busy", timeout=8000)
        k2 = await pg.evaluate("ponteChave()")
        ok(k2 != NOVA and k2 in validas and await pg.evaluate("CLOUD.state") == 'ok', 'código certo conecta com a chave própria do aparelho')
        ok(NOVA in validas, 'conectar um aparelho não derruba os outros')
        ok(not erros, f'sem erros {erros[:2]}')
        await b.close()
    print('\n' + ('TUDO OK' if not falhas else f'{len(falhas)} FALHA(S)'))
asyncio.run(main())
