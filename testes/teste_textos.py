"""Revisão de textos: nenhuma tela mostra as marcas de formatação cruas (**, ==, ~~) e o rodapé da barra lateral não quebra a situação.
Uso: python3 -m http.server 8765 na raiz do repositório e python3 testes/teste_textos.py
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
  addEntry({ type: 'task', text: 'Revisar **contrato** e ~~minuta~~ *hoje*', date: t, status: 'open', time: '23:50' });
  addEntry({ type: 'event', text: 'Reunião ==importante==', date: t, time: '23:55', status: 'open' });
  addEntry({ type: 'task', text: 'Antiga **negrito**', date: addDays(t, -2), status: 'open' });
  addEntry({ type: 'task', text: 'Futura **negrito**', date: addDays(t, 3), status: 'open' });
  const p = addEntry({ type: 'task', text: 'Planejada **x**', date: t, status: 'open' }); p.createdAt = Date.now() - 3 * 86400000;
  save(false); })()"""
cru = lambda t: [l for l in t.split('\n') if '**' in l or '==' in l or '~~' in l]
async def roda(b, cel, esquema):
    nome = ('cel' if cel else 'pc') + ' ' + esquema
    kw = dict(viewport={'width': 390, 'height': 844}, user_agent=UA, is_mobile=True, has_touch=True) if cel else dict(viewport={'width': 1440, 'height': 900})
    c = await b.new_context(color_scheme=esquema, **kw); await c.add_init_script(INIT)
    pg = await c.new_page(); erros = []
    pg.on('pageerror', lambda e: erros.append(str(e))); pg.on('console', lambda m: erros.append(m.text) if m.type == 'error' else None)
    await pg.goto(URL); await pg.wait_for_timeout(900); await pg.evaluate(DADOS)
    for v in ['hoje', 'cal', 'futuro', 'todas', 'pendencias', 'tags'] + (['avisos'] if cel else []):
        await pg.evaluate(f"go('{v}')"); await pg.wait_for_timeout(300)
        ok(not cru(await pg.inner_text('#main')), f'{nome}: {v} sem marcas cruas')
    if cel:
        tipos = await pg.evaluate("[...document.querySelectorAll('#mavisos .ni[data-nid^=\"evt:\"]')].map(n => [n.querySelector('.nc b').textContent, n.querySelector('.nic').innerHTML === Object.assign(document.createElement('span'), { innerHTML: bulletSvg({ type: byId(n.dataset.eid).type, status: 'open' }) }).innerHTML])")
        ok(len(tipos) == 2 and all(t[1] for t in tipos), f'{nome}: aviso com o símbolo do tipo (tarefa •, evento ○)')
        await pg.screenshot(path=os.path.join(SAIDA, f'textos-avisos-{esquema}.png'))
    else:
        await pg.evaluate("go('hoje')"); await pg.locator('.sino:visible').first.click(); await pg.wait_for_timeout(300)
        t = await pg.inner_text('#npop')
        ok('Revisar contrato e minuta hoje' in t and not cru(t), f'{nome}: sininho sem marcas cruas')
        await pg.keyboard.press('Escape')
        await pg.evaluate("S.profile.name='Maria Exemplo da Silva';CLOUD.user={id:'u',email:'maria@exemplo.com'};CLOUD.state='ok';CLOUD.last=Date.now();render()"); await pg.wait_for_timeout(300)
        linhas = await pg.evaluate("[...document.querySelectorAll('.side-foot .situ>*')].map(x=>x.getClientRects().length)")
        ok(linhas and all(n == 1 for n in linhas), f'{nome}: situação do rodapé sem quebrar ({linhas})')
        caixa = await pg.evaluate("(()=>{const f=document.querySelector('.side-foot .who .ini').getBoundingClientRect(), s=document.querySelector('.side-foot .situ').getBoundingClientRect(), t=document.querySelector('.side-foot .who [data-act=theme]').getBoundingClientRect(); return {foto:[f.width,f.height], situDireita:s.right, temaDireita:t.right, situEsq:s.left, fotoDir:f.right}})()")
        ok(caixa['foto'] == [48, 60], f'{nome}: quadro da foto 48×60 ({caixa["foto"]})')
        ok(caixa['situEsq'] > caixa['fotoDir'], f'{nome}: situação ao lado da foto')
        await pg.locator('.side-foot').screenshot(path=os.path.join(SAIDA, f'textos-rodape-{esquema}.png'))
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
