"""Revisão de qualidade (22/12) das telas da 1.67.0: busca, menu recolhido, ? de atalhos, virar caderno e projeto por tag.
- Janela do projeto: "opcional" ao lado de "Prazo final" (antes, numa linha própria, e o campo ficava 21 px abaixo do Início);
  sem o botão "Tirar o prazo final", o espaço vazio some;
- "Levar junto" (projeto a partir de uma tag): as opções separadas (antes, encostadas, com borda dupla) e a explicação
  alinhada ao texto (antes, 4 px para dentro);
- Atalhos de teclado (Configurações e cartão do ?): coluna das teclas com 96 px, para as descrições começarem na mesma
  coluna em todos os blocos (antes, cada bloco começava num lugar);
- Busca no celular: filtros numa linha só, que rola, com 32 px de altura; título do resultado em até 2 linhas (antes, cortado);
- Trecho dos cadernos na busca mantém o # das tags ("#consignado"; antes, "consignado") e o título termina em ":";
- Menu recolhido: o menu das listas abre fora da faixa do menu (antes, por cima da borda);
- 1440 px e 390 px (iPhone), claro e escuro, sem erros no console.
Uso: python3 -m http.server 8765 na raiz do repositório e python3 testes/teste_revisao_busca.py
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
DADOS = r"""(() => {
    cloudSchedule = () => {};
    const d = today();
    const a = addEntry({ text: 'Petição inicial do **Otacílio** contra o Digio #consignado', type: 'task', date: d });
    addEntry({ text: 'Conferir a procuração e os documentos pessoais', type: 'task', parent: a.id });
    window.__a = a.id;
    const longo = 'Audiência de conciliação da Maria de Fátima: ' + 'levar cópia da inicial, extratos, comprovantes e a planilha de cálculo atualizada. '.repeat(7);
    const b = addEntry({ text: longo, type: 'event', date: d, time: '14:00' });
    const b1 = addEntry({ text: 'Separar os extratos de 2024', type: 'task', parent: b.id });
    const b2 = addEntry({ text: 'Revisar a planilha', type: 'task', parent: b.id }); b2.status = 'done';
    addEntry({ text: 'Juros desde a citação', type: 'note', parent: b2.id });
    const b3 = addEntry({ text: 'Ligar para a cliente na véspera', type: 'task', parent: b.id, date: addDays(d, 1) }); b3.dataPropria = true;
    window.__b = b.id; window.__b3 = b3.id;
    addEntry({ text: 'Réplica do Veranir #consignado', type: 'task', date: addDays(d, 3) });
    addEntry({ text: 'Rever cálculo #consignado', type: 'task', month: addDays(d, 40).slice(0, 7), date: null });
    S.lists.push({ id: 'l1', title: 'Compras do escritório', items: [{ id: 'i1', text: 'Toner da impressora', done: false, level: 0 }, { id: 'i2', text: 'Pastas #consignado', done: false, level: 0 }] });
    S.files.push({ id: 'c1', kind: 'caderno', title: 'Teses do consignado', name: 'Teses.md', path: 'cadernos/Teses.md', md: '# Teses\n\nRepetição do indébito em dobro. #consignado\n', addedAt: Date.now(), updatedAt: Date.now(), entries: [] });
    S.files.push({ id: 'f1', kind: 'arquivo', name: 'extrato-otacilio.pdf', title: 'Extrato do Otacílio', path: 'arquivos/extrato.pdf', addedAt: Date.now(), entries: [], tags: ['consignado'] });
    (S.days[d] = S.days[d] || {}).notes = 'Telefonema do Otacílio sobre o desconto no benefício.';
    ui.date = d; go('hoje');
  })()"""
async def roda(b, cel, esquema):
    nome = ('cel' if cel else 'pc') + ' ' + esquema; arq = nome.replace(' ', '-')
    kw = dict(viewport={'width': 390, 'height': 844}, user_agent=UA, is_mobile=True, has_touch=True) if cel else dict(viewport={'width': 1440, 'height': 900})
    c = await b.new_context(color_scheme=esquema, **kw); await c.add_init_script(INIT)
    pg = await c.new_page(); erros = []
    pg.on('pageerror', lambda e: erros.append(str(e))); pg.on('console', lambda m: erros.append(m.text) if m.type == 'error' else None)
    await pg.goto(URL); await pg.wait_for_timeout(1000); await pg.evaluate(DADOS); await pg.wait_for_timeout(400)
    # Painel da busca
    await pg.evaluate("bgAbrirPainel()"); await pg.fill('#bg-q', 'otacilio'); await pg.wait_for_timeout(400)
    f = await pg.evaluate("[...document.querySelectorAll('#bg-fil button')].map(b => { const r = b.getBoundingClientRect(); return [Math.round(r.top), Math.round(r.height)]; })")
    t = await pg.evaluate("(() => { const x = document.querySelector('#bg-res .bgit .bgt'); return [Math.round(x.getBoundingClientRect().height), x.scrollWidth > x.clientWidth + 1]; })()")
    if cel:
        ok(len({x[0] for x in f}) == 1 and all(x[1] == 32 for x in f), f'{nome}: filtros numa linha só, com 32 px {f}')
        ok(t[0] >= 40 and not t[1], f'{nome}: título comprido do resultado em 2 linhas, sem corte {t}')
    else:
        ok(all(x[1] == 24 for x in f), f'{nome}: filtros com 24 px no computador')
        ok(t[0] == 20, f'{nome}: título numa linha no computador')
    await pg.screenshot(path=os.path.join(SAIDA, f'revisao-busca-painel-{arq}.png'))
    # Página Busca: trecho do caderno com o # da tag
    await pg.evaluate("bgFechar(); BG.q = 'consignado'; go('busca')"); await pg.wait_for_timeout(700)
    tr = await pg.evaluate("(() => { const x = document.querySelector('#bgp-res .bgit[data-tipo=caderno] .bgs'); return x ? x.textContent : ''; })()")
    ok('#consignado' in tr and 'Teses:' in tr, f'{nome}: trecho do caderno com o # da tag e o título com ":" ({tr})')
    await pg.screenshot(path=os.path.join(SAIDA, f'revisao-busca-pagina-{arq}.png'), full_page=True)
    # Projeto a partir da tag
    await pg.evaluate("ui.tag = 'consignado'; go('tag')"); await pg.wait_for_timeout(300)
    await pg.evaluate("projTagAbrir('consignado')"); await pg.wait_for_timeout(400)
    m = await pg.evaluate("""(() => { const R = s => document.querySelector(s).getBoundingClientRect();
      const ls = [...document.querySelectorAll('.projm .levar .chk')].map(l => { const r = l.getBoundingClientRect(), sp = l.querySelector('span'), sm = l.querySelector('small');
        return { top: r.top, bot: r.bottom, txt: sp.getBoundingClientRect().left, sm: sm ? sm.getBoundingClientRect().left : null }; });
      return { ini: R('#pj-ini').top, fim: R('#pj-fim').top, iniL: R('#pj-ini').left, fimL: R('#pj-fim').left,
        semPrazo: getComputedStyle(document.querySelector('.pjsemprazo')).display,
        vaos: ls.slice(1).map((l, i) => Math.round(l.top - ls[i].bot)), recuo: ls.map(l => Math.round(l.sm - l.txt)) }; })()""")
    if cel: ok(m['fimL'] == m['iniL'], f'{nome}: Início e Prazo final na mesma coluna no celular')
    else: ok(abs(m['ini'] - m['fim']) < 1, f'{nome}: Início e Prazo final na mesma altura ({m["ini"]} e {m["fim"]})')
    ok(m['semPrazo'] == 'none', f'{nome}: sem o botão "Tirar o prazo final", o espaço some')
    ok(m['vaos'] and all(v >= 4 for v in m['vaos']), f'{nome}: opções de "Levar junto" separadas {m["vaos"]}')
    ok(all(r == 0 for r in m['recuo']), f'{nome}: explicação alinhada ao texto da opção {m["recuo"]}')
    await pg.screenshot(path=os.path.join(SAIDA, f'revisao-busca-tagproj-{arq}.png'))
    await pg.evaluate("closeModal(); go('hoje')"); await pg.wait_for_timeout(300)
    await pg.evaluate("cadVirarModal(byId(window.__b))"); await pg.wait_for_timeout(400)
    await pg.screenshot(path=os.path.join(SAIDA, f'revisao-busca-cadv-{arq}.png'))
    await pg.evaluate("closeModal()")
    if not cel:
        # Cartão do ?
        await pg.hover('#qtext'); await pg.wait_for_timeout(200)
        await pg.hover('.kq'); await pg.wait_for_timeout(300)
        k = await pg.evaluate("(() => { const l = document.querySelector('#kqcard .kql'); return l ? getComputedStyle(l).gridTemplateColumns.split(' ')[0] : ''; })()")
        ok(k == '96px', f'{nome}: cartão do ? com a coluna das teclas de 96 px ({k})')
        await pg.screenshot(path=os.path.join(SAIDA, f'revisao-busca-kq-{arq}.png'))
        # Menu recolhido e listas
        await pg.mouse.move(800, 100); await pg.evaluate("alternarMini()"); await pg.wait_for_timeout(500)
        await pg.click('[data-act="side-listas"]'); await pg.wait_for_timeout(300)
        lm = await pg.evaluate("[document.querySelector('#fmenu.listamenu').getBoundingClientRect().left, document.getElementById('side').getBoundingClientRect().right]")
        ok(lm[0] >= lm[1] + 4, f'{nome}: menu das listas fora da faixa do menu recolhido {lm}')
        await pg.screenshot(path=os.path.join(SAIDA, f'revisao-busca-mini-{arq}.png'))
        await pg.evaluate("closeMenu(); alternarMini()")
    # Configurações › Atalhos
    await pg.evaluate("go('config')"); await pg.wait_for_timeout(300)
    if not cel:
        d = await pg.evaluate("""[...document.querySelectorAll('.atalhos-cfg .kql')].map(l => { const s = l.querySelector(':scope > span:not(.kbd)'); return Math.round(s.getBoundingClientRect().left - l.getBoundingClientRect().left); })""")
        ok(len(set(d)) == 1, f'{nome}: descrições dos atalhos na mesma coluna em todos os blocos {d}')
        await pg.evaluate("document.getElementById('atalhos').scrollIntoView()"); await pg.wait_for_timeout(200)
        await pg.screenshot(path=os.path.join(SAIDA, f'revisao-busca-atalhos-{arq}.png'))
    ok(not erros, f'{nome}: sem erros {erros}')
    await c.close()
async def main():
    os.makedirs(SAIDA, exist_ok=True)
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for cel in (False, True):
            for e in ('light', 'dark'): await roda(b, cel, e)
        await b.close()
    print('\n' + ('TUDO CERTO' if not falhas else f'{len(falhas)} FALHA(S)'))
    raise SystemExit(1 if falhas else 0)
asyncio.run(main())
