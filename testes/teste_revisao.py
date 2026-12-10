"""Revisão de qualidade (10/12): título do evento e descrição do projeto formatados na leitura (marcas só ao editar),
nome do projeto com formatação em uma linha na lista de Projetos e pesquisa de Arquivos sem sair da tela no celular.
Uso: python3 -m http.server 8765 na raiz do repositório e python3 testes/teste_revisao.py
Capturas em testes/saida/."""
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
DADOS = """(() => { const t = today();
  const ev = addEntry({ type: 'event', text: 'Reunião ==importante== com **cliente**', date: t, time: '10:00', status: 'open' });
  const p = addEntry({ type: 'projeto', text: 'Projeto **Alfa** ==novo==', date: addDays(t, 5), inicio: t, vinculos: [], desc: 'Descrição *itálica* e **forte**' });
  addEntry({ type: 'task', text: 'Passo um', date: addDays(t, 1), status: 'open', parent: p.id, dataPropria: true });
  S.files.push({ id: uid(), name: 'Contrato de prestação de serviços - versão final revisada.pdf', path: 'arquivos/2026-12/Contrato.pdf', size: 1234, date: t, addedAt: Date.now(), link: '', entries: [] });
  window.__ev = ev.id; window.__p = p.id; save(false); })()"""
CRU = "t => /\\*\\*|==|~~|(^|\\s)\\*\\S/.test(t)"
async def roda(b, cel, esquema):
    nome = ('cel' if cel else 'pc') + ' ' + esquema
    kw = dict(viewport={'width': 390, 'height': 844}, user_agent=UA, is_mobile=True, has_touch=True) if cel else dict(viewport={'width': 1440, 'height': 900})
    c = await b.new_context(color_scheme=esquema, **kw); await c.add_init_script(INIT)
    pg = await c.new_page(); erros = []
    pg.on('pageerror', lambda e: erros.append(str(e))); pg.on('console', lambda m: erros.append(m.text) if m.type == 'error' else None)
    await pg.goto(URL); await pg.wait_for_timeout(900); await pg.evaluate(DADOS)
    # Projetos: o nome formatado fica numa linha só
    await pg.evaluate("go('projetos')"); await pg.wait_for_timeout(300)
    alt = await pg.evaluate("(() => { const b = document.querySelector('.pjcard .pjt > b'); return [b.getBoundingClientRect().height, parseFloat(getComputedStyle(b).lineHeight) || 24, b.textContent]; })()")
    ok(alt[0] <= alt[1] + 2 and alt[2] == 'Projeto Alfa novo', f'{nome}: nome do projeto em uma linha ({alt})')
    await pg.screenshot(path=os.path.join(SAIDA, f'revisao-projetos-{nome.replace(" ", "-")}.png'))
    # Página do projeto: descrição formatada; um clique volta às marcas; ao sair, formata de novo
    await pg.evaluate("ui.projId = window.__p; go('projeto')"); await pg.wait_for_timeout(300)
    v = pg.locator('#pj-desc + .notas-vista')
    ok(await v.is_visible() and await v.locator('i').count() == 1 and not await pg.evaluate(CRU, await v.inner_text()), f'{nome}: descrição do projeto formatada')
    await v.click(); await pg.wait_for_timeout(150)
    ok(await pg.evaluate("document.activeElement.id") == 'pj-desc' and '*itálica*' in await pg.input_value('#pj-desc'), f'{nome}: clique na descrição mostra as marcas para escrever')
    await pg.keyboard.type(' ==fim==')
    await pg.evaluate("document.activeElement.blur()"); await pg.wait_for_timeout(200)
    ok(await pg.evaluate("byId(window.__p).desc") == 'Descrição *itálica* e **forte** ==fim==', f'{nome}: descrição do projeto salva')
    ok(await v.is_visible() and await v.locator('mark').count() == 1, f'{nome}: descrição formatada de novo ao sair')
    await pg.screenshot(path=os.path.join(SAIDA, f'revisao-projeto-{nome.replace(" ", "-")}.png'))
    # Página do evento: título formatado; clique edita com as marcas; Enter salva
    await pg.evaluate("abrirEvento(window.__ev)"); await pg.wait_for_timeout(300)
    t = pg.locator('#ev-tit + .notas-vista')
    ok(await t.is_visible() and not await pg.locator('#ev-tit').is_visible() and await t.inner_text() == 'Reunião importante com cliente', f'{nome}: título do evento sem marcas cruas')
    await t.click(); await pg.wait_for_timeout(150)
    ok(await pg.evaluate("document.activeElement.id") == 'ev-tit' and await pg.input_value('#ev-tit') == 'Reunião ==importante== com **cliente**', f'{nome}: clique no título mostra as marcas')
    await pg.keyboard.type(' *hoje*'); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(600)
    ok(await pg.evaluate("byId(window.__ev).text") == 'Reunião ==importante== com **cliente** *hoje*', f'{nome}: título do evento salvo')
    ok(await t.is_visible() and await t.locator('i').count() == 1, f'{nome}: título formatado de novo depois do Enter')
    await pg.screenshot(path=os.path.join(SAIDA, f'revisao-evento-{nome.replace(" ", "-")}.png'))
    # Arquivos: a pesquisa cabe na tela
    await pg.evaluate("go('arquivos')"); await pg.wait_for_timeout(300)
    r = await pg.evaluate("(() => { const i = document.querySelector('#fq').getBoundingClientRect(), h = document.querySelector('.arqh h2').getBoundingClientRect(); return [i.right, document.documentElement.clientWidth, h.height]; })()")
    ok(r[0] <= r[1] - 15 and r[2] <= 18, f'{nome}: pesquisa de arquivos dentro da tela e título em uma linha ({r})')
    if cel: await pg.screenshot(path=os.path.join(SAIDA, f'revisao-arquivos-{esquema}.png'))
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
