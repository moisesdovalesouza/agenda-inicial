"""Faixas (1.69.0, escolhas do Moisés de 23/12):
- Calendário (computador): evento de vários dias numa pista fixa da semana; o nome vai por cima dos dias seguintes do
  trecho (--n dias), sem cortar na largura de um dia; a faixa fica na mesma altura em todos os dias; no começo da
  semana seguinte o nome volta (com →); clicar no nome sobre o dia seguinte abre o evento; o que passa das 2 pistas
  volta a aparecer como item solto; no celular, só os pontos;
- Página do dia: faixa do projeto em qualquer dia do projeto ("dia 9 de 17", "Prazo final" no último dia); no Hoje, o
  projeto da faixa não se repete nos chips;
- PDF do mês: grade "Projetos no período" com a faixa de cada projeto do início ao prazo final; PDF do dia: lista.
- 1440 px e 390 px (iPhone), claro e escuro, sem erros no console.
Uso: python3 -m http.server 8765 na raiz do repositório e python3 testes/teste_faixas_eventos.py
Capturas em testes/saida/."""
import os, re, asyncio
from playwright.async_api import async_playwright
URL = os.environ.get('AGENDA_URL', 'http://localhost:8765/index.html')
SAIDA = os.environ.get('SAIDA', os.path.join(os.path.dirname(__file__), 'saida'))
INIT = "localStorage.setItem('agendaInicial.conta','teste');"
UA = 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
falhas = []
def ok(c, m):
    print(('OK  ' if c else 'FALHA ') + m)
    if not c: falhas.append(m)
# Março de 2027: semanas de domingo a sábado; dia 7 é domingo.
DADOS = """(() => {
  ui.month = '2027-03';
  addEntry({ type: 'projeto', text: 'Mudança do escritório', inicio: '2027-03-10', date: '2027-03-18' });
  addEntry({ type: 'event', text: 'Congresso de direito administrativo em Brasília', date: '2027-03-03', time: '09:00', dataFim: '2027-03-09' });
  addEntry({ type: 'event', text: 'Curso de licitações', date: '2027-03-04', dataFim: '2027-03-05' });
  addEntry({ type: 'event', text: 'Viagem a Sobral', date: '2027-03-04', dataFim: '2027-03-06' });
  addEntry({ type: 'event', text: 'Reunião de equipe', date: '2027-03-04', time: '14:00' });
  addEntry({ type: 'projeto', text: 'Projeto de hoje', inicio: addDays(today(), -3), date: addDays(today(), 4) });
  save(false); render(); })()"""
