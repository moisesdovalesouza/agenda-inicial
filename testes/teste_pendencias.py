"""Pendências: nada é migrado sozinho; o sininho e o aviso em Hoje levam à página Pendências, onde cada
tarefa aberta de dia anterior recebe uma decisão (migrar deixa o ">" no dia de origem).
Uso: python3 -m http.server 8765 na raiz do repositório e python3 testes/teste_pendencias.py"""
import os, asyncio
from playwright.async_api import async_playwright
URL = os.environ.get('AGENDA_URL', 'http://localhost:8765/index.html')
SAIDA = os.environ.get('SAIDA', os.path.join(os.path.dirname(__file__), 'saida'))
INIT = "localStorage.setItem('agendaInicial.conta','teste');"
falhas = []
def ok(c, m):
    print(('OK  ' if c else 'FALHA ') + m)
    if not c: falhas.append(m)
MONTA = """(() => { const t = today();
  for (const [id, txt, d] of [['p1','Ligar para o fornecedor',-1],['p2','Revisar contrato',-2],['p3','Enviar ofício',-2],['p4','Pagar boleto',-3],['p5','Arquivar processo',-3]]){
    const e = addEntry({ type: 'task', text: txt, date: addDays(t, d), status: 'open' }); e.id = id; }
  const s = addEntry({ type: 'task', text: 'Cláusula 2', date: addDays(t, -1), parent: 'p1' });
  save(); go('hoje'); })()"""
st = "id => byId(id) ? byId(id).status : 'apagado'"
async def main():
    os.makedirs(SAIDA, exist_ok=True)
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        for tema in ('light', 'dark'):
            for cel in (False, True):
                opts = dict(pw.devices['iPhone 13']) if cel else {'viewport': {'width': 1440, 'height': 900}}
                ctx = await b.new_context(**opts, color_scheme=tema)
                await ctx.add_init_script(INIT)
                pg = await ctx.new_page(); erros = []
                pg.on('pageerror', lambda e: erros.append(str(e)))
                pg.on('console', lambda m: erros.append(m.text) if m.type == 'error' else None)
                pg.on('dialog', lambda d: asyncio.ensure_future(d.accept()))
                nome = f"{'cel' if cel else 'pc'} {tema}"
                await pg.goto(URL); await pg.wait_for_timeout(900)
                await pg.evaluate(MONTA); await pg.wait_for_timeout(400)
                txt = await pg.inner_text('#main')
                ok('Ligar para o fornecedor' not in txt, f'{nome}: Hoje não lista as pendências como se fossem de hoje')
                ok('5 pendências de dias anteriores' in txt, f'{nome}: aviso em Hoje com a contagem')
                ok(await pg.evaluate("avisosDoDia().some(a => a.id === 'pend:' + today() && a.conta)"), f'{nome}: aviso no sininho')
                ok(await pg.evaluate("S.entries.filter(e => e.date === today()).length") == 0, f'{nome}: nada migrado sozinho')
                await pg.locator('.banner [data-v="pendencias"]').click(); await pg.wait_for_timeout(400)
                ok(await pg.locator('.prow').count() == 5, f'{nome}: página Pendências com as 5')
                await pg.screenshot(path=f"{SAIDA}/pend-{'cel' if cel else 'pc'}-{tema}.png")
                if tema == 'light':
                    await pg.locator('.prow[data-id="p1"] [data-k="hoje"]').click(); await pg.wait_for_timeout(300)
                    ok(await pg.evaluate(f"({st})('p1')") == 'migrated', f'{nome}: migrar deixa o > no dia de origem')
                    ok(await pg.evaluate("S.entries.filter(e => e.date === today() && e.from === 'p1').length") == 1, f'{nome}: cópia em hoje')
                    ok(await pg.evaluate("S.entries.filter(e => e.date === today() && e.parent).length") == 1, f'{nome}: subitem vai junto')
                    await pg.locator('.prow[data-id="p2"] [data-k="feito"]').click(); await pg.wait_for_timeout(300)
                    ok(await pg.evaluate(f"({st})('p2')") == 'done', f'{nome}: concluir')
                    await pg.locator('.prow[data-id="p3"] [data-k="cancelar"]').click(); await pg.wait_for_timeout(300)
                    ok(await pg.evaluate(f"({st})('p3')") == 'cancelled', f'{nome}: cancelar')
                    await pg.locator('.prow[data-id="p4"] [data-k="excluir"]').click(); await pg.wait_for_timeout(300)
                    ok(await pg.evaluate(f"({st})('p4')") == 'apagado', f'{nome}: excluir')
                    await pg.locator('.prow[data-id="p5"] [data-k="util"]').click(); await pg.wait_for_timeout(300)
                    ok(await pg.evaluate(f"({st})('p5')") == 'scheduled', f'{nome}: próximo dia útil (agendada)')
                    ok('Nenhuma pendência' in await pg.inner_text('#main'), f'{nome}: página vazia ao fim')
                    ok(not await pg.evaluate("avisosDoDia().some(a => a.id.startsWith('pend:'))"), f'{nome}: aviso some do sininho')
                # Item do Termo vencido (prazo injetado no escritório) não entra no aviso de Hoje: resolve-se no Termo.
                await pg.evaluate("go('hoje')"); await pg.wait_for_timeout(200)
                antes = await pg.evaluate("pendencias().length")
                await pg.evaluate("(() => { const d = new Date(Date.now() - 2*864e5).toISOString().slice(0,10); S.entries.push({ id: 'tx', text: 'Prazo do Termo', type: 'task', status: 'open', date: d, month: d.slice(0,7), createdAt: 1, termo: { ag: 'x', item: {} } }); render(); })()"); await pg.wait_for_timeout(200)
                tb = await pg.locator('.banner [data-v="pendencias"]').count()
                ok(tb == (1 if antes else 0), f'{nome}: aviso de Hoje segue a página Pendências (itens do Termo fora)')
                await pg.evaluate("S.entries = S.entries.filter(e => e.id !== 'tx'); render()")
                ok(not erros, f'{nome}: sem erros {erros[:2]}')
                await ctx.close()
        await b.close()
    print('\n' + ('TUDO CERTO' if not falhas else f'{len(falhas)} FALHA(S)'))
    raise SystemExit(1 if falhas else 0)
asyncio.run(main())
