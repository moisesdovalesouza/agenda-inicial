"""Revisão de qualidade (13/12): Hoje e Calendário com muitos registros, Pendências.
- Calendário no celular: o "+N" de um dia cheio fica numa linha só (antes "+13 itens" quebrava e encavalava);
- textos da página dizem "toque" no celular e "clique" no computador (Calendário, Novidades);
- Pendências: o símbolo fica na altura da primeira linha do texto (antes, no meio de um texto de duas linhas);
- Hoje: o aviso de pendências fica no alto, junto dos outros avisos (antes, depois de todos os registros do dia).
Uso: python3 -m http.server 8765 na raiz do repositório e python3 testes/teste_revisao_hoje.py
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
  for (let i = 0; i < 16; i++) addEntry({ type: ['task', 'note', 'event'][i % 3], text: (i % 3 == 2 ? (8 + i) + 'h ' : '') + 'Registro ' + (i + 1) + ' do dia', date: t, status: 'open' });
  for (let d = -3; d < 0; d++) addEntry({ type: 'task', text: 'Pendência antiga de ' + (-d) + ' dias com uma descrição longa para quebrar a linha no celular e no computador também quando a tela for estreita', date: addDays(t, d), status: 'open' });
  save(false); render(); })()"""
async def roda(b, cel, esquema):
    nome = ('cel' if cel else 'pc') + ' ' + esquema; arq = nome.replace(' ', '-')
    kw = dict(viewport={'width': 390, 'height': 844}, user_agent=UA, is_mobile=True, has_touch=True) if cel else dict(viewport={'width': 1440, 'height': 900})
    c = await b.new_context(color_scheme=esquema, **kw); await c.add_init_script(INIT)
    pg = await c.new_page(); erros = []
    pg.on('pageerror', lambda e: erros.append(str(e))); pg.on('console', lambda m: erros.append(m.text) if m.type == 'error' else None)
    await pg.goto(URL); await pg.wait_for_timeout(900); await pg.evaluate(DADOS); await pg.wait_for_timeout(300)
    # Hoje: aviso de pendências antes do registro do dia
    r = await pg.evaluate("(() => { const b = [...document.querySelectorAll('.banner')].find(x => x.querySelector('[data-v=\"pendencias\"]')), h = [...document.querySelectorAll('.sec-h h2')].find(x => /registro do dia/i.test(x.textContent)); return b && h ? [b.getBoundingClientRect().top, h.getBoundingClientRect().top] : null; })()")
    ok(r and r[0] < r[1], f'{nome}: aviso de pendências no alto do Hoje ({r})')
    await pg.screenshot(path=os.path.join(SAIDA, f'revisao3-hoje-{arq}.png'))
    # Calendário
    await pg.evaluate("go('cal')"); await pg.wait_for_timeout(400)
    m = await pg.evaluate("(() => { const m = document.querySelector('.cal .cell.today .more'); return m ? [m.getBoundingClientRect().height, m.innerText.trim(), m.getBoundingClientRect().right <= m.closest('.cell').getBoundingClientRect().right + 1] : null; })()")
    ok(m is not None, f'{nome}: dia cheio mostra o "+N" ({m})')
    if m:
        if cel: ok(m[0] <= 12 and m[1].startswith('+') and 'itens' not in m[1] and m[2], f'{nome}: "+N" numa linha só no celular ({m})')
        else: ok(m[1].endswith('itens'), f'{nome}: "+N itens" no computador ({m})')
    sub = await pg.inner_text('.page .sub')
    ok(('toque' in sub) if cel else ('clique' in sub and 'evento' in sub), f'{nome}: texto do calendário ({sub[-60:]})')
    await pg.screenshot(path=os.path.join(SAIDA, f'revisao3-cal-{arq}.png'))
    # Pendências: símbolo na altura da primeira linha
    await pg.evaluate("go('pendencias')"); await pg.wait_for_timeout(400)
    p = await pg.evaluate("[...document.querySelectorAll('.prow')].map(r => { const b = r.querySelector('.tb').getBoundingClientRect(), t = r.querySelector('.tt').getBoundingClientRect(); return [Math.round(b.top - t.top), Math.round(b.height), Math.round(t.height)]; })")
    ok(len(p) == 3 and all(abs(x[0]) <= 1 and x[1] == 24 for x in p), f'{nome}: símbolo da pendência na primeira linha ({p})')
    ok(any(x[2] >= 48 for x in p) if cel else True, f'{nome}: texto longo quebra a linha no celular')
    await pg.screenshot(path=os.path.join(SAIDA, f'revisao3-pend-{arq}.png'))
    # Novidades
    await pg.evaluate("go('novidades')"); await pg.wait_for_timeout(300)
    sub = await pg.inner_text('.page .sub')
    ok(('Toque' in sub) if cel else ('Clique' in sub), f'{nome}: texto de Novidades ({sub})')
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
