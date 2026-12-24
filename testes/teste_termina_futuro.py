"""Escolhas do Moisés de 23/12 (1.68.2):
- Página do evento: a data de término leva o rótulo "Termina em" antes dela, na mesma linha; no celular, rótulo e campo
  numa linha própria, na largura toda;
- Registro futuro: no mês atual, só o que não tem dia ou é de amanhã em diante (o de hoje fica no Hoje, o de ontem em
  Pendências); nos meses seguintes, nada muda;
- 1440 px e 390 px (iPhone), claro e escuro, sem erros no console.
Uso: python3 -m http.server 8765 na raiz do repositório e python3 testes/teste_termina_futuro.py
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
DADOS = """(() => {
  const t = today(), mk = t.slice(0, 7), prox = addMonths(mk, 1) + '-03';
  const ev = addEntry({ type: 'event', text: 'Congresso de direito do trabalho', date: t, time: '09:00', end: '18:00', dataFim: addDays(t, 2) });
  for (let i = 1; i <= 6; i++) addEntry({ type: 'task', text: 'Tarefa de hoje ' + i, date: t, month: mk });
  addEntry({ type: 'task', text: 'Tarefa de ontem', date: addDays(t, -1), month: addDays(t, -1).slice(0, 7) });
  addEntry({ type: 'task', text: 'Tarefa de amanhã', date: addDays(t, 1), month: addDays(t, 1).slice(0, 7) });
  addEntry({ type: 'task', text: 'Item do mês sem dia', month: mk });
  addEntry({ type: 'task', text: 'Item do mês que vem', date: prox, month: prox.slice(0, 7) });
  window.__ev = ev.id; save(false); render(); })()"""
async def roda(b, cel, esquema):
    nome = ('cel' if cel else 'pc') + ' ' + esquema; arq = nome.replace(' ', '-')
    kw = dict(viewport={'width': 390, 'height': 844}, user_agent=UA, is_mobile=True, has_touch=True) if cel else dict(viewport={'width': 1440, 'height': 900})
    c = await b.new_context(color_scheme=esquema, **kw); await c.add_init_script(INIT)
    pg = await c.new_page(); erros = []
    pg.on('pageerror', lambda e: erros.append(str(e))); pg.on('console', lambda m: erros.append(m.text) if m.type == 'error' else None)
    await pg.goto(URL); await pg.wait_for_timeout(900); await pg.evaluate(DADOS); await pg.wait_for_timeout(300)
    # Página do evento
    await pg.evaluate("ui.evento = window.__ev; go('evento')"); await pg.wait_for_timeout(400)
    q = await pg.evaluate("""(() => { const r = x => { if (!x) return null; const b = x.getBoundingClientRect(); return { l: Math.round(b.left), r: Math.round(b.right), t: Math.round(b.top), b: Math.round(b.bottom) }; };
      const lb = document.querySelector('.evq label[for="ev-dfim"]');
      return { lb: r(lb), txt: lb ? lb.textContent.trim() : '', dfim: r(document.querySelector('#ev-dfim')), fim: r(document.querySelector('#ev-fim')), evq: r(document.querySelector('.evq')), h: lb ? Math.round(lb.getBoundingClientRect().height) : 0 }; })()""")
    ok(q['txt'] == 'Termina em', f'{nome}: rótulo "Termina em" ({q["txt"]!r})')
    mesma = lambda x, y: abs((x['t'] + x['b']) / 2 - (y['t'] + y['b']) / 2) <= 2
    ok(q['lb'] and mesma(q['lb'], q['dfim']) and q['lb']['r'] < q['dfim']['l'], f'{nome}: rótulo antes do campo, na mesma linha {q}')
    ok(q['h'] <= 24, f'{nome}: rótulo numa linha só ({q["h"]} px)')
    if cel:
        ok(q['fim']['b'] <= q['lb']['t'] and abs(q['lb']['l'] - q['evq']['l']) <= 2 and abs(q['dfim']['r'] - q['evq']['r']) <= 2, f'{nome}: data de término em linha própria, na largura toda')
    else:
        ok(mesma(q['fim'], q['dfim']), f'{nome}: Quando numa linha só no computador')
    await pg.screenshot(path=os.path.join(SAIDA, f'termina-evento-{arq}.png'), full_page=True)
    # Registro futuro
    await pg.evaluate("go('futuro')"); await pg.wait_for_timeout(400)
    f = await pg.evaluate("""(() => { const cs = [...document.querySelectorAll('.fgrid .fcell')]; const tx = c => c ? c.querySelector('.entries').textContent : '';
      return { atual: tx(cs[0]), prox: tx(cs[1]), mais: !!cs[0].querySelector('.fmais') }; })()""")
    ok('Tarefa de hoje' not in f['atual'], f'{nome}: mês atual sem os registros de hoje')
    ok('Tarefa de ontem' not in f['atual'], f'{nome}: mês atual sem os de dias anteriores')
    ok('Item do mês sem dia' in f['atual'], f'{nome}: item sem dia continua no mês')
    amanha_mesmo_mes = await pg.evaluate("addDays(today(), 1).slice(0, 7) === today().slice(0, 7)")
    if amanha_mesmo_mes: ok('Tarefa de amanhã' in f['atual'], f'{nome}: registro de amanhã continua no mês')
    else: ok('Tarefa de amanhã' in f['prox'], f'{nome}: registro de amanhã no mês seguinte')
    ok('Item do mês que vem' in f['prox'], f'{nome}: mês seguinte sem mudança')
    ok(not f['mais'], f'{nome}: as tarefas de hoje não empurram o resto para "Ver todos"')
    await pg.screenshot(path=os.path.join(SAIDA, f'termina-futuro-{arq}.png'), full_page=True)
    # Adicionar no mês atual com o dia de hoje: avisa onde foi parar
    await pg.evaluate("(() => { const mk = today().slice(0, 7); document.querySelector(`[data-fday=\"${mk}\"]`).value = String(+today().slice(8)); })()")
    inp = pg.locator('[data-fadd]').first; await inp.fill('Ligar para o cartório'); await inp.press('Enter'); await pg.wait_for_timeout(300)
    t = await pg.evaluate("[...document.querySelectorAll('.toast, #toast')].map(x => x.textContent).join(' ')")
    ok('Registrado no Hoje' in t, f'{nome}: adicionar com o dia de hoje avisa que foi para o Hoje ({t!r})')
    ok(not erros, f'{nome}: sem erros no console {erros[:3]}')
    await c.close()
async def main():
    os.makedirs(SAIDA, exist_ok=True)
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for cel in (False, True):
            for esq in ('light', 'dark'): await roda(b, cel, esq)
        await b.close()
    print('\n' + ('TUDO OK' if not falhas else f'{len(falhas)} FALHA(S)'))
    raise SystemExit(1 if falhas else 0)
asyncio.run(main())
