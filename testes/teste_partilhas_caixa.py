"""Etapa 3, passo 2 (1.52.0): caixa de entrada das menções. Nuvem falsa (partilhaRpc).
Confere: pedido no Hoje com Aceitar/Recusar; aceito vira registro com o selo "de Fulano"; designado entra direto;
designado para outra agenda espera ela abrir; reenvio atualiza o texto da cópia; concluir a cópia avisa o banco;
quem enviou concluiu → a cópia conclui; quem enviou vê as respostas no registro de origem.
Uso: python3 -m http.server 8765 na raiz e python3 testes/teste_partilhas_caixa.py"""
import os, asyncio, tempfile
from playwright.async_api import async_playwright
URL = os.environ.get('AGENDA_URL', 'http://localhost:8765/index.html')
SH = os.environ.get('SHOTS', tempfile.gettempdir()) + '/'
IPH = 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
AMB = 'aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee'
falhas = []
def ok(c, m):
    print(('OK  ' if c else 'FALHA ') + m)
    if not c: falhas.append(m)
FAKE = """(() => {
  CLOUD.user = { id: 'eu-0000', email: 'eu@x.com' }; cloudSchedule = () => {};
  const joao = { id: 'jo-1', nome: 'João Pereira' }, ana = { id: 'an-1', nome: 'Ana Lima' };
  window.__db = {
    p1: { id: 'p1', recebido: true, tipo: 'registro', modo: 'pedido', estado: 'pendente', ambiente_id: null, pessoa: joao, criado_em: '2026-12-14T10:00:00Z', item: { texto: 'Revisar a minuta do contrato', type: 'task', date: today(), time: '' } },
    p2: { id: 'p2', recebido: true, tipo: 'registro', modo: 'designado', estado: 'aceito', ambiente_id: null, pessoa: joao, criado_em: '2026-12-14T10:01:00Z', item: { texto: 'Protocolar a petição', type: 'task', date: today(), time: '14:00', subitens: [{ id: 's1', text: 'Juntar procuração', type: 'task' }] } },
    p3: { id: 'p3', recebido: true, tipo: 'registro', modo: 'designado', estado: 'aceito', ambiente_id: '__AMB__', ambiente: 'Cagece', pessoa: joao, criado_em: '2026-12-14T10:02:00Z', item: { texto: 'Parecer da PPP', type: 'task', date: today() } },
  };
  window.__chamadas = [];
  partilhaRpc = async (acao, d) => { window.__chamadas.push({ acao, d: JSON.parse(JSON.stringify(d || {})) });
    if (acao === 'caixa') return { agora: new Date().toISOString(), itens: Object.values(__db).map(x => JSON.parse(JSON.stringify(x))) };
    if (acao === 'responder'){ const p = __db[d.id]; p.estado = d.aceitar ? 'aceito' : 'recusado'; return JSON.parse(JSON.stringify(p)); }
    if (acao === 'concluir' || acao === 'reabrir'){ const p = __db[d.id]; p.estado = acao === 'concluir' ? 'concluido' : 'aceito'; return JSON.parse(JSON.stringify(p)); }
    if (acao === 'aplicado'){ __db[d.id].aplicado_id = d.item_id; return __db[d.id]; }
    if (acao === 'enviar') return { enviados: [] };
    return []; };
})()""".replace('__AMB__', AMB)
async def caso(b, largura, tema):
    cel = largura < 600; tag = f'{"cel" if cel else "pc"}-{tema}'
    ctx = await b.new_context(viewport={'width': largura, 'height': 900}, user_agent=IPH if cel else None, color_scheme=tema, is_mobile=cel, has_touch=cel)
    await ctx.add_init_script("localStorage.setItem('agendaInicial.conta','teste');")
    pg = await ctx.new_page(); erros = []; pg.on('pageerror', lambda e: erros.append(str(e)))
    await pg.goto(URL); await pg.wait_for_timeout(900)
    await pg.evaluate(FAKE)
    await pg.evaluate("partilhasPuxar()"); await pg.wait_for_timeout(500)
    await pg.evaluate("go('hoje')"); await pg.wait_for_timeout(300)
    ok(await pg.locator('.banner.pedidos li').count() == 1, f'{tag}: pedido aparece no Hoje')
    ok(await pg.evaluate("S.entries.some(e => e.text === 'Protocolar a petição' && e.partilha && e.partilha.modo === 'designado' && e.time === '14:00')"), f'{tag}: designado entra direto')
    ok(await pg.evaluate("kids(S.entries.find(e => e.text === 'Protocolar a petição').id).some(k => k.text === 'Juntar procuração')"), f'{tag}: subitem do designado')
    ok(not await pg.evaluate("S.entries.some(e => e.text === 'Parecer da PPP')"), f'{tag}: designado para outra agenda espera ela abrir')
    ok(await pg.locator('.entry .pdtag', has_text='de João').count() >= 1, f'{tag}: selo "de João"')
    await pg.screenshot(path=SH + f'caixa-hoje-{tag}.png', full_page=True)
    await pg.locator('[data-act="ped-sim"]').first.click(); await pg.wait_for_timeout(500)
    ok(await pg.evaluate("S.entries.some(e => e.text === 'Revisar a minuta do contrato' && e.partilha)"), f'{tag}: aceitar cria o registro')
    ok(await pg.locator('.banner.pedidos').count() == 0, f'{tag}: pedido sai do Hoje')
    ok(any(c['acao'] == 'aplicado' for c in await pg.evaluate("__chamadas")), f'{tag}: banco sabe da cópia criada')
    # outra agenda: ao abrir, entra
    await pg.evaluate(f"AMB_ATUAL = '{AMB}'; partAplicar() && save(false)")
    ok(await pg.evaluate("S.entries.some(e => e.text === 'Parecer da PPP')"), f'{tag}: ao abrir a agenda do ambiente, o designado entra')
    await pg.evaluate("AMB_ATUAL = ''")
    # reenvio muda o texto
    await pg.evaluate("__db.p2.item.texto = 'Protocolar a petição inicial'; partilhasPuxar()"); await pg.wait_for_timeout(500)
    ok(await pg.evaluate("S.entries.some(e => e.text === 'Protocolar a petição inicial')"), f'{tag}: reenvio atualiza a cópia')
    # concluir a cópia avisa o banco
    await pg.evaluate("const e = S.entries.find(e => e.text === 'Protocolar a petição inicial'); e.status = 'done'; save(false)"); await pg.wait_for_timeout(2200)
    ok(await pg.evaluate("__db.p2.estado") == 'concluido', f'{tag}: concluir a cópia vai ao banco')
    # quem enviou concluiu
    await pg.evaluate("__db.p1.estado = 'concluido'; partilhasPuxar()"); await pg.wait_for_timeout(500)
    ok(await pg.evaluate("S.entries.find(e => e.text === 'Revisar a minuta do contrato').status") == 'done', f'{tag}: quem enviou concluiu, a cópia conclui')
    # lado de quem enviou
    await pg.evaluate("""(() => { const o = addEntry({ text: 'Minuta para Ana', type: 'task', date: today() }); save(false);
      __db.p9 = { id: 'p9', recebido: false, tipo: 'registro', modo: 'pedido', estado: 'aceito', origem_id: o.id, pessoa: { id: 'an-1', nome: 'Ana Lima' }, item: {} }; partilhasPuxar(); })()"""); await pg.wait_for_timeout(500)
    await pg.evaluate("render(false)"); await pg.wait_for_timeout(200)
    ok(await pg.locator('.entry .pdresp', has_text='Ana: aceitou').count() == 1, f'{tag}: quem enviou vê a resposta')
    ok(not await pg.evaluate("S.entries.some(e => e.text === '' )"), f'{tag}: sem registro vazio')
    await pg.screenshot(path=SH + f'caixa-fim-{tag}.png', full_page=True)
    ok(not erros, f'{tag}: sem erros {erros[:2]}')
    await ctx.close()
async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        for l, t in [(1280, 'light'), (1280, 'dark'), (390, 'light'), (390, 'dark')]: await caso(b, l, t)
        await b.close()
    print('\n' + ('TUDO OK' if not falhas else f'{len(falhas)} FALHA(S)'))
asyncio.run(main())
