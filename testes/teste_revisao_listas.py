"""Revisão de qualidade (30/12): Projetos, página do projeto, Lista, Cadernos, Tags, Registro futuro e Equipe.
- Barra de cima do celular: botão com borda ou preenchido (Novo projeto, Editar, Criar projeto) com 32 px e a 16 px da
  borda direita (antes, 40 px encostado a 4 px da borda);
- título da lista quebra a linha (antes, cortado à direita no celular); Enter no título vai para o campo de item novo;
- no celular, registro e item de lista com dois selos ou mais levam os selos para a linha de baixo (antes, o texto
  ficava espremido numa coluna estreita, quatro linhas no Registro futuro);
- Cadernos no celular: o texto não fala mais da pasta (o celular não tem pasta); o caminho do caderno aberto diz
  "Neste aparelho" e a barra não mostra Bloco de Notas, pasta e compartilhar; o cartão "Novo caderno" com 48 px;
- caminho da barra de cima (Tags / #tag) sem sublinhado;
- "Limpar concluídos" alinhado à margem da página;
- 1440 px e 390 px (iPhone), claro e escuro, sem erros no console.
Uso: python3 -m http.server 8765 na raiz do repositório e python3 testes/teste_revisao_listas.py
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
 const p = addEntry({ type: 'projeto', text: 'Mudança do escritório para o centro da cidade com toda a equipe', inicio: addDays(t, -3), date: addDays(t, 40), desc: 'Planejar **tudo**. #mudanca' });
 addEntry({ type: 'task', text: 'Contratar transportadora', date: t, parent: p.id, dataPropria: true });
 S.lists.push({ id: 'l1', title: 'Compras para o escritório novo no centro', items: [
   { id: uid(), text: 'Papel A4 **10 resmas** #trabalho', done: false, level: 0 },
   { id: uid(), text: 'Canetas azuis e pretas', done: true, level: 1 },
   { id: uid(), text: 'Cadeiras', done: false, level: 0 } ], notes: '', createdAt: Date.now() });
 const md = '# Ata\\n\\nTexto #trabalho.';
 S.files.push({ id: 'nb1', kind: 'caderno', title: 'Ata da reunião', name: 'Ata.md', path: 'cadernos/Ata.md', md, size: md.length, date: t, addedAt: Date.now(), updatedAt: Date.now(), link: '', entries: [], preview: 'Texto #trabalho.' });
 addEntry({ type: 'task', text: 'Organizar documentos #trabalho', date: t });
 window.__p = p.id; save(false); render(); })()"""
