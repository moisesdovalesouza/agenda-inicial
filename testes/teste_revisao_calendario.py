"""Revisão de qualidade (19/12): Calendário, Registro futuro e Configurações.
- Calendário (computador): o nome do projeto na faixa vai até o fim do trecho na semana, por cima das células seguintes,
  em vez de cortar na largura de um dia ("Mudança do escri…"); quando o trecho acaba no prazo final, o nome para antes
  do "Prazo final"; nome comprido termina em reticências; no celular, a faixa continua só a linha de 3 px;
- Configurações: o subtítulo diz onde os dados ficam de verdade (no celular não há pasta: "Salvo neste aparelho");
  a dica de instalar segue o aparelho (no iPhone, Safari › Compartilhar › Adicionar à Tela de Início);
- Recuperar registros apagados: cada linha em colunas (caixa, símbolo, texto, origem à direita); antes, o
  "label.chk" desfazia a grade e a origem ficava colada no texto, sem o símbolo;
- Registro futuro: capturas (sem mudança de desenho);
- 1440 px e 390 px (iPhone), claro e escuro, sem erros no console.
Uso: python3 -m http.server 8765 na raiz do repositório e python3 testes/teste_revisao_calendario.py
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
# Datas fixas num mês conhecido (março de 2027: dia 1 é segunda-feira).
DADOS = """(() => {
  ui.month = '2027-03';
  addEntry({ type: 'projeto', text: 'Mudança do escritório', inicio: '2027-03-02', date: '2027-03-18' });
  addEntry({ type: 'projeto', text: 'Projeto com um nome muito comprido que não cabe nem na semana inteira do calendário mensal', inicio: '2027-03-08', date: '2027-03-30' });
  addEntry({ type: 'event', text: 'Reunião de equipe', date: '2027-03-03', time: '09:00' });
  const del = addEntry({ type: 'task', text: 'Registro apagado de teste', date: today() }); save(false);
  S.entries = S.entries.filter(e => e !== del); save(false); render(); })()"""
# Para cada nome de projeto visível: largura do nome, largura da célula, direita do nome e esquerda do "Prazo final" na mesma linha.
MEDE = """() => [...document.querySelectorAll('.cal .it.pjb .pjn')].map(n => {
  const cel = n.closest('.cell').getBoundingClientRect(), r = n.getBoundingClientRect(), y = r.top + r.height / 2;
  const pd = [...document.querySelectorAll('.cal .pjd')].map(x => x.getBoundingClientRect()).find(x => Math.abs(x.top + x.height / 2 - y) < 3 && x.left > r.left);
  return { txt: n.textContent.slice(0, 24), n: +getComputedStyle(n).getPropertyValue('--n') || 1, w: Math.round(r.width), cw: Math.round(cel.width), dir: Math.round(r.right), pd: pd ? Math.round(pd.left) : null,
    corta: n.scrollWidth > n.clientWidth + 1, vis: r.width > 0 };
})"""
async def roda(b, cel, esquema):
    nome = ('cel' if cel else 'pc') + ' ' + esquema; arq = nome.replace(' ', '-')
    kw = dict(viewport={'width': 390, 'height': 844}, user_agent=UA, is_mobile=True, has_touch=True) if cel else dict(viewport={'width': 1440, 'height': 900})
    c = await b.new_context(color_scheme=esquema, **kw); await c.add_init_script(INIT)
    pg = await c.new_page(); erros = []
    pg.on('pageerror', lambda e: erros.append(str(e))); pg.on('console', lambda m: erros.append(m.text) if m.type == 'error' else None)
    await pg.goto(URL); await pg.wait_for_timeout(900); await pg.evaluate("go('cal')"); await pg.evaluate(DADOS); await pg.wait_for_timeout(400)
    m = await pg.evaluate(MEDE)
    if not cel:
        ok(any(x['n'] > 1 and x['w'] > x['cw'] for x in m), f'{nome}: nome do projeto passa da largura de um dia {[(x["txt"], x["n"], x["w"], x["cw"]) for x in m]}')
        ok(all(x['w'] <= x['n'] * x['cw'] for x in m), f'{nome}: nome não passa do fim do trecho na semana')
        ok(all(x['pd'] is None or x['dir'] <= x['pd'] - 4 for x in m), f'{nome}: nome para antes do "Prazo final" {[(x["txt"], x["dir"], x["pd"]) for x in m if x["pd"]]}')
        ok(any(x['pd'] for x in m), f'{nome}: há trecho que acaba no prazo final para conferir')
        ok(any(x['corta'] and x['txt'].startswith('Projeto com') for x in m), f'{nome}: nome comprido termina em reticências')
        ok(not any(x['corta'] for x in m if x['txt'].startswith('Mudança')), f'{nome}: nome curto inteiro')
        # Clicar no nome por cima da célula seguinte abre o projeto
        alvo = await pg.evaluate("""(() => { const n = [...document.querySelectorAll('.cal .pjn')].find(x => x.textContent.startsWith('Projeto com')); const r = n.getBoundingClientRect(), c = n.closest('.cell').getBoundingClientRect(); return [Math.round(c.right + 40), Math.round(r.top + r.height / 2)]; })()""")
        await pg.mouse.click(alvo[0], alvo[1]); await pg.wait_for_timeout(400)
        ok(await pg.evaluate("ui.view") == 'projeto', f'{nome}: clicar no nome sobre o dia seguinte abre o projeto')
        await pg.evaluate("go('cal')"); await pg.wait_for_timeout(300)
    else:
        ok(all(not x['vis'] for x in m), f'{nome}: no celular, a faixa não mostra o nome (linha de 3 px)')
    await pg.screenshot(path=os.path.join(SAIDA, f'revisao-cal-{arq}.png'))
    # Registro futuro
    await pg.evaluate("go('futuro')"); await pg.wait_for_timeout(300)
    await pg.screenshot(path=os.path.join(SAIDA, f'revisao-futuro-{arq}.png'))
    # Configurações: subtítulo e dica de instalar
    await pg.evaluate("go('config')"); await pg.wait_for_timeout(300)
    sub = await pg.evaluate("document.querySelector('.page .sub').textContent")
    if cel: ok(sub == 'Salvo neste aparelho.', f'{nome}: subtítulo no celular sem a pasta ({sub})')
    else: ok('autorizar a pasta' in sub, f'{nome}: subtítulo no computador sem a pasta autorizada ({sub})')
    dica = await pg.evaluate("(document.querySelector('.appcard .hint') || {}).textContent || ''")
    if cel: ok('Safari' in dica and 'Tela de Início' in dica, f'{nome}: dica de instalar do iPhone ({dica})')
    else: ok('Instalar página como app' in dica, f'{nome}: dica de instalar do computador ({dica})')
    # Recuperar registros apagados
    await pg.evaluate("recupAbrir()"); await pg.wait_for_timeout(500)
    g = await pg.evaluate("""(() => { const r = document.querySelector('.recrow'), cs = getComputedStyle(r), o = r.querySelector(':scope > small').getBoundingClientRect(), t = r.querySelector('.rt').getBoundingClientRect(), R = r.getBoundingClientRect();
      return { disp: cs.display, origemDir: Math.round(R.right - o.right), vao: Math.round(o.left - t.right), simbolo: !!r.querySelector('span svg') }; })()""")
    ok(g['disp'] == 'grid', f'{nome}: linha da recuperação em grade ({g["disp"]})')
    ok(g['origemDir'] <= 16, f'{nome}: origem encostada à direita ({g})')
    ok(g['simbolo'], f'{nome}: símbolo do registro à vista')
    await pg.screenshot(path=os.path.join(SAIDA, f'revisao-recup-{arq}.png'))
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
