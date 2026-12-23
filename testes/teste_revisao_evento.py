"""Revisão de qualidade (23/12): página do evento, Menu do celular e Ponto.
- Página do evento no celular: o Quando fica em linhas fixas (data; início "até" término; data de término), sem o
  "até" solto no fim da linha;
- Página do evento: o chip do próprio evento não se repete nos registros vinculados (a citação no texto continua);
- Menu do celular: seletor de agenda, Buscar e as linhas do menu na mesma margem (antes, Buscar 8 px para dentro);
- Ponto: "Prazo vencido: terça-feira" (antes, "Prazo vencido em · terça-feira") e o texto da cópia mensal sem o
  espaço solto antes do ")";
- Hoje, Avisos, Perfil e Novidades: capturas;
- 1440 px e 390 px (iPhone), claro e escuro, sem erros no console.
Uso: python3 -m http.server 8765 na raiz do repositório e python3 testes/teste_revisao_evento.py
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
  const ev = addEntry({ type: 'event', text: 'Audiência de instrução do processo trabalhista com testemunhas', date: today(), time: '14:00', end: '16:30',
    local: 'Fórum, sala 12, 3º andar', link: 'https://meet.google.com/abc-defg-hij', convidados: ['ana@exemplo.com', 'joao@exemplo.com'], desc: 'Levar **procuração**. #audiencia' });
  addEntry({ type: 'task', text: 'Preparar perguntas para as testemunhas', date: today(), parent: ev.id });
  addEntry({ type: 'task', text: 'Avisar o cliente @[' + ev.text + '](ev:' + ev.id + ')', date: today() });
  addEntry({ type: 'task', text: 'Juntar comprovantes', date: addDays(today(), 1), eventos: [ev.id] });
  window.__ev = ev.id; save(false); render(); })()"""