R = """s => { const x = document.querySelector(s); if (!x) return null; const b = x.getBoundingClientRect(); return { l: Math.round(b.left), r: Math.round(b.right), t: Math.round(b.top), b: Math.round(b.bottom), h: Math.round(b.height) }; }"""
async def roda(b, cel, esquema):
    nome = ('cel' if cel else 'pc') + ' ' + esquema; arq = nome.replace(' ', '-')
    kw = dict(viewport={'width': 390, 'height': 844}, user_agent=UA, is_mobile=True, has_touch=True) if cel else dict(viewport={'width': 1440, 'height': 900})
    c = await b.new_context(color_scheme=esquema, **kw); await c.add_init_script(INIT)
    pg = await c.new_page(); erros = []
    pg.on('pageerror', lambda e: erros.append(str(e))); pg.on('console', lambda m: erros.append(m.text) if m.type == 'error' else None)
    await pg.goto(URL); await pg.wait_for_timeout(900); await pg.evaluate(DADOS); await pg.wait_for_timeout(300)
    vw = 390 if cel else 1440
    # Barra de cima: botões com borda
    for tela, js in (('projetos', "go('projetos')"), ('projeto', "ui.projId = window.__p; go('projeto')"), ('tag', "ui.tag = 'trabalho'; go('tag')")):
        await pg.evaluate(js); await pg.wait_for_timeout(350)
        bt = await pg.evaluate(f"({R})('.topbar .tools .btn:not(.ghost)')")
        if cel:
            ok(bt and bt['h'] == 32 and vw - bt['r'] == 16, f'{nome}: botão da barra em {tela} com 32 px a 16 px da borda {bt}')
        else:
            ok(bt and bt['h'] == 28, f'{nome}: botão da barra em {tela} sem mudança no computador {bt}')
        await pg.screenshot(path=os.path.join(SAIDA, f'revisao-listas-{tela}-{arq}.png'))
    sub = await pg.evaluate("getComputedStyle(document.querySelector('.topbar .crumbs a')).textDecorationLine")
    ok(sub == 'none', f'{nome}: caminho da barra sem sublinhado ({sub})')
    # Lista: título quebra a linha
    await pg.evaluate("ui.listId = 'l1'; go('lista')"); await pg.wait_for_timeout(400)
    t = await pg.evaluate("(() => { const t = document.querySelector('#ltitle'); return { tag: t.tagName, cabe: t.scrollHeight <= t.clientHeight + 1 && t.scrollWidth <= t.clientWidth + 1, h: t.getBoundingClientRect().height, dentro: t.getBoundingClientRect().right <= innerWidth }; })()")
    ok(t['tag'] == 'TEXTAREA' and t['cabe'] and t['dentro'], f'{nome}: título da lista inteiro, sem cortar {t}')
    if cel: ok(t['h'] > 50, f'{nome}: título longo da lista em duas linhas no celular ({t["h"]})')
    lim = await pg.evaluate(f"(() => {{ const r = document.createRange(); r.selectNodeContents(document.querySelector('[data-act=\"li-clear\"]')); return [Math.round(r.getBoundingClientRect().left), Math.round(document.querySelector('.page .kicker').getBoundingClientRect().left)]; }})()")
    ok(abs(lim[0] - lim[1]) <= 1, f'{nome}: "Limpar concluídos" na margem da página {lim}')
    if cel:
        m = await pg.evaluate(f"(() => {{ const li = [...document.querySelectorAll('.check')].find(x => x.textContent.includes('Papel')); const tx = li.querySelector('.txt').getBoundingClientRect(), me = li.querySelector('.meta').getBoundingClientRect(); return {{ abaixo: me.top >= tx.bottom - 1, larg: Math.round(tx.width) }}; }})()")
        ok(m['abaixo'] and m['larg'] > 250, f'{nome}: item com dois selos leva os selos para baixo {m}')
    await pg.screenshot(path=os.path.join(SAIDA, f'revisao-listas-lista-{arq}.png'), full_page=True)
    # Renomear: Enter vai para o item novo, sem quebrar a linha
    await pg.click('#ltitle'); await pg.keyboard.press('End'); await pg.keyboard.type(' 2'); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(200)
    r = await pg.evaluate("[S.lists.find(x => x.id === 'l1').title, document.activeElement.id]")
    ok(r[0] == 'Compras para o escritório novo no centro 2' and r[1] == 'litext', f'{nome}: renomear a lista e Enter vai ao item novo {r}')
    # Registro futuro: projeto com dois selos
    await pg.evaluate("go('futuro')"); await pg.wait_for_timeout(400)
    if cel:
        f = await pg.evaluate("(() => { const li = [...document.querySelectorAll('li.entry')].find(x => x.textContent.includes('Mudança')); const tx = li.querySelector('.txt').getBoundingClientRect(), me = li.querySelector('.meta').getBoundingClientRect(); return { abaixo: me.top >= tx.bottom - 1, larg: Math.round(tx.width), linhas: Math.round(tx.height / 24) }; })()")
        ok(f['abaixo'] and f['linhas'] <= 2, f'{nome}: registro com dois selos no Registro futuro não espreme o texto {f}')
    await pg.screenshot(path=os.path.join(SAIDA, f'revisao-listas-futuro-{arq}.png'))
    # Cadernos
    await pg.evaluate("go('cadernos')"); await pg.wait_for_timeout(350)
    s = await pg.evaluate("document.querySelector('.page .sub').textContent")
    ok(('pasta Agenda Inicial › cadernos' in s) == (not cel), f'{nome}: texto de Cadernos segue o aparelho ({s[:60]}…)')
    if cel:
        n = await pg.evaluate(f"({R})('.nb-card.new')")
        ok(n['h'] == 48, f'{nome}: cartão Novo caderno com 48 px ({n["h"]})')
    await pg.screenshot(path=os.path.join(SAIDA, f'revisao-listas-cadernos-{arq}.png'))
    await pg.evaluate("nbOpen('nb1')"); await pg.wait_for_timeout(500)
    cam = await pg.evaluate("document.querySelector('#nb-path').textContent")
    ok(cam.startswith('Neste aparelho') if cel else cam.startswith('Documentos › Agenda Inicial'), f'{nome}: onde fica o caderno ({cam})')
    bts = await pg.evaluate("[...document.querySelectorAll('.topbar [data-act=\"o-open\"], .topbar [data-act=\"f-folder\"], .topbar [data-act=\"f-share\"]')].length")
    ok(bts == (0 if cel else 3), f'{nome}: botões de Bloco de Notas, pasta e compartilhar só com a pasta ({bts})')
    await pg.screenshot(path=os.path.join(SAIDA, f'revisao-listas-caderno-{arq}.png'))
    for v in ('tags', 'equipe'):
        await pg.evaluate(f"go('{v}')"); await pg.wait_for_timeout(250)
        await pg.screenshot(path=os.path.join(SAIDA, f'revisao-listas-{v}-{arq}.png'))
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
