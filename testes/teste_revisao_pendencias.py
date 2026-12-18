"""Revisão de qualidade (18/12): banco de pendências e períodos (1.65.0) nas telas.
- Linhas de período (.jrow) no Hoje (faixa Neste período), em Pendências e no Planejamento do projeto: o símbolo,
  o rótulo ("Último dia: hoje") e os botões ficam na altura da primeira linha do texto, também quando o texto
  quebra em duas linhas (antes, no computador, ficavam no meio do bloco; no celular, o símbolo 10 px acima do texto);
- Pendências: as linhas de dia (.prow) e as de período (.jrow) começam na mesma coluna (antes, 4 px de diferença);
- Nova pendência e Quando: as opções de mês e semana usam o amarelo da agenda (antes, o azul do navegador);
- telas em 1440 px e 390 px (iPhone), claro e escuro, sem erros no console.
Uso: python3 -m http.server 8765 na raiz do repositório e python3 testes/teste_revisao_pendencias.py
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
DADOS = """(() => { const t = today(), s = segundaDe(t), m = t.slice(0, 7);
  const mk = (txt, j, o) => { const e = addEntry(Object.assign({ type: 'task', text: txt, date: null }, o || {})); porNaJanela(e, j); return e; };
  mk('Revisar o contrato de **manutenção** com uma descrição bem longa para a linha quebrar no celular e também no computador estreito', { tipo: 'intervalo', de: addDays(t, -2), ate: t });
  mk('Ligar para o fornecedor', { tipo: 'intervalo', de: addDays(t, -1), ate: addDays(t, 3) });
  mk('Fechar o relatório mensal', { tipo: 'mes', de: m + '-01', ate: fimDoMes(m) });
  mk('Preparar a apresentação', janelaRapida('semana:1'));
  mk('Ideia sem data', { tipo: 'aberto' });
  mk('Coisa que ficou para trás', { tipo: 'intervalo', de: addDays(t, -20), ate: addDays(t, -10) });
  addEntry({ type: 'task', text: 'Pendência antiga de dia', date: addDays(t, -3), status: 'open' });
  addEntry({ type: 'task', text: 'Registro do dia', date: t });
  const p = addEntry({ type: 'projeto', text: 'Mudança do escritório', date: addDays(t, 40), inicio: addDays(t, -5) });
  const a = addEntry({ type: 'task', text: 'Cotar transportadoras com três empresas diferentes e comparar prazos, preços e seguro da carga', parent: p.id, date: t }); porNaJanela(a, { tipo: 'intervalo', de: t, ate: addDays(t, 2) });
  const b = addEntry({ type: 'task', text: 'Escolher os móveis', parent: p.id, date: t }); porNaJanela(b, { tipo: 'aberto' });
  window.__pj = p.id; save(false); render(); })()"""
# Para cada .jrow visível: [centro do símbolo, centro da 1ª linha do texto, centro do rótulo, centro dos botões] em relação ao alto da linha.
MEDE = """(sel) => [...document.querySelectorAll(sel + ' .jrow')].map(r => {
  const R = r.getBoundingClientRect(), c = x => x ? Math.round((x.getBoundingClientRect().top + x.getBoundingClientRect().height / 2 - R.top) * 2) / 2 : null;
  const tt = r.querySelector('.tt'), pt = parseFloat(getComputedStyle(tt).paddingTop), lh = parseFloat(getComputedStyle(tt).lineHeight);
  const bt = r.querySelector('.jacts .btn');
  return { tb: c(r.querySelector('.tb svg')), l1: Math.round((tt.getBoundingClientRect().top - R.top + pt + lh / 2) * 2) / 2, jr: c(r.querySelector('.jr')), bt: c(bt), linhas: Math.round(tt.getBoundingClientRect().height / lh), txt: tt.textContent.trim().slice(0, 20) };
})"""
def confere(nome, onde, rows, cel):
    ok(len(rows) > 0, f'{nome}: {onde} tem linhas de período ({len(rows)})')
    ok(any(r['linhas'] >= 2 for r in rows), f'{nome}: {onde} tem um texto em duas linhas para conferir')
    ok(all(abs(r['tb'] - r['l1']) <= 1 for r in rows), f'{nome}: {onde}: símbolo na primeira linha {[(r["txt"], r["tb"], r["l1"]) for r in rows]}')
    if not cel:
        ok(all(abs(r['jr'] - r['l1']) <= 1 for r in rows), f'{nome}: {onde}: rótulo na primeira linha {[(r["jr"], r["l1"]) for r in rows]}')
        ok(all(r['bt'] is None or abs(r['bt'] - r['l1']) <= 1 for r in rows), f'{nome}: {onde}: botões na primeira linha {[(r["bt"], r["l1"]) for r in rows]}')
    else:
        ok(all(r['bt'] is None or abs(r['bt'] - r['l1']) <= 2 for r in rows), f'{nome}: {onde}: ⋯ na primeira linha {[(r["bt"], r["l1"]) for r in rows]}')
async def roda(b, cel, esquema):
    nome = ('cel' if cel else 'pc') + ' ' + esquema; arq = nome.replace(' ', '-')
    kw = dict(viewport={'width': 390, 'height': 844}, user_agent=UA, is_mobile=True, has_touch=True) if cel else dict(viewport={'width': 1440, 'height': 900})
    c = await b.new_context(color_scheme=esquema, **kw); await c.add_init_script(INIT)
    pg = await c.new_page(); erros = []
    pg.on('pageerror', lambda e: erros.append(str(e))); pg.on('console', lambda m: erros.append(m.text) if m.type == 'error' else None)
    await pg.goto(URL); await pg.wait_for_timeout(900); await pg.evaluate(DADOS); await pg.wait_for_timeout(300)
    # Hoje: faixa Neste período
    confere(nome, 'Hoje', await pg.evaluate(MEDE, '.jfaixa'), cel)
    await pg.evaluate("document.querySelector('.jfaixa').scrollIntoView({block: 'center'})"); await pg.wait_for_timeout(150)
    await pg.screenshot(path=os.path.join(SAIDA, f'revisao-pend-hoje-{arq}.png'))
    # Pendências
    await pg.evaluate("go('pendencias')"); await pg.wait_for_timeout(400)
    confere(nome, 'Pendências', await pg.evaluate(MEDE, '.pendp'), cel)
    x = await pg.evaluate("[document.querySelector('.pendp .jrow .tb'), document.querySelector('.pendp .prow .tb')].map(e => e && Math.round(e.getBoundingClientRect().left))")
    ok(x[0] is not None and x[0] == x[1], f'{nome}: linhas de dia e de período na mesma coluna ({x})')
    await pg.screenshot(path=os.path.join(SAIDA, f'revisao-pend-pagina-{arq}.png'))
    await pg.evaluate("document.querySelector('.jgrp[data-g=\"atras\"]').scrollIntoView({block: 'center'})"); await pg.wait_for_timeout(150)
    await pg.screenshot(path=os.path.join(SAIDA, f'revisao-pend-atras-{arq}.png'))
    # Nova pendência: opções de semana com o amarelo da agenda
    await pg.click('[data-act="np-novo"]'); await pg.wait_for_timeout(400)
    await pg.click('.qtabs [data-k="semana"]'); await pg.wait_for_timeout(200)
    cor = await pg.evaluate("(() => { const i = document.querySelector('.qpan[data-qk=\"semana\"] input'); return [getComputedStyle(i).accentColor, getComputedStyle(document.documentElement).getPropertyValue('--accent').trim()]; })()")
    ok(cor[0] not in ('auto', '') , f'{nome}: opções de período com a cor da agenda ({cor})')
    await pg.screenshot(path=os.path.join(SAIDA, f'revisao-pend-nova-{arq}.png'))
    await pg.evaluate("CEL ? fecharFolha() : closeModal()"); await pg.wait_for_timeout(300)
    # Planejamento do projeto
    await pg.evaluate("ui.projId = window.__pj; go('projeto')"); await pg.wait_for_timeout(400)
    confere(nome, 'Planejamento', await pg.evaluate(MEDE, '.page'), cel)
    await pg.evaluate("document.querySelector('#pj-plan').scrollIntoView({block: 'start'})"); await pg.wait_for_timeout(150)
    await pg.screenshot(path=os.path.join(SAIDA, f'revisao-pend-projeto-{arq}.png'))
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