async def roda(b, cel, esquema):
    nome = ('cel' if cel else 'pc') + ' ' + esquema; arq = nome.replace(' ', '-')
    kw = dict(viewport={'width': 390, 'height': 844}, user_agent=UA, is_mobile=True, has_touch=True) if cel else dict(viewport={'width': 1440, 'height': 900})
    c = await b.new_context(color_scheme=esquema, **kw); await c.add_init_script(INIT)
    pg = await c.new_page(); erros = []
    pg.on('pageerror', lambda e: erros.append(str(e))); pg.on('console', lambda m: erros.append(m.text) if m.type == 'error' else None)
    await pg.goto(URL); await pg.wait_for_timeout(900); await pg.evaluate(DADOS); await pg.wait_for_timeout(300)
    await pg.screenshot(path=os.path.join(SAIDA, f'revisao-evento-hoje-{arq}.png'))
    # Página do evento, com a data de término aberta
    await pg.evaluate("ui.evento = window.__ev; ui.evDfim = true; go('evento')"); await pg.wait_for_timeout(400)
    q = await pg.evaluate("""(() => { const r = s => { const x = document.querySelector(s); if (!x) return null; const b = x.getBoundingClientRect(); return { l: Math.round(b.left), r: Math.round(b.right), t: Math.round(b.top), b: Math.round(b.bottom) }; };
      const ate = [...document.querySelectorAll('.evq > .muted')].find(x => x.textContent.trim() === 'até');
      const a = ate.getBoundingClientRect();
      return { data: r('#ev-data'), ini: r('#ev-ini'), fim: r('#ev-fim'), dfim: r('#ev-dfim'), ate: { l: Math.round(a.left), r: Math.round(a.right), t: Math.round(a.top), b: Math.round(a.bottom) }, evq: r('.evq') }; })()""")
    mesma = lambda x, y: abs((x['t'] + x['b']) / 2 - (y['t'] + y['b']) / 2) <= 2
    ok(mesma(q['ini'], q['ate']) and mesma(q['ate'], q['fim']), f'{nome}: início, "até" e término na mesma linha {q}')
    ok(q['ini']['r'] < q['ate']['l'] and q['ate']['r'] < q['fim']['l'], f'{nome}: "até" entre início e término')
    if cel:
        ok(q['data']['b'] <= q['ini']['t'] and q['fim']['b'] <= q['dfim']['t'], f'{nome}: data, horários e data de término em linhas próprias')
        ok(q['data']['r'] - q['data']['l'] >= q['evq']['r'] - q['evq']['l'] - 2, f'{nome}: data na largura toda')
        ok(abs(q['fim']['r'] - q['evq']['r']) <= 2, f'{nome}: término encosta na margem direita')
    else:
        ok(mesma(q['data'], q['ini']) and mesma(q['fim'], q['dfim']), f'{nome}: Quando numa linha só no computador')
    v = await pg.evaluate("""(() => { const id = window.__ev, rows = [...document.querySelectorAll('.evpage .entries li.entry')];
      const juntar = rows.find(li => li.textContent.includes('Juntar comprovantes')), avisar = rows.find(li => li.textContent.includes('Avisar o cliente'));
      return { n: rows.length, chipJuntar: !!(juntar && juntar.querySelector('.fchip[data-act="ev-abrir"]')), citacao: !!(avisar && avisar.textContent.includes('Audiência de instrução')) }; })()""")
    ok(v['n'] >= 3, f'{nome}: registros vinculados à vista ({v["n"]})')
    ok(not v['chipJuntar'], f'{nome}: chip do próprio evento não se repete no vinculado')
    ok(v['citacao'], f'{nome}: a citação no texto continua')
    await pg.screenshot(path=os.path.join(SAIDA, f'revisao-evento-{arq}.png'), full_page=True)
    # Menu (celular)
    if cel:
        await pg.evaluate("go('menu')"); await pg.wait_for_timeout(300)
        m = await pg.evaluate("""(() => { const R = s => { const b = document.querySelector(s).getBoundingClientRect(); return [Math.round(b.left), Math.round(b.right)]; };
          return { amb: R('#mmenu .ambsel'), busca: R('#mmenu .sbusca'), linha: R('#mmenu .nav a[data-act]:not([data-v="hoje"]):not([data-v="cal"])'), alt: Math.round(document.querySelector('#mmenu .sbusca').getBoundingClientRect().height) }; })()""")
        ok(m['amb'] == m['busca'] == m['linha'], f'{nome}: seletor, Buscar e linhas na mesma margem {m}')
        ok(m['alt'] == 48, f'{nome}: Buscar com 48 px no Menu ({m["alt"]})')
        await pg.screenshot(path=os.path.join(SAIDA, f'revisao-evento-menu-{arq}.png'))
        await pg.evaluate("go('avisos')"); await pg.wait_for_timeout(300)
        await pg.screenshot(path=os.path.join(SAIDA, f'revisao-evento-avisos-{arq}.png'))
    # Ponto
    await pg.evaluate("go('ponto')"); await pg.wait_for_timeout(300)
    t = await pg.evaluate("document.querySelector('.card.stat span').textContent")
    ok('·' not in t and ': ' in t, f'{nome}: texto do prazo do ponto ({t})')
    if not cel:
        g = await pg.evaluate("""(() => { const l = document.querySelector('#ponto-copy').closest('label'), s = l.querySelector('span'), i = s.querySelector('i');
          const r = document.createRange(); r.selectNodeContents(s); const rs = [...r.getClientRects()], last = rs[rs.length - 1], ib = i.getBoundingClientRect();
          return { span: !!s, gap: Math.round(last.right - ib.right) }; })()""")
        ok(g['span'] and g['gap'] <= 8, f'{nome}: ")" colado ao exemplo na cópia mensal {g}')
    await pg.screenshot(path=os.path.join(SAIDA, f'revisao-evento-ponto-{arq}.png'))
    for vw in ('perfil', 'novidades'):
        await pg.evaluate(f"go('{vw}')"); await pg.wait_for_timeout(250)
        await pg.screenshot(path=os.path.join(SAIDA, f'revisao-evento-{vw}-{arq}.png'))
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
