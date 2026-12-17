"""Ações do registro no celular (1.62.2): nomes curtos na folha (todas as linhas com 48 px, sem quebrar)
e "Tipo, posição e nível" numa folha própria (Tipo; Subir/Descer e Voltar um nível/Virar subitem lado a lado;
Vincular a evento), em vez do menu do computador com atalhos de teclado. No computador, o ⋯ continua o menu.
Uso: python3 -m http.server 8765 na raiz do repositório e python3 testes/teste_acoes_celular.py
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
  const a = addEntry({ type: 'task', text: 'Revisar **contrato** do fornecedor', date: t, status: 'open' });
  addEntry({ type: 'event', text: 'Reunião com a equipe', date: t, time: '10:00', status: 'open' });
  addEntry({ type: 'note', text: 'Ligar depois do almoço', date: t, status: 'open' });
  addEntry({ type: 'task', text: 'Sub item', date: t, status: 'open', parent: a.id });
  window.__a = a.id; save(false); })()"""
IDS = "[...document.querySelectorAll('#main .entry[data-id]')].map(x => x.dataset.id)"
async def abrir_tipo(pg, n):
    await pg.locator('#main .entry[data-id]').nth(n).locator('.emob').click(); await pg.wait_for_timeout(400)
    await pg.locator('.folha .fi', has_text='Tipo, posição e nível').click(); await pg.wait_for_timeout(500)
async def roda(b, cel, esquema):
    nome = ('cel' if cel else 'pc') + ' ' + esquema
    kw = dict(viewport={'width': 390, 'height': 844}, user_agent=UA, is_mobile=True, has_touch=True) if cel else dict(viewport={'width': 1440, 'height': 900})
    c = await b.new_context(color_scheme=esquema, **kw); await c.add_init_script(INIT)
    pg = await c.new_page(); erros = []
    pg.on('pageerror', lambda e: erros.append(str(e))); pg.on('console', lambda m: erros.append(m.text) if m.type == 'error' else None)
    await pg.goto(URL); await pg.wait_for_timeout(900); await pg.evaluate(DADOS); await pg.evaluate("go('hoje')"); await pg.wait_for_timeout(400)
    arq = lambda s: os.path.join(SAIDA, f'acoes-{s}-{nome.replace(" ", "-")}.png')
    if not cel:
        li = pg.locator('#main .entry[data-id]').first
        await li.hover(); await li.locator('.acts [data-act=e-mais]').click(); await pg.wait_for_timeout(300)
        ok(await pg.locator('#fmenu.emenu').is_visible() and await pg.locator('#fmenu .it', has_text='Mover para baixo').count() == 1, f'{nome}: ⋯ do computador continua o menu')
        ok(await pg.locator('#fmenu .it', has_text='Cancelar (irrelevante)').count() == 1, f'{nome}: menu do computador com os nomes completos')
        await pg.screenshot(path=arq('menu'))
    else:
        await pg.locator('#main .entry[data-id]').first.locator('.emob').click(); await pg.wait_for_timeout(400)
        linhas = await pg.evaluate("[...document.querySelectorAll('.folha .fi')].map(b => [b.textContent.trim(), Math.round(b.getBoundingClientRect().height)])")
        ok(all(h == 48 for _, h in linhas), f'{nome}: todas as ações em linhas de 48 px {[l for l in linhas if l[1] != 48]}')
        txt = [t for t, _ in linhas]
        ok('Adicionar item dentro' in txt and 'Quando: data e horário' in txt and 'Marcar como prioridade' in txt and 'Cancelar' in txt and 'Anexar arquivo' in txt, f'{nome}: nomes curtos na folha {txt}')
        await pg.screenshot(path=arq('folha'))
        await pg.locator('.folha .fi', has_text='Tipo, posição e nível').click(); await pg.wait_for_timeout(500)
        ok(await pg.locator('#fmenu').count() == 0 and await pg.locator('.folha.on .fh', has_text='Posição e nível').count() == 1, f'{nome}: Tipo, posição e nível numa folha (sem o menu do computador)')
        r = await pg.evaluate("[...document.querySelectorAll('.folha .fi')].map(b => [b.textContent.trim(), b.disabled, b.classList.contains('on'), Math.round(b.getBoundingClientRect().height)])")
        ok([x[0] for x in r] == ['Tarefa', 'Evento', 'Nota', 'Subir', 'Descer', 'Voltar um nível', 'Virar subitem'], f'{nome}: itens da folha do evento {r}')
        ok([x[0] for x in r if x[1]] == ['Subir', 'Voltar um nível', 'Virar subitem'] and [x[0] for x in r if x[2]] == ['Evento'] and all(x[3] == 48 for x in r), f'{nome}: o que não vale fica apagado e o tipo atual marcado')
        ok(not await pg.evaluate("[...document.querySelectorAll('.folha')].some(f => /Alt|Tab/.test(f.textContent))"), f'{nome}: sem atalhos de teclado no celular')
        await pg.screenshot(path=arq('tipo'))
        antes = await pg.evaluate(IDS)
        await pg.locator('.folha .fi', has_text='Descer').click(); await pg.wait_for_timeout(600)
        depois = await pg.evaluate(IDS)
        ok(depois[0] != antes[0] and depois.index(antes[0]) > 0, f'{nome}: Descer move o registro')
        # a nota no fim vira subitem e depois tarefa
        nota = await pg.evaluate("S.entries.find(e => e.text === 'Ligar depois do almoço').id")
        idx = (await pg.evaluate(IDS)).index(nota)
        await abrir_tipo(pg, idx)
        ok(await pg.locator('.folha .fi', has_text='Vincular a evento').count() == 1, f'{nome}: nota tem Vincular a evento')
        await pg.locator('.folha .fi', has_text='Virar subitem').click(); await pg.wait_for_timeout(600)
        ok(await pg.evaluate(f"!!byId('{nota}').parent"), f'{nome}: Virar subitem põe dentro do registro de cima')
        idx = (await pg.evaluate(IDS)).index(nota)
        await abrir_tipo(pg, idx)
        ok(await pg.locator('.folha .fi', has_text='Caixa de seleção').count() == 1, f'{nome}: subitem oferece os tipos de lista')
        await pg.locator('.folha .fi', has_text='Tarefa').click(); await pg.wait_for_timeout(500)
        ok(await pg.evaluate(f"byId('{nota}').type") == 'task', f'{nome}: trocar o tipo pela folha')
    ok(not erros, f'{nome}: sem erros no console {erros[:3]}')
    await c.close()
async def main():
    os.makedirs(SAIDA, exist_ok=True)
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for cel in (False, True):
            for e in ('light', 'dark'): await roda(b, cel, e)
        await b.close()
    print('\n' + ('TUDO CERTO' if not falhas else f'{len(falhas)} FALHA(S)'))
asyncio.run(main())
