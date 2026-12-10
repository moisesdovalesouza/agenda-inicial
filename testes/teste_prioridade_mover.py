"""1.46.2: prioridade no topo (também passos de projeto e o próprio projeto), mover registros sem bugs (passo de projeto
continua no seu dia; os blocos de prioridade são respeitados), @ nos campos de texto simples e vínculos do projeto
em linhas alinhadas. Uso: python3 -m http.server 8765 na raiz e python3 testes/teste_prioridade_mover.py"""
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
    pg = await ctx.new_page(); erros = []; pg.on('pageerror', lambda e: erros.append(str(e)))
    await pg.goto(URL); await pg.wait_for_timeout(1000)
    await pg.evaluate("""(() => {
      window.A = addEntry({ text: 'Comum A', type: 'task', date: today() });
      window.B = addEntry({ text: 'Comum B', type: 'task', date: today() });
      window.U = addEntry({ text: 'Urgente do dia', type: 'task', date: today(), prio: true });
      window.P = addEntry({ type: 'projeto', text: 'Projeto X', date: addDays(today(), 10), inicio: today(), vinculos: [] });
      window.Q = addEntry({ type: 'projeto', text: 'Projeto Y', date: addDays(today(), 12), inicio: today(), vinculos: [] });
      window.S1 = addEntry({ text: 'Passo prioritário', type: 'task', parent: P.id, date: today(), prio: true }); S1.dataPropria = true;
      window.S2 = addEntry({ text: 'Passo comum', type: 'task', parent: Q.id, date: today() }); S2.dataPropria = true;
      save(false); go('hoje'); })()""")
    await pg.wait_for_timeout(400)
    ordem = await pg.evaluate("[...document.querySelectorAll('#main .entries > li.entry')].map(li => (li.querySelector('.t') || li).textContent.trim().slice(0, 22))")
    ii = lambda t: next((i for i, x in enumerate(ordem) if t in x), 99)
    ok(ii('Urgente do dia') < ii('Projeto X') < ii('Passo prioritário') < ii('Comum A') < ii('Projeto Y'), f'{tag}: prioritários no topo, com o passo prioritário do projeto logo abaixo ({ordem})')
    # mover para cima um comum acima do prioritário: não cruza o bloco
    r = await pg.evaluate("moverVertical(A, -1)")
    ok(r is False and await pg.evaluate("entriesOn(today())[0].id === U.id"), f'{tag}: comum não passa acima do prioritário')
    ok(await pg.evaluate("moverVertical(B, -1)") is not False and await pg.evaluate("(l => l.indexOf(B) < l.indexOf(A))(entriesOn(today()))"), f'{tag}: comum troca de lugar com comum')
    # arrastar um registro do dia para dentro de um passo/projeto de outro dia: fica no dia (data própria)
    await pg.evaluate("moverEntrada(B, P.id, 0)")
    ok(await pg.evaluate("B.parent === P.id && B.date === today() && B.dataPropria === true"), f'{tag}: registro movido para dentro do projeto continua no dia dele')
    ok(await pg.evaluate("S2.date === today()"), f'{tag}: passo continua no seu dia')
    # projeto prioritário pela janela
    await pg.evaluate("projModal(Q)"); await pg.wait_for_timeout(200)
    await pg.check('#pj-prio'); await pg.locator('[data-act="pj-ok"]').click(); await pg.wait_for_timeout(300)
    ok(await pg.evaluate("byId(Q.id).prio === true"), f'{tag}: projeto marcado como prioridade')
    await pg.evaluate("go('projetos')"); await pg.wait_for_timeout(300)
    cards = await pg.evaluate("[...document.querySelectorAll('.pjcard .pjt > b')].map(b => b.textContent)")
    ok(cards and 'Projeto Y' in cards[0], f'{tag}: projeto prioritário primeiro na lista ({cards})')
    # @ no registro rápido
    await pg.evaluate("addEntry({ text: 'Audiência Silva', type: 'event', date: today(), time: '09:00' }); save(false); go('hoje')"); await pg.wait_for_timeout(300)
    if not cel:  # no celular o registro rápido fica na folha do +; o @ é conferido no passo do projeto
        await pg.click('#qtext'); await pg.keyboard.type('Ligar para @audi'); await pg.wait_for_timeout(300)
        ok(await pg.locator('#menc .it').count() >= 1, f'{tag}: @ abre o menu no registro rápido')
        await pg.keyboard.press('Enter'); await pg.wait_for_timeout(150)
        ok(await pg.input_value('#qtext') == 'Ligar para @Audiência Silva ', f'{tag}: campo mostra @Nome')
        await pg.keyboard.press('Enter'); await pg.wait_for_timeout(400)
        ok(await pg.evaluate("S.entries.some(e => /^Ligar para @\\[Audiência Silva\\]\\(ev:/.test(e.text))"), f'{tag}: registro gravado com a citação')
        ok(await pg.locator('.entry .ref-ev', has_text='Audiência Silva').count() >= 1, f'{tag}: citação aparece como peça')
    # @ no passo do projeto
    await pg.evaluate("abrirProjeto(P.id)"); await pg.wait_for_timeout(300)
    await pg.click('#pj-passo'); await pg.keyboard.type('Levar @audi'); await pg.wait_for_timeout(300)
    await pg.keyboard.press('Enter'); await pg.wait_for_timeout(100); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(400)
    ok(await pg.evaluate("kids(P.id).some(e => /@\\[Audiência Silva\\]\\(ev:/.test(e.text))"), f'{tag}: @ no passo do projeto')
    ok(await pg.locator('.pjsec, .page').locator('text=Prioridades').count() >= 1, f'{tag}: seção Prioridades no projeto')
    # vínculos alinhados
    await pg.evaluate("S.lists.push({ id: 'lv', title: 'Lista com um nome bem comprido para testar o corte do rótulo no vínculo', items: [] }); byId(P.id).vinculos = [{ t: 'lista', id: 'lv' }]; save(false); render(false)"); await pg.wait_for_timeout(300)
    h = await pg.evaluate("document.querySelector('.pjvi').getBoundingClientRect().height")
    ok(h == 32, f'{tag}: vínculo numa linha de 32 px ({h})')
    await pg.screenshot(path=SH + f'prio-proj-{tag}.png', full_page=True)
    ok(not erros, f'{tag}: sem erros {erros[:2]}')
    await ctx.close()
async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        for l, t in [(1280, 'light'), (1280, 'dark'), (390, 'light'), (390, 'dark')]: await caso(b, l, t)
        await b.close()
    print('\n' + ('TUDO OK' if not falhas else f'{len(falhas)} FALHA(S)'))
asyncio.run(main())
