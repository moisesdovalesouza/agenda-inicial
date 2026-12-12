"""Revisão de qualidade (12/12): caderno aberto, leitor, Tags e Novidades.
- título longo do caderno quebra a linha (antes sumia à direita no celular) e o renomear continua salvando;
- barra do caderno no celular numa linha só (rola para o lado), sem a dica de teclado;
- leitor no celular em tela cheia, com o nome e o Fechar sempre à vista (antes o Fechar ficava fora da tela);
- página da tag: cadernos com o mesmo cartão de Cadernos e listas em linhas com ícone pequeno;
- Novidades em ordem de versão (a mais nova primeiro).
Uso: python3 -m http.server 8765 na raiz do repositório e python3 testes/teste_revisao_leitor.py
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
  addEntry({ type: 'task', text: 'Revisar **contrato** #trabalho', date: t, status: 'open' });
  S.lists.push({ id: 'l1', title: 'Compras para o escritório', items: [{ id: uid(), text: 'Papel #trabalho', done: false, level: 0 }], notes: '', createdAt: Date.now() });
  const md = '# Ata\\n\\nTexto com **negrito** #trabalho.\\n';
  S.files.push({ id: 'nb1', kind: 'caderno', title: 'Ata da reunião de planejamento anual com a equipe toda', name: 'Ata.md', path: 'cadernos/Ata.md', md, size: md.length, date: t, addedAt: Date.now(), updatedAt: Date.now(), link: '', entries: [], preview: 'Texto com negrito #trabalho.' });
  UP.hist = [{ version: '1.46.3', notes: ['a'] }, { version: '1.47.0', notes: ['b'] }, { version: '1.46.2', notes: ['c'] }];
  save(false); })()"""
async def roda(b, cel, esquema):
    nome = ('cel' if cel else 'pc') + ' ' + esquema; arq = nome.replace(' ', '-')
    kw = dict(viewport={'width': 390, 'height': 844}, user_agent=UA, is_mobile=True, has_touch=True) if cel else dict(viewport={'width': 1440, 'height': 900})
    c = await b.new_context(color_scheme=esquema, **kw); await c.add_init_script(INIT)
    pg = await c.new_page(); erros = []
    pg.on('pageerror', lambda e: erros.append(str(e))); pg.on('console', lambda m: erros.append(m.text) if m.type == 'error' else None)
    await pg.goto(URL); await pg.wait_for_timeout(900); await pg.evaluate(DADOS)
    # Caderno: título inteiro à vista
    await pg.evaluate("nbOpen('nb1')"); await pg.wait_for_timeout(500)
    r = await pg.evaluate("(() => { const t = document.querySelector('#nb-title'), b = t.getBoundingClientRect(); return [t.tagName, t.scrollHeight <= t.clientHeight + 1, b.right <= document.documentElement.clientWidth, b.height]; })()")
    ok(r[0] == 'TEXTAREA' and r[1] and r[2], f'{nome}: título do caderno todo à vista ({r})')
    if cel: ok(r[3] > 60, f'{nome}: título longo quebra a linha no celular ({r[3]})')
    await pg.fill('#nb-title', 'Ata nova'); await pg.evaluate("document.querySelector('#nb-title').dispatchEvent(new Event('change', { bubbles: true }))"); await pg.wait_for_timeout(300)
    ok(await pg.evaluate("nbById('nb1').title") == 'Ata nova', f'{nome}: renomear o caderno salva')
    h = await pg.evaluate("document.querySelector('#nb-title').getBoundingClientRect().height")
    ok(h < 60, f'{nome}: título curto volta a uma linha ({h})')
    barra = await pg.evaluate("(() => { const b = document.querySelector('#nbbar'), d = document.querySelector('.nb-dica'); return [b.getBoundingClientRect().height, getComputedStyle(d).display]; })()")
    if cel: ok(barra[0] <= 48 and barra[1] == 'none', f'{nome}: barra do caderno numa linha, sem dica ({barra})')
    else: ok(barra[1] != 'none', f'{nome}: dica de teclado no computador')
    await pg.screenshot(path=os.path.join(SAIDA, f'revisao2-caderno-{arq}.png'))
    # Leitor: Fechar à vista, tela cheia no celular
    await pg.evaluate("openViewer([{ name: 'Relatório de atividades do mês de dezembro.csv', path: 'arquivos/2026-12/r.csv', file: new File(['Nome;Valor\\nJoão;1.234,56\\n'], 'r.csv') }], 0)"); await pg.wait_for_timeout(600)
    v = await pg.evaluate("(() => { const x = document.querySelector('[data-act=\"v-close\"]').getBoundingClientRect(), p = document.querySelector('.vpanel').getBoundingClientRect(), n = document.querySelector('#vbar .nm').getBoundingClientRect(); return [x.right <= innerWidth && x.width > 0, p.left, n.width]; })()")
    ok(v[0] and v[2] > 40, f'{nome}: leitor com nome e Fechar à vista ({v})')
    if cel: ok(v[1] == 0, f'{nome}: leitor em tela cheia no celular')
    await pg.screenshot(path=os.path.join(SAIDA, f'revisao2-leitor-{arq}.png'))
    await pg.click('[data-act="v-close"]'); await pg.wait_for_timeout(200)
    ok(await pg.evaluate("document.querySelector('#viewer').hidden"), f'{nome}: Fechar fecha o leitor')
    # Tag: cartão do caderno e listas em linhas
    await pg.evaluate("ui.tag = 'trabalho'; go('tag')"); await pg.wait_for_timeout(400)
    t = await pg.evaluate("(() => { const s = document.querySelector('.tglis a svg').getBoundingClientRect(), a = document.querySelector('.tglis a').getBoundingClientRect(); return [s.width, a.height, !!document.querySelector('.sec .nb-card .meta')]; })()")
    ok(t[0] <= 20 and 28 <= t[1] <= 36 and t[2], f'{nome}: página da tag com listas em linhas e cartão de caderno ({t})')
    await pg.screenshot(path=os.path.join(SAIDA, f'revisao2-tag-{arq}.png'), full_page=True)
    # Novidades: ordem de versão
    await pg.evaluate("go('novidades')"); await pg.wait_for_timeout(300)
    vs = await pg.evaluate("[...document.querySelectorAll('.nvver summary b')].map(b => b.textContent.replace('Versão ', ''))")
    num = lambda v: tuple(int(x) for x in v.split('.'))
    ok(len(vs) >= 3 and vs == sorted(vs, key=num, reverse=True), f'{nome}: Novidades em ordem de versão ({vs[:4]}…)')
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
