"""Revisão de qualidade (02/01/2027): itens do Termo Inicial na agenda do escritório (Hoje, Projetos, projeto do
Termo, janelas de editar, de detalhes e de cumprir o prazo).
- processo e cliente (linha discreta do item): a quebra de linha cai entre as partes, nunca no meio do nome do
  cliente (antes, "Maria / Silva" no celular);
- celular: o ⋯ do item do Termo abre uma folha com as mesmas ações do computador (concluir/cumprir, adicionar
  subregistro, editar no Termo, detalhes e abrir no Termo), linhas de 48 px; antes, abria direto a janela de
  editar e não havia como pôr um subregistro seu nem ver os detalhes de um item editável;
- janela Editar no Termo: o título longo aparece inteiro (o campo cresce com o texto) e Enter não quebra a linha;
  título curto fica na altura normal dos campos (28 px no computador, 36 px no celular);
- 1440 px e 390 px (iPhone), claro e escuro, sem erros no console.
O Termo é simulado (rota /api/agenda-inicial/escritorio).
Uso: python3 -m http.server 8765 na raiz do repositório e python3 testes/teste_revisao_termo.py
Capturas em testes/saida/."""
import asyncio, json, os, datetime
from playwright.async_api import async_playwright
URL = os.environ.get('AGENDA_URL', 'http://localhost:8765/index.html')
SAIDA = os.environ.get('SAIDA', os.path.join(os.path.dirname(__file__), 'saida'))
IPH = 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
E1 = '11111111-1111-1111-1111-111111111111'; T1 = '33333333-3333-3333-3333-333333333333'; P1 = '44444444-4444-4444-4444-444444444444'; PR = '55555555-5555-5555-5555-555555555555'
D = '0001234-56.2026.8.06.0001 · Ação de indenização por danos morais e materiais'
TIT = 'Minutar réplica à contestação com os documentos novos juntados pela parte ré'
falhas = []
def ok(c, m):
    print(('OK  ' if c else 'FALHA ') + m)
    if not c: falhas.append(m)
def dia(n): return (datetime.date.today() + datetime.timedelta(days=n)).isoformat()
def itens():
    return [
      {'chave': 'pf' + PR, 'data': dia(0), 'hora': None, 'tipo': 'Prazo', 'texto': 'Contestação', 'detalhe': None, 'processo': P1, 'demanda': D, 'quem': 'Moisés', 'alerta': True, 'href': 'https://termoinicial.vercel.app/x', 'info': [['Prazo fatal', 'hoje']], 'clientes': 'Maria Silva', 'acao': {'tipo': 'prazo', 'id': PR}},
      {'chave': 'a1', 'data': dia(0), 'hora': '09:30', 'tipo': 'Audiência', 'rotulo': 'Audiência de conciliação', 'texto': 'Audiência de conciliação', 'detalhe': 'Virtual', 'processo': P1, 'demanda': D, 'quem': 'Ana', 'alerta': True, 'href': 'https://termoinicial.vercel.app/a', 'link': 'https://meet.google.com/x', 'info': [['Modalidade', 'Virtual']], 'clientes': 'Maria Silva'},
      {'chave': 'tprep', 'data': dia(-1), 'hora': None, 'tipo': 'Tarefa', 'texto': 'Preparar a audiência', 'detalhe': None, 'processo': P1, 'demanda': D, 'quem': 'Moisés', 'alerta': False, 'href': 'https://termoinicial.vercel.app/t', 'info': [], 'clientes': 'Maria Silva', 'acao': {'tipo': 'tarefa', 'id': 'prep'}, 'pai': 'a1'},
      {'chave': 't' + T1, 'data': dia(0), 'hora': None, 'tipo': 'Tarefa', 'texto': TIT, 'detalhe': None, 'processo': P1, 'demanda': D, 'quem': 'Moisés', 'alerta': False, 'href': 'https://termoinicial.vercel.app/t', 'info': [], 'clientes': 'Maria Silva e João Pereira', 'acao': {'tipo': 'tarefa', 'id': T1}},
      {'chave': 'tc', 'data': dia(0), 'hora': None, 'tipo': 'Tarefa', 'texto': 'Ligar', 'detalhe': None, 'processo': P1, 'demanda': D, 'quem': 'Moisés', 'alerta': False, 'href': 'https://termoinicial.vercel.app/t', 'info': [], 'clientes': 'Maria Silva', 'acao': {'tipo': 'tarefa', 'id': 'tc'}},
    ]
