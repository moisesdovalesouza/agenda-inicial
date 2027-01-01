"""Revisão de qualidade (01/01/2027): Arquivos com arquivos, ficha do documento, páginas de outros dias e Avisos.
- Arquivos e Anexos do dia no celular: sem os botões do computador (abrir no programa, mostrar na pasta, compartilhar
  pelo Windows), que no celular não funcionam; os que ficam têm 32 px, bons para o dedo;
- Anexos do dia vazio no celular fala da nuvem, não da pasta "arquivos do sistema";
- ficha do documento: lápis sem aumentar a linha, botões Fechar/Abrir a 24 px do texto, título com linhas de 28 px;
  no celular, "Onde está" diz que o arquivo ainda não subiu para a nuvem (ou o nome da nuvem);
- Hoje em 01/01/2027: "2027 · Semana 53 de 2026" (a semana ISO é de 2026; antes, "2027 · Semana 53");
- página Avisos: "Marcar todas como lidas" à direita, na linha do primeiro grupo (antes, colado no título, como subtítulo)
  e a lista na margem da página no celular (antes, 8 px para dentro);
- 1440 px e 390 px (iPhone), claro e escuro, sem erros no console.
Uso: python3 -m http.server 8765 na raiz do repositório e python3 testes/teste_revisao_arquivos.py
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
MONTA = """(() => { const t = today();
  const e1 = addEntry({ type: 'task', text: 'Protocolar petição do **contrato de locação**', date: t });
  S.files.push({ id: 'f1', name: 'Contrato de locação comercial - versão final assinada pelas partes.pdf', path: 'arquivos/2026-12/Contrato de locação comercial - versão final assinada pelas partes.pdf', size: 845000, date: t, addedAt: Date.now(), link: t, entries: [e1.id], tags: ['contrato'] });
  S.files.push({ id: 'f2', name: 'planilha.xlsx', title: 'Planilha de honorários 2026', tituloFonte: 'aprendido', path: 'arquivos/2026-12/planilha.xlsx', size: 23000, date: t, addedAt: Date.now() - 1000, link: '', entries: [] });
  save(false); })()"""
async def roda(b, cel, esquema):
    nome = ('cel' if cel else 'pc') + ' ' + esquema; arq = nome.replace(' ', '-')
    kw = dict(viewport={'width': 390, 'height': 844}, user_agent=UA, is_mobile=True, has_touch=True) if cel else dict(viewport={'width': 1440, 'height': 900})
    c = await b.new_context(color_scheme=esquema, **kw); await c.add_init_script(INIT)
    pg = await c.new_page(); erros = []
    pg.on('pageerror', lambda e: erros.append(str(e))); pg.on('console', lambda m: erros.append(m.text) if m.type == 'error' else None)
    await pg.goto(URL); await pg.wait_for_timeout(900)
    # semana ISO com o ano dela
    sem = await pg.evaluate("[weekNo('2027-01-01'), weekAno('2027-01-01'), weekAno('2026-12-29'), weekAno('2027-01-04'), weekAno('2024-12-30')]")
    ok(sem == [53, 2026, 2026, 2027, 2025], f'{nome}: semana ISO e o ano dela {sem}')
    await pg.evaluate("go('hoje'); ui.date = '2027-01-01'; render()"); await pg.wait_for_timeout(200)
    s = await pg.evaluate("document.querySelector('.page .sub').textContent")
    ok('2027 · Semana 53 de 2026' in s, f'{nome}: subtítulo do dia 01/01/2027 ({s[:40]})')
    # Anexos do dia vazio
    await pg.evaluate("ui.date = addDays(today(), 9); render()"); await pg.wait_for_timeout(200)
    vz = await pg.evaluate("[...document.querySelectorAll('.page .empty')].map(x => x.textContent).find(x => x.includes('Nenhum arquivo vinculado')) || ''")
    ok(('nuvem' in vz and 'pasta' not in vz) if cel else ('pasta' in vz), f'{nome}: Anexos do dia vazio diz onde ficam os arquivos ({vz[-60:]})')
    await pg.evaluate(MONTA)
    # Arquivos: botões por aparelho
    await pg.evaluate("go('arquivos')"); await pg.wait_for_timeout(300)
    acts = await pg.evaluate("[...document.querySelectorAll('.ftable tr[data-fid=\"f1\"] td.acts [data-act]')].map(x => x.dataset.act)")
    comp = [a for a in acts if a in ('o-open', 'f-folder', 'f-share')]
    ok((not comp) if cel else len(comp) == 3, f'{nome}: botões do computador só no computador {acts}')
    if cel:
        tam = await pg.evaluate("[...document.querySelectorAll('.ftable td.acts .btn.icon')].map(x => Math.round(x.getBoundingClientRect().height))")
        ok(tam and all(t == 32 for t in tam), f'{nome}: botões da linha do arquivo com 32 px {set(tam)}')
        fora = await pg.evaluate("[...document.querySelectorAll('.ftable td.acts .btn')].some(x => x.getBoundingClientRect().right > innerWidth - 15)")
        ok(not fora, f'{nome}: botões dentro da margem de 16 px')
    await pg.screenshot(path=os.path.join(SAIDA, f'revisao-arquivos-{arq}.png'), full_page=True)
    # Ficha do documento
    await pg.evaluate("fichaDoc(S.files.find(f => f.id === 'f1'))"); await pg.wait_for_timeout(600)
    fi = await pg.evaluate("""(() => { const dd = [...document.querySelectorAll('.ficha dd')]; const d = dd[1], h = d.getBoundingClientRect().height;
      const ult = dd[dd.length - 1].getBoundingClientRect(), tl = document.querySelector('.ficha>.tools').getBoundingClientRect();
      const onde = [...document.querySelectorAll('.ficha dt')].find(x => x.textContent === 'Onde está').nextElementSibling.textContent;
      return { desc: Math.round(h), gap: Math.round(tl.top - ult.bottom), onde }; })()""")
    ok(fi['desc'] <= 20, f'{nome}: lápis da ficha não aumenta a linha ({fi["desc"]} px)')
    ok(fi['gap'] >= 24, f'{nome}: botões da ficha a 24 px do texto ({fi["gap"]} px)')
    ok(('ainda não subiu para a nuvem' in fi['onde']) if cel else ('ainda não subiu' not in fi['onde']), f'{nome}: "Onde está" segue o aparelho ({fi["onde"][-70:]})')
    await pg.screenshot(path=os.path.join(SAIDA, f'revisao-arquivos-ficha-{arq}.png'))
    await pg.evaluate("closeModal && closeModal()") if await pg.evaluate("typeof closeModal === 'function'") else None
    # Avisos
    await pg.evaluate("go('avisos')"); await pg.wait_for_timeout(300)
    av = await pg.evaluate("""(() => { const l = document.querySelector('.npop.pagina .lnk'), h = document.querySelector('.npop.pagina .nh'), t = document.querySelector('.page h1.title'), pgb = document.querySelector('.page').getBoundingClientRect();
      if (!l || !h) return null; const a = l.getBoundingClientRect(), b = h.getBoundingClientRect(), c = t.getBoundingClientRect();
      const st = getComputedStyle(document.querySelector('.page'));
      return { mesmaLinha: Math.abs((a.top + a.bottom) / 2 - (b.top + b.bottom) / 2) <= 2, direita: Math.round(pgb.right - parseFloat(st.paddingRight) - a.right), esq: Math.round(b.left - pgb.left - parseFloat(st.paddingLeft)), dist: Math.round(b.top - c.bottom) }; })()""")
    ok(av and av['mesmaLinha'] and abs(av['direita']) <= 1 and abs(av['esq']) <= 1, f'{nome}: "Marcar todas como lidas" à direita, na linha do primeiro grupo {av}')
    ok(av and av['dist'] >= 24, f'{nome}: lista de Avisos separada do título {av}')
    await pg.screenshot(path=os.path.join(SAIDA, f'revisao-arquivos-avisos-{arq}.png'))
    ok(not erros, f'{nome}: sem erros no console {erros[:3]}')
    await c.close()
async def main():
    os.makedirs(SAIDA, exist_ok=True)
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for cel in (False, True):
            for esquema in ('light', 'dark'): await roda(b, cel, esquema)
        await b.close()
    print('\n' + ('TUDO CERTO' if not falhas else f'{len(falhas)} FALHA(S)'))
    raise SystemExit(1 if falhas else 0)
asyncio.run(main())
