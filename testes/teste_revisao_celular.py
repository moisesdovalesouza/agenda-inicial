"""Revisão de qualidade (14/12): telas no celular.
- iPhone: tocar num campo não amplia mais a página (viewport com maximum-scale=1 só no iOS; Android e computador sem mudança);
- Projetos no celular: os selos (0/1, "faltam N dias") vão para a linha de baixo e o resumo quebra a linha, em vez de espremer o nome;
- itens do Termo no celular: o número do processo e o cliente ficam numa linha própria, sem o "·" solto no fim da linha.
Uso: python3 -m http.server 8765 na raiz do repositório e python3 testes/teste_revisao_celular.py
Capturas em testes/saida/."""
import os, asyncio
from playwright.async_api import async_playwright
URL = os.environ.get('AGENDA_URL', 'http://localhost:8765/index.html')
SAIDA = os.environ.get('SAIDA', os.path.join(os.path.dirname(__file__), 'saida'))
INIT = "localStorage.setItem('agendaInicial.conta','teste');"
UA = 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
UA_AND = 'Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Mobile Safari/537.36'
falhas = []
def ok(c, m):
    print(('OK  ' if c else 'FALHA ') + m)
    if not c: falhas.append(m)
DADOS = """(() => { const t = today();
  const p = addEntry({ type: 'projeto', text: 'Projeto com um nome **comprido** para ver a quebra de linha no celular', date: addDays(t, 5), inicio: t });
  addEntry({ type: 'task', text: 'Passo um com texto longo também', parent: p.id, date: t, dataPropria: true });
  save(false); render(); })()"""
TERMO = """(() => { go('hoje'); const e = { id: 'tm_x_1', termo: { ag: 'esc_x', item: { processo: '1', demanda: '0001234-56.2026.8.06.0001 · Cobrança', clientes: 'Maria Silva', tipo: 'Tarefa', texto: 'Preparar a audiência' } },
  type: 'task', text: 'Preparar a audiência', date: today(), status: 'open', parent: '', createdAt: 0 };
  const ul = document.createElement('ul'); ul.className = 'entries'; ul.id = 'tst'; ul.innerHTML = termoRow(e, {}, 'entry task', 1);
  document.querySelector('.page').prepend(ul);
  const r = document.querySelector('#tst .tmref'), t = document.querySelector('#tst .t'), sep = r.querySelector('.sep');
  return { bloco: getComputedStyle(r).display, sep: getComputedStyle(sep).display, abaixo: r.getBoundingClientRect().top >= t.getBoundingClientRect().bottom - 1, txt: r.innerText }; })()"""
async def meta(b, kw):
    c = await b.new_context(**kw); await c.add_init_script(INIT); pg = await c.new_page()
    await pg.goto(URL); v = await pg.get_attribute('meta[name="viewport"]', 'content'); await c.close(); return v
async def roda(b, cel, esquema):
    nome = ('cel' if cel else 'pc') + ' ' + esquema; arq = nome.replace(' ', '-')
    kw = dict(viewport={'width': 390, 'height': 844}, user_agent=UA, is_mobile=True, has_touch=True) if cel else dict(viewport={'width': 1440, 'height': 900})
    c = await b.new_context(color_scheme=esquema, **kw); await c.add_init_script(INIT)
    pg = await c.new_page(); erros = []
    pg.on('pageerror', lambda e: erros.append(str(e))); pg.on('console', lambda m: erros.append(m.text) if m.type == 'error' else None)
    await pg.goto(URL); await pg.wait_for_timeout(900); await pg.evaluate(DADOS)
    await pg.evaluate("go('projetos')"); await pg.wait_for_timeout(400)
    r = await pg.evaluate("""(() => { const c = document.querySelector('.pjcard'), t = c.querySelector('.pjt').getBoundingClientRect(), m = c.querySelector('.pjm').getBoundingClientRect(), b = c.querySelector('.pjt>b');
      return { abaixo: m.top >= t.bottom - 1, mesmaLinha: m.top < t.bottom && m.left >= t.right - 1, quebra: b.getBoundingClientRect().height > 30, cabe: c.getBoundingClientRect().right <= innerWidth, larg: document.documentElement.scrollWidth }; })()""")
    if cel: ok(r['abaixo'] and r['quebra'] and r['cabe'] and r['larg'] <= 390, f'{nome}: card do projeto com selos embaixo e nome inteiro ({r})')
    else: ok(r['mesmaLinha'] and not r['quebra'], f'{nome}: card do projeto numa linha só no computador ({r})')
    await pg.screenshot(path=os.path.join(SAIDA, f'revisao4-projetos-{arq}.png'))
    t = await pg.evaluate(TERMO); await pg.wait_for_timeout(200)
    if cel: ok(t['bloco'] == 'block' and t['sep'] == 'none' and t['abaixo'] and t['txt'].startswith('0001234'), f'{nome}: processo e cliente na linha de baixo, sem "·" ({t})')
    else: ok(t['bloco'] == 'inline' and t['sep'] != 'none' and t['txt'].startswith('·'), f'{nome}: processo e cliente na mesma linha, com "·" ({t})')
    await pg.screenshot(path=os.path.join(SAIDA, f'revisao4-termo-{arq}.png'))
    ok(not erros, f'{nome}: sem erros {erros}')
    await c.close()
async def main():
    os.makedirs(SAIDA, exist_ok=True)
    async with async_playwright() as p:
        b = await p.chromium.launch()
        v = await meta(b, dict(viewport={'width': 390, 'height': 844}, user_agent=UA, is_mobile=True, has_touch=True))
        ok('maximum-scale=1' in v, f'iPhone: campo não amplia a página ({v})')
        v = await meta(b, dict(viewport={'width': 412, 'height': 900}, user_agent=UA_AND, is_mobile=True, has_touch=True))
        ok('maximum-scale' not in v, f'Android: pinça livre ({v})')
        v = await meta(b, dict(viewport={'width': 1440, 'height': 900}))
        ok('maximum-scale' not in v, f'computador: sem mudança ({v})')
        for cel in (False, True):
            for e in ('light', 'dark'): await roda(b, cel, e)
        await b.close()
    print('\nFALHAS:', len(falhas)) if falhas else print('\nTUDO CERTO')
    if falhas: raise SystemExit(1)
asyncio.run(main())