MEDE = """() => [...document.querySelectorAll('.cal .it.evb')].filter(x => !x.classList.contains('vz')).map(x => {
  const c = x.closest('.cell'), cr = c.getBoundingClientRect(), r = x.getBoundingClientRect(), n = x.querySelector('.evn');
  const nr = n ? n.getBoundingClientRect() : null;
  return { d: c.dataset.d, id: x.dataset.id, top: Math.round(r.top - cr.top), txt: n ? n.textContent : '', n: n ? +getComputedStyle(n).getPropertyValue('--n') : 0,
    w: nr ? Math.round(nr.width) : 0, cw: Math.round(cr.width), corta: n ? n.scrollWidth > n.clientWidth + 1 : false, vis: !!(nr && nr.width > 0 && getComputedStyle(n).fontSize !== '0px') };
})"""
async def roda(b, cel, esquema):
    nome = ('cel' if cel else 'pc') + ' ' + esquema; arq = nome.replace(' ', '-')
    kw = dict(viewport={'width': 390, 'height': 844}, user_agent=UA, is_mobile=True, has_touch=True) if cel else dict(viewport={'width': 1440, 'height': 900})
    c = await b.new_context(color_scheme=esquema, **kw); await c.add_init_script(INIT)
    pg = await c.new_page(); erros = []
    pg.on('pageerror', lambda e: erros.append(str(e))); pg.on('console', lambda m: erros.append(m.text) if m.type == 'error' else None)
    await pg.goto(URL); await pg.wait_for_timeout(900); await pg.evaluate("go('cal')"); await pg.evaluate(DADOS); await pg.wait_for_timeout(400)
    m = await pg.evaluate(MEDE)
    cong = [x for x in m if x['d'] in ('2027-03-03', '2027-03-04', '2027-03-05', '2027-03-06') and 'Congresso' in (x['txt'] or 'Congresso') and x['top'] == min(y['top'] for y in m if y['d'] == '2027-03-03')]
    ini = next((x for x in m if x['d'] == '2027-03-03'), None)
    if not cel:
        ok(ini and ini['n'] == 4 and ini['w'] > ini['cw'], f'{nome}: nome do evento passa da largura de um dia (--n 4) {ini}')
        ok(ini and not ini['corta'] and ini['txt'].startswith('09:00 Congresso'), f'{nome}: nome inteiro, com o horário, no primeiro dia')
        id_c = ini['id'] if ini else None
        do_c = [x for x in m if x['id'] == id_c]
        ok(len(do_c) == 7, f'{nome}: faixa do evento nos 7 dias ({len(do_c)})')
        ok(len(set(x['top'] for x in do_c if x['d'] <= '2027-03-06')) == 1, f'{nome}: mesma altura do dia 3 ao 6 {[(x["d"], x["top"]) for x in do_c]}')
        ok(all(x['txt'] == '' for x in do_c if x['d'] in ('2027-03-04', '2027-03-05', '2027-03-06', '2027-03-08', '2027-03-09')), f'{nome}: dias seguintes sem repetir o nome')
        sem2 = next((x for x in do_c if x['d'] == '2027-03-07'), None)
        ok(sem2 and sem2['n'] == 3 and sem2['txt'].startswith('Congresso'), f'{nome}: no começo da semana seguinte o nome volta, até o dia 9 {sem2}')
        solto = await pg.evaluate("[...document.querySelectorAll('.cell[data-d=\"2027-03-04\"] .it.ev:not(.evb)')].map(x => x.textContent)")
        ok(any('Viagem a Sobral' in t for t in solto) or any('Curso de licitações' in t for t in solto), f'{nome}: o evento além das 2 pistas aparece como item solto {solto}')
        ok(any('Reunião de equipe' in t for t in solto), f'{nome}: evento de um dia continua na célula')
        sobre = await pg.evaluate("""(() => { const c = document.querySelector('.cell[data-d="2027-03-04"]'), f = c.querySelector('.it.evb:not(.vz)').getBoundingClientRect();
          return [...c.querySelectorAll('.it.ev:not(.evb)')].every(x => x.getBoundingClientRect().top >= f.bottom - 1); })()""")
        ok(sobre, f'{nome}: itens do dia ficam abaixo das faixas (sem sobrepor o nome)')
        alvo = await pg.evaluate("""(() => { const n = document.querySelector('.cell[data-d="2027-03-03"] .evn'), r = n.getBoundingClientRect(), c = n.closest('.cell').getBoundingClientRect(); return [Math.round(c.right + 30), Math.round(r.top + r.height / 2)]; })()""")
        await pg.mouse.click(alvo[0], alvo[1]); await pg.wait_for_timeout(400)
        ok(await pg.evaluate("ui.view") == 'evento', f'{nome}: clicar no nome sobre o dia seguinte abre o evento')
        await pg.evaluate("go('cal')"); await pg.wait_for_timeout(300)
    else:
        ok(m and all(not x['vis'] for x in m), f'{nome}: no celular, a faixa do evento é só ponto')
        ok(await pg.evaluate("[...document.querySelectorAll('.cal .it.evb.vz')].every(x => getComputedStyle(x).display === 'none')"), f'{nome}: pistas vazias escondidas no celular')
        ok(await pg.evaluate("[...document.querySelectorAll('.cal .it.pjb .b')].every(x => getComputedStyle(x).display === 'none')"), f'{nome}: linha do projeto sem o símbolo ◇ (só a linha de 3 px)')
    await pg.screenshot(path=os.path.join(SAIDA, f'faixas-cal-{arq}.png'))
    # Página do dia: faixa do projeto
    await pg.evaluate("ui.date = '2027-03-10'; go('day')"); await pg.wait_for_timeout(400)
    fx = await pg.evaluate("[...document.querySelectorAll('.pjdia')].map(x => ({ t: x.textContent, h: Math.round(x.getBoundingClientRect().height), p: x.style.getPropertyValue('--p') }))")
    ok(any('Mudança do escritório' in x['t'] and 'faltam 8 dias' in x['t'] and (cel or 'dia 1 de 9' in x['t']) for x in fx), f'{nome}: faixa do projeto no dia 10/03 (início) ({fx})')
    ok(all(x['h'] == (32 if cel else 24) for x in fx), f'{nome}: altura da faixa ({[x["h"] for x in fx]})')
    ok(not any('Prazo final' in x['t'] for x in fx), f'{nome}: sem "Prazo final" fora do último dia')
    await pg.screenshot(path=os.path.join(SAIDA, f'faixas-dia-{arq}.png'))
    await pg.evaluate("ui.date = '2027-03-18'; render()"); await pg.wait_for_timeout(300)
    ok(await pg.evaluate("[...document.querySelectorAll('.pjdia.dd')].some(x => x.textContent.includes('Prazo final'))"), f'{nome}: "Prazo final" em amarelo no último dia')
    await pg.evaluate("ui.date = '2027-03-20'; render()"); await pg.wait_for_timeout(300)
    ok(await pg.evaluate("!document.querySelector('.pjdia')"), f'{nome}: depois do prazo final, sem faixa')
    # Hoje: projeto na faixa, sem chip repetido
    await pg.evaluate("ui.date = today(); go('day')"); await pg.wait_for_timeout(400)
    hj = await pg.evaluate("({ fx: [...document.querySelectorAll('.pjdia')].map(x => x.textContent), ch: [...document.querySelectorAll('.pjchip')].map(x => x.textContent) })")
    ok(any('Projeto de hoje' in t and 'faltam 4 dias' in t for t in hj['fx']), f'{nome}: Hoje com a faixa do projeto {hj}')
    ok(not any('Projeto de hoje' in t for t in hj['ch']), f'{nome}: projeto da faixa não se repete nos chips')
    await pg.screenshot(path=os.path.join(SAIDA, f'faixas-hoje-{arq}.png'))
    # PDF do mês e do dia (conteúdo)
    pdf = await pg.evaluate("rpProjetos('2027-03-01', '2027-03-31')")
    ok('table class="pjg"' in pdf and 'Mudança do escritório' in pdf and len(re.findall(r'<td class="[^"]*\bon\b', pdf)) >= 9, f'{nome}: PDF do mês com a grade de projetos')
    ok('on dd' in pdf or 'on ini dd' in pdf, f'{nome}: PDF marca o prazo final')
    pdfd = await pg.evaluate("rpProjetos('2027-03-18', '2027-03-18')")
    ok('Prazo final' in pdfd and 'Mudança do escritório' in pdfd, f'{nome}: PDF do dia lista o projeto com o prazo final')
    if not cel and esquema == 'light':
        await pg.evaluate("""(() => { const [a, b] = monthRange('2027-03'); const pr = document.querySelector('#print');
          pr.innerHTML = '<div class="rp">' + rpHeader('Agenda do período', '01/03/2027 a 31/03/2027') + rpStats(a, b) + rpProjetos(a, b) + '</div>'; document.body.classList.add('printing'); })()""")
        await pg.emulate_media(media='print')
        await pg.pdf(path=os.path.join(SAIDA, 'faixas-pdf-mes.pdf'), format='A4', print_background=False)
        await pg.emulate_media(media='screen'); await pg.evaluate("document.body.classList.remove('printing'); document.querySelector('#print').innerHTML = ''")
    ok(not erros, f'{nome}: sem erros {erros}')
    await c.close()
async def main():
    os.makedirs(SAIDA, exist_ok=True)
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for cel in (False, True):
            for esq in ('light', 'dark'):
                await roda(b, cel, esq)
        await b.close()
    print('\n' + ('TUDO OK' if not falhas else f'{len(falhas)} FALHA(S)'))
    raise SystemExit(1 if falhas else 0)
asyncio.run(main())
