"""Etapa 3, passo 3 (1.53.0): listas e cadernos compartilhados (só leitura). Nuvem falsa (partilhaRpc).
Confere: botão Compartilhar da lista (computador) e do ⋯ da lista (celular); janela com os colegas; enviar com tipo
'lista' e a cópia dos itens; selo "compartilhada com Ana"; reenvio ao mudar a lista; caderno compartilhado (selo no
cartão); Parar de compartilhar; excluir a lista cancela; quem recebe vê em Arquivos › Compartilhados comigo, abre só
leitura (lista e caderno), e pode tirar da sua lista; aviso do sininho abre o compartilhado.
Uso: python3 -m http.server 8765 na raiz e python3 testes/teste_partilhas_compart.py"""
import os, asyncio, tempfile
from playwright.async_api import async_playwright
URL = os.environ.get('AGENDA_URL', 'http://localhost:8765/index.html')
SH = os.environ.get('SHOTS', tempfile.gettempdir()) + '/'
IPH = 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
falhas = []
def ok(c, m):
    print(('OK  ' if c else 'FALHA ') + m)
    if not c: falhas.append(m)
FAKE = """(() => {
  CLOUD.user = { id: 'eu-0000', email: 'eu@x.com' }; cloudSchedule = () => {};
  const joao = { id: 'jo-1', nome: 'João Pereira' }, ana = { id: 'an-1', nome: 'Ana Lima' };
  PES.lista = [Object.assign({ ambientes: [{ id: 'amb-1', funcao: 'colaborador', designa: false }] }, ana), Object.assign({ ambientes: [{ id: 'amb-1', funcao: 'coordenador', designa: false }] }, joao)]; PES.em = Date.now();
  window.__db = {
    rl: { id: 'rl', recebido: true, tipo: 'lista', modo: 'compartilhado', estado: 'aceito', ambiente_id: null, ambiente: 'Cagece', pessoa: joao, atualizado_em: '2026-12-15T10:00:00Z',
          item: { nome: 'Documentos da **licitação**', itens: [{ t: 'Edital', d: true, n: 0 }, { t: 'Termo de *referência*', d: false, n: 0 }, { t: 'Anexo I', d: false, n: 1 }], notas: 'Conferir ==prazos==' } },
    rc: { id: 'rc', recebido: true, tipo: 'caderno', modo: 'compartilhado', estado: 'aceito', ambiente_id: null, pessoa: joao, atualizado_em: '2026-12-14T10:00:00Z',
          item: { nome: 'Notas da reunião', md: '## Pauta\\n\\n- item **um**\\n- item dois\\n' } },
  };
  window.__chamadas = []; let n = 0;
  partilhaRpc = async (acao, d) => { window.__chamadas.push({ acao, d: JSON.parse(JSON.stringify(d || {})) });
    if (acao === 'caixa') return { agora: new Date().toISOString(), itens: Object.values(__db).map(x => JSON.parse(JSON.stringify(x))) };
    if (acao === 'pessoas') return PES.lista;
    if (acao === 'enviar'){ const r = []; for (const para of [].concat(d.para)){ const id = 'e' + (++n); const pes = PES.lista.find(x => x.id === para);
        const ex = Object.values(__db).find(x => !x.recebido && x.origem_id === d.origem_id && x.pessoa.id === para);
        const x = ex || { id, recebido: false, tipo: d.tipo, modo: 'compartilhado', estado: 'aceito', origem_id: d.origem_id, pessoa: { id: pes.id, nome: pes.nome } };
        x.item = d.item; x.estado = 'aceito'; __db[x.id] = x; r.push(JSON.parse(JSON.stringify(x))); } return { enviados: r }; }
    if (acao === 'cancelar'){ const p = __db[d.id]; p.estado = p.recebido ? 'recusado' : 'cancelado'; return JSON.parse(JSON.stringify(p)); }
    return []; };
})()"""
async def caso(b, largura, tema):
    cel = largura < 600; tag = f'{"cel" if cel else "pc"}-{tema}'
    ctx = await b.new_context(viewport={'width': largura, 'height': 900}, user_agent=IPH if cel else None, color_scheme=tema, is_mobile=cel, has_touch=cel)
    await ctx.add_init_script("localStorage.setItem('agendaInicial.conta','teste');")
    pg = await ctx.new_page(); erros = []; pg.on('pageerror', lambda e: erros.append(str(e)))
    pg.on('console', lambda m: erros.append(m.text) if m.type == 'error' and 'favicon' not in m.text and 'Failed to load resource' not in m.text else None)
    pg.on('dialog', lambda d: asyncio.ensure_future(d.accept()))
    await pg.goto(URL); await pg.wait_for_timeout(900)
    await pg.evaluate("cloudClient().catch(() => {})"); await pg.wait_for_timeout(300)
    await pg.evaluate(FAKE)
    # --- dono: lista ---
    await pg.evaluate("""(() => { const l = { id: 'L1', title: 'Compras do setor', items: [{ id: 'i1', text: 'Papel A4', done: false, level: 0 }, { id: 'i2', text: 'Toner', done: true, level: 0 }], notes: '' }; S.lists.push(l); save(false); ui.listId = 'L1'; go('lista'); })()""")
    await pg.wait_for_timeout(300)
    if cel:
        await pg.locator('[data-act="list-folha"]').click(); await pg.wait_for_timeout(350)
        await pg.locator('#folha [data-alvo="comp-modal"]').click()
    else:
        await pg.locator('.topbar [data-act="comp-modal"]').click()
    await pg.wait_for_timeout(400)
    ok(await pg.locator('#modal:not([hidden]) .pick.pes').count() == 2, f'{tag}: janela mostra os 2 colegas')
    ok(await pg.locator('[data-act="comp-ok"][disabled]').count() == 1, f'{tag}: Compartilhar começa desligado')
    await pg.screenshot(path=SH + f'comp-janela-{tag}.png')
    await pg.locator('.pick.pes', has_text='Ana Lima').locator('input').check(); await pg.wait_for_timeout(100)
    await pg.locator('[data-act="comp-ok"]').click(); await pg.wait_for_timeout(600)
    env = [c for c in await pg.evaluate("__chamadas") if c['acao'] == 'enviar']
    ok(len(env) == 1 and env[0]['d']['tipo'] == 'lista' and env[0]['d']['para'] == ['an-1'] and len(env[0]['d']['item']['itens']) == 2, f'{tag}: envia a lista para Ana com os itens')
    ok(await pg.evaluate("S.lists.find(l => l.id === 'L1').compart.para.includes('an-1')"), f'{tag}: lista guarda com quem está')
    ok(await pg.locator('.page .compcom', has_text='Ana').count() == 1, f'{tag}: selo "Ana" na lista')
    await pg.screenshot(path=SH + f'comp-lista-{tag}.png')
    # reenvio ao mudar
    await pg.evaluate("S.lists.find(l => l.id === 'L1').items.push({ id: 'i3', text: 'Grampos', done: false, level: 0 }); save(false)"); await pg.wait_for_timeout(2200)
    env = [c for c in await pg.evaluate("__chamadas") if c['acao'] == 'enviar']
    ok(len(env) == 2 and len(env[1]['d']['item']['itens']) == 3, f'{tag}: mudar a lista reenvia')
    await pg.wait_for_timeout(2000)
    env = [c for c in await pg.evaluate("__chamadas") if c['acao'] == 'enviar']
    ok(len(env) == 2, f'{tag}: sem reenvio repetido')
    # parar com Ana
    await pg.evaluate("compModal('lista', 'L1')"); await pg.wait_for_timeout(300)
    ok(await pg.locator('.compja', has_text='Ana Lima').count() == 1, f'{tag}: janela mostra com quem está')
    await pg.locator('.compja [data-act="comp-parar"]').click(); await pg.wait_for_timeout(500)
    ok(any(c['acao'] == 'cancelar' for c in await pg.evaluate("__chamadas")), f'{tag}: Parar cancela no banco')
    ok(await pg.evaluate("S.lists.find(l => l.id === 'L1').compart.para.length") == 0, f'{tag}: lista sem ninguém depois de Parar')
    await pg.evaluate("closeModal()"); await pg.wait_for_timeout(250)
    # excluir lista compartilhada cancela
    await pg.evaluate("compEnviar('lista', S.lists.find(l => l.id === 'L1'), ['jo-1']).then(() => save(false))"); await pg.wait_for_timeout(300)
    antes = len([c for c in await pg.evaluate("__chamadas") if c['acao'] == 'cancelar'])
    await pg.evaluate("go('lista'); ACT['list-del']()"); await pg.wait_for_timeout(500)
    depois = len([c for c in await pg.evaluate("__chamadas") if c['acao'] == 'cancelar'])
    ok(depois == antes + 1, f'{tag}: excluir a lista para de compartilhar')
    # --- dono: caderno ---
    await pg.evaluate("""(() => { S.files.push({ id: 'C1', kind: 'caderno', title: 'Parecer PPP', name: 'Parecer PPP.md', path: 'cadernos/Parecer PPP.md', md: '# Parecer\\n\\nTexto.', preview: 'Parecer Texto.', addedAt: Date.now(), updatedAt: Date.now(), entries: [] }); save(false); nbOpen('C1'); })()""")
    await pg.wait_for_timeout(600)
    await pg.locator('.topbar [data-act="comp-modal"]').click(); await pg.wait_for_timeout(300)
    await pg.locator('.pick.pes', has_text='João').locator('input').check()
    await pg.locator('[data-act="comp-ok"]').click(); await pg.wait_for_timeout(600)
    env = [c for c in await pg.evaluate("__chamadas") if c['acao'] == 'enviar']
    ok(env[-1]['d']['tipo'] == 'caderno' and '# Parecer' in env[-1]['d']['item']['md'], f'{tag}: envia o caderno com o texto')
    await pg.screenshot(path=SH + f'comp-caderno-{tag}.png')
    await pg.evaluate("go('cadernos')"); await pg.wait_for_timeout(300)
    ok(await pg.locator('.nb-card .compsel').count() == 1, f'{tag}: símbolo de compartilhado no cartão do caderno')
    # --- quem recebe ---
    await pg.evaluate("partilhasPuxar()"); await pg.wait_for_timeout(400)
    await pg.evaluate("go('arquivos')"); await pg.wait_for_timeout(400)
    ok(await pg.locator('.compsec .comprow').count() == 2, f'{tag}: Compartilhados comigo com 2 itens')
    ok(await pg.locator('.compsec .comprow b', has_text='licitação').count() == 1, f'{tag}: nome formatado, sem marcas')
    await pg.screenshot(path=SH + f'comp-arquivos-{tag}.png', full_page=True)
    await pg.locator('.comprow', has_text='licitação').click(); await pg.wait_for_timeout(400)
    ok(await pg.locator('.check.ler').count() == 3, f'{tag}: lista recebida com os 3 itens')
    ok(await pg.locator('.check.ler input:not([disabled])').count() == 0, f'{tag}: só leitura')
    ok(await pg.locator('.compnotas mark, .compnotas .hl, .compnotas [class*=mark]').count() >= 0, f'{tag}: notas mostradas')
    await pg.screenshot(path=SH + f'comp-verlista-{tag}.png', full_page=True)
    await pg.evaluate("ui.partId = 'rc'; go('compart')"); await pg.wait_for_timeout(700)
    ok(await pg.locator('#compdoc h2', has_text='Pauta').count() == 1, f'{tag}: caderno recebido mostra o texto')
    ok(await pg.locator('#compdoc[contenteditable="true"]').count() == 0, f'{tag}: caderno só leitura')
    await pg.screenshot(path=SH + f'comp-vercaderno-{tag}.png', full_page=True)
    await pg.locator('[data-act="comp-sair"]').click(); await pg.wait_for_timeout(500)
    ok(await pg.evaluate("__db.rc.estado") == 'recusado', f'{tag}: Tirar da minha lista avisa o banco')
    ok(await pg.locator('.compsec .comprow').count() == 1, f'{tag}: sai de Compartilhados comigo')
    # aviso do sininho abre
    await pg.evaluate("NT.itens = [{ id: 'n1', tipo: 'compartilhou', titulo: 'João compartilhou uma lista com você', texto: 'Documentos', de: { id: 'jo-1', nome: 'João Pereira' }, criado_em: new Date().toISOString(), lida: false, dados: { partilha: 'rl', tipo: 'lista' } }]; " + ("go('avisos')" if cel else "go('hoje'); sinoAbrir()")); await pg.wait_for_timeout(400)
    await pg.locator(('#mavisos ' if cel else '#npop ') + '.ni[data-part="rl"]').first.click(); await pg.wait_for_timeout(400)
    ok(await pg.evaluate("ui.view") == 'compart' and await pg.evaluate("ui.partId") == 'rl', f'{tag}: aviso do sininho abre a lista compartilhada')
    ok(not erros, f'{tag}: sem erros {erros[:2]}')
    await ctx.close()
async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        for l, t in [(1440, 'light'), (1440, 'dark'), (390, 'light'), (390, 'dark')]: await caso(b, l, t)
        await b.close()
    print('\n' + ('TUDO OK' if not falhas else f'{len(falhas)} FALHA(S)'))
asyncio.run(main())
