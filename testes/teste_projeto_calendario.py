"""Faixa do projeto no Calendário (1.57.0): do início ao Dia D (em curso: até hoje, fim aberto), na mesma pista de um
dia ao outro, nome no início e no começo de cada semana, "Dia D" no último dia, clique abre o projeto; no celular,
linha fina. 1440 e 390 px, claro e escuro. Uso: python3 -m http.server 8765 na raiz e python3 testes/teste_projeto_calendario.py"""
import os, asyncio, tempfile
from playwright.async_api import async_playwright
URL = os.environ.get('AGENDA_URL', 'http://localhost:8765/index.html')
SH = os.environ.get('SHOTS', tempfile.gettempdir()) + '/'
IPH = 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
falhas = []
def ok(c, m):
    print(('OK  ' if c else 'FALHA ') + m)
    if not c: falhas.append(m)
async def caso(b, largura, tema):
    cel = largura < 600; tag = f'{"cel" if cel else "pc"}-{tema}'
    ctx = await b.new_context(viewport={'width': largura, 'height': 844 if cel else 900}, user_agent=IPH if cel else None, color_scheme=tema, is_mobile=cel, has_touch=cel)
    await ctx.add_init_script("localStorage.setItem('agendaInicial.conta','teste');")
    pg = await ctx.new_page(); erros = []
    pg.on('pageerror', lambda e: erros.append(str(e)))
    pg.on('console', lambda m: erros.append(m.text) if m.type == 'error' else None)
    await pg.goto(URL); await pg.wait_for_timeout(900)
    # datas fixas no mês de hoje: projeto A do dia 5 ao 19 (atravessa semanas), B em curso desde o dia 10, C concluído
    await pg.evaluate("""() => {
      const mk = today().slice(0, 7), d = n => mk + '-' + String(n).padStart(2, '0');
      window.__d = d;
      addEntry({ type: 'projeto', text: 'Mudança do **escritório**', date: d(19), inicio: d(5), vinculos: [] });
      const b = addEntry({ type: 'projeto', text: 'Organizar arquivo', date: null, inicio: d(10), vinculos: [] }); b.month = null;
      const c = addEntry({ type: 'projeto', text: 'Relatório anual', date: d(8), inicio: d(6), vinculos: [] }); c.status = 'done';
      ui.month = mk; save(false); go('cal');
    }""")
    await pg.wait_for_timeout(500)
    d = lambda n: pg.evaluate(f"__d({n})")
    nA = await pg.locator('.cal .it.pjb[title*="Mudança do escritório"]').count()
    ok(nA == 15, f'{tag}: projeto com Dia D tem faixa em todos os 15 dias ({nA})')
    ini = pg.locator(f'.cal .cell[data-d="{await d(5)}"] .it.pjb.ini')
    ok(await ini.count() == 1, f'{tag}: começo da faixa no dia do início')
    fim = pg.locator(f'.cal .cell[data-d="{await d(19)}"] .it.pjb.fim.dd')
    ok(await fim.count() == 1, f'{tag}: fim da faixa no Dia D, marcado')
    if not cel:
        ok('Mudança do escritório' in await ini.inner_text(), f'{tag}: nome sem as marcas no início')
        ok('Prazo final' in await fim.inner_text(), f'{tag}: "Prazo final" no último dia')
        rot = await pg.evaluate("""() => [...document.querySelectorAll('.cal .it.pjb[title*="Mudança"]')].filter(x => x.querySelector('.pjn')).map(x => x.closest('.cell').dataset.d)""")
        bons = await pg.evaluate("r => r.every(x => parse(x).getDay() === 0 || x === __d(5))", rot)
        ok(bons and len(rot) >= 2, f'{tag}: nome repetido só no começo de cada semana ({len(rot)})')
    # mesma pista (mesma altura) dentro da semana
    tops = await pg.evaluate("""() => { const r = []; for (const x of document.querySelectorAll('.cal .it.pjb[title*="Mudança"]')){ const c = x.closest('.cell'); r.push([parse(c.dataset.d).getDay(), Math.round(x.getBoundingClientRect().top - c.getBoundingClientRect().top)]); } return r; }""")
    ok(len(set(t for _, t in tops)) == 1, f'{tag}: faixa na mesma altura em todos os dias ({set(t for _, t in tops)})')
    # em curso: até hoje, fim aberto
    t = await pg.evaluate("today()")
    nB = await pg.locator('.cal .it.pjb[title*="Organizar arquivo"]').count()
    esperadoB = await pg.evaluate("(() => { const a = __d(10), t = today(); if (t <= a) return 1; return Math.round((parse(t) - parse(a)) / 864e5) + 1; })()")
    ok(nB == esperadoB, f'{tag}: em curso vai do início até hoje ({nB}/{esperadoB})')
    ok(await pg.locator('.cal .it.pjb.aberto[title*="Organizar arquivo"]').count() == 1, f'{tag}: em curso com o fim aberto')
    ok(await pg.locator('.cal .it.pjb.done[title*="Relatório anual"]').count() == 3, f'{tag}: concluído aparece esmaecido')
    ok(await pg.locator('.cal .it.tf', has_text='Mudança').count() == 0, f'{tag}: projeto não se repete como item no Dia D')
    # pistas: no máximo 2 por semana, placeholders alinham
    mx = await pg.evaluate("Math.max(...[...document.querySelectorAll('.cal .cell')].map(c => c.querySelectorAll('.it.pjb').length))")
    ok(mx <= 2, f'{tag}: no máximo 2 pistas por dia ({mx})')
    await pg.screenshot(path=SH + f'cal-projeto-{tag}.png', full_page=True)
    # clique abre o projeto
    if not cel:
        await pg.locator(f'.cal .cell[data-d="{await d(12)}"] .it.pjb[title*="Mudança"]').click(); await pg.wait_for_timeout(400)
        ok(await pg.evaluate("ui.view === 'projeto' && semFmt(byId(ui.projId).text) === 'Mudança do escritório'"), f'{tag}: clicar na faixa abre o projeto')
    else:
        await pg.locator(f'.cal .cell[data-d="{await d(12)}"]').click(); await pg.wait_for_timeout(400)
        ok(await pg.evaluate("ui.view === 'hoje'"), f'{tag}: no celular, tocar no dia abre o dia')
    ok(not erros, f'{tag}: sem erros no console {erros[:2]}')
    await ctx.close()
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for w in (1440, 390):
            for tema in ('light', 'dark'): await caso(b, w, tema)
        await b.close()
    print('\n' + ('TUDO CERTO' if not falhas else f'{len(falhas)} FALHA(S)'))
    raise SystemExit(1 if falhas else 0)
asyncio.run(main())