async def caso(b, cel, tema):
    tag = f'{"cel" if cel else "pc"}-{tema}'
    kw = dict(viewport={'width': 390, 'height': 844}, user_agent=IPH, is_mobile=True, has_touch=True) if cel else dict(viewport={'width': 1440, 'height': 900})
    ctx = await b.new_context(color_scheme=tema, **kw)
    await ctx.add_init_script("localStorage.setItem('agendaInicial.conta','teste');")
    pedidos = []
    async def rota(route):
        c = json.loads(route.request.post_data or '{}'); pedidos.append(c)
        e = {'id': E1, 'nome': 'Vale Souza Advocacia', 'cor': None, 'funcao': 'dono', 'gestor': True}
        if 'escritorio' not in c: r = {'ok': True, 'escritorios': [e]}
        elif c.get('acao'): r = {'ok': True}
        else: r = {'ok': True, 'escritorio': e, 'itens': itens(), 'membros': [{'id': 'u1', 'nome': 'Moisés'}, {'id': 'u2', 'nome': 'Ana'}], 'calendario': [], 'hoje': dia(0), 'eu': 'u1'}
        await route.fulfill(status=200, content_type='application/json', body=json.dumps(r), headers={'access-control-allow-origin': '*'})
    await ctx.route('https://termoinicial.vercel.app/api/agenda-inicial/escritorio', rota)
    await ctx.route('https://termoinicial.vercel.app/api/agenda-inicial/nuvem', lambda r: r.fulfill(status=200, content_type='application/json', body='{"ok":false}', headers={'access-control-allow-origin': '*'}))
    pg = await ctx.new_page(); erros = []
    pg.on('pageerror', lambda e: erros.append(str(e)))
    # a conta de mentira não entra no chat (Convex): esse erro esperado fica de fora
    pg.on('console', lambda m: erros.append(m.text) if m.type == 'error' and 'CONVEX' not in m.text and '401' not in m.text else None)
    await pg.goto(URL); await pg.wait_for_timeout(900)
    await pg.evaluate("""(() => { const q = { select(){ return this; }, gt(){ return this; }, order(){ return this; }, limit(){ return this; }, in(){ return this; }, eq(){ return this; }, range(){ return this; }, like(){ return this; }, not(){ return this; },
        upsert(){ return Promise.resolve({ error: null }); }, then(res){ return Promise.resolve({ data: [], error: null }).then(res); } };
      CLOUD.sb = { from(){ return Object.create(q); }, rpc: async () => ({ data: null, error: null }), auth: { getSession: async () => ({ data: { session: { access_token: 'jwt' } } }) } };
      cloudClient = async () => CLOUD.sb; CLOUD.user = { id: 'u1', email: 't@x.com' }; CLOUD.via = 'direto'; })()""")
    await pg.evaluate("escPuxar()"); await pg.wait_for_timeout(500)
    await pg.evaluate(f"escAbrir('{E1}')")
    await pg.wait_for_function(f"document.querySelector('.entry.termo[data-id=\"tm_{E1}_t{T1}\"]')", timeout=15000); await pg.wait_for_timeout(300)
    # processo e cliente: quebra entre as partes
    ref = await pg.evaluate(f"""(() => {{ const r = document.querySelector('.entry[data-id="tm_{E1}_t{T1}"] .tmref');
      return {{ txt: r.textContent, partes: [...r.querySelectorAll('.tmp')].map(x => x.getClientRects().length) }}; }})()""")
    ok('0001234-56.2026.8.06.0001 · Maria Silva e João Pereira' in ref['txt'], f'{tag}: linha do processo e do cliente com o mesmo texto ({ref["txt"]})')
    ok(ref['partes'] == [1, 1], f'{tag}: processo e cliente não se partem no meio {ref["partes"]}')
    await pg.screenshot(path=os.path.join(SAIDA, f'revisao-termo-hoje-{tag}.png'), full_page=True)
    if cel:
        li = f'.entry[data-id="tm_{E1}_t{T1}"]'
        await pg.locator(li + ' .emob').click(); await pg.wait_for_timeout(400)
        fo = await pg.evaluate("""(() => { const f = document.querySelector('#folha'); if (!f) return null;
          return [...f.querySelectorAll('.flista .fi')].map(x => ({ n: x.textContent.trim(), h: Math.round(x.getBoundingClientRect().height), href: x.getAttribute('href') || '' })); })()""")
        ok(fo is not None and [x['n'] for x in fo] == ['Concluir no Termo', 'Adicionar subregistro', 'Editar no Termo', 'Detalhes', 'Abrir no Termo'], f'{tag}: ⋯ do item do Termo abre a folha com as ações {fo and [x["n"] for x in fo]}')
        ok(fo and all(x['h'] == 48 for x in fo), f'{tag}: linhas da folha com 48 px {fo and [x["h"] for x in fo]}')
        ok(fo and fo[-1]['href'] == 'https://termoinicial.vercel.app/t', f'{tag}: Abrir no Termo é um link direto (o iPhone não bloqueia)')
        ok(await pg.evaluate("!document.querySelector('.folha a.fi') || getComputedStyle(document.querySelector('.folha a.fi')).textDecorationLine === 'none'"), f'{tag}: link da folha sem sublinhado')
        await pg.screenshot(path=os.path.join(SAIDA, f'revisao-termo-folha-{tag}.png'))
        await pg.locator('#folha .fi', has_text='Adicionar subregistro').click(); await pg.wait_for_timeout(500)
        ok(await pg.locator('#subtext').count() == 1, f'{tag}: Adicionar subregistro abre o campo do subregistro')
        await pg.evaluate("ui.subFor = null; render(false)"); await pg.wait_for_timeout(200)
        await pg.locator(li + ' .emob').click(); await pg.wait_for_timeout(400)
        await pg.locator('#folha .fi', has_text='Detalhes').click(); await pg.wait_for_timeout(500)
        ok(await pg.locator('.esckv').count() == 1, f'{tag}: Detalhes abre a janela com os dados do Termo')
        await pg.evaluate('closeModal()'); await pg.wait_for_timeout(300)
        await pg.locator(f'.entry[data-id="tm_{E1}_pf{PR}"] .emob').click(); await pg.wait_for_timeout(400)
        n = await pg.evaluate("[...document.querySelectorAll('#folha .flista .fi')].map(x => x.textContent.trim())")
        ok(n[:1] == ['Cumprir o prazo'] and 'Editar no Termo' in n, f'{tag}: prazo: Cumprir o prazo primeiro {n}')
        await pg.locator('#folha .fi', has_text='Cumprir o prazo').click(); await pg.wait_for_timeout(500)
        ok(await pg.locator('#tm-nota').count() == 1, f'{tag}: Cumprir o prazo pede a anotação')
        await pg.evaluate('closeModal()'); await pg.wait_for_timeout(300)
    # janela Editar no Termo: título longo inteiro, Enter não quebra
    await pg.evaluate(f"escEditarModal(byId('tm_{E1}_t{T1}'))"); await pg.wait_for_timeout(400)
    ti = await pg.evaluate("(() => { const t = document.querySelector('#tme-titulo'); return { tag: t.tagName, sh: t.scrollHeight, ch: t.clientHeight, h: Math.round(t.getBoundingClientRect().height), v: t.value }; })()")
    ok(ti['tag'] == 'TEXTAREA' and ti['sh'] <= ti['ch'] + 1 and ti['h'] > (36 if cel else 28), f'{tag}: título longo inteiro na janela {ti}')
    await pg.screenshot(path=os.path.join(SAIDA, f'revisao-termo-editar-{tag}.png'))
    await pg.evaluate("(() => { const t = document.querySelector('#tme-titulo'); t.focus(); t.setSelectionRange(t.value.length, t.value.length); })()"); await pg.keyboard.press('Enter'); await pg.keyboard.type(' já')
    v = await pg.evaluate("document.querySelector('#tme-titulo').value")
    ok('\n' not in v and v.endswith('parte ré já'), f'{tag}: Enter não quebra a linha do título ({v[-20:]})')
    await pg.evaluate("document.querySelector('#tme-titulo').value = 'Ligar'; document.querySelector('#tme-titulo').dispatchEvent(new Event('input', { bubbles: true }))")
    hc = await pg.evaluate("(() => { const t = document.querySelector('#tme-titulo'), d = document.querySelector('#tme-data'); return [Math.round(t.getBoundingClientRect().height), Math.round(d.getBoundingClientRect().height)]; })()")
    ok(hc[0] == hc[1] == (36 if cel else 28), f'{tag}: título curto na altura dos outros campos {hc}')
    await pg.evaluate("document.querySelector('#tme-titulo').value = 'Minutar réplica (revisada)'")
    await pg.locator('[data-act="tme-ok"]').click(); await pg.wait_for_timeout(800)
    ed = [p['acao'] for p in pedidos if (p.get('acao') or {}).get('tipo') == 'editar']
    ok(ed and ed[-1]['campos'] == {'item': 'tarefa', 'titulo': 'Minutar réplica (revisada)'}, f'{tag}: o título vai ao Termo como antes ({ed[-1]["campos"] if ed else None})')
    ok(not erros, f'{tag}: sem erros no console {erros[:3]}')
    await ctx.close()
async def main():
    os.makedirs(SAIDA, exist_ok=True)
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for cel in (False, True):
            for tema in ('light', 'dark'): await caso(b, cel, tema)
        await b.close()
    print('\n' + ('TUDO CERTO' if not falhas else f'{len(falhas)} FALHA(S)'))
    raise SystemExit(1 if falhas else 0)
asyncio.run(main())
