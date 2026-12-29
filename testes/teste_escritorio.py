"""Escritório como agenda própria (etapa 2 da integração com o Termo Inicial).
O Termo é simulado (rota /api/agenda-inicial/escritorio). Confere: o escritório é uma agenda do seletor; os itens do
Termo aparecem como registros (tipo à frente, processo e cliente discretos); o símbolo conclui a tarefa e cumpre o
prazo (com anotação) no Termo; conflito avisa; nota sua dentro do item fica só na agenda; nada do Termo é gravado
nem enviado à nuvem da Agenda; o modo Todas as agendas junta o escritório com selo.
Uso: python3 -m http.server 8765 na raiz e python3 testes/teste_escritorio.py"""
import asyncio, json, os, tempfile, datetime
from playwright.async_api import async_playwright
SH = os.environ.get('SHOTS', tempfile.gettempdir()) + '/'
URL = os.environ.get('AGENDA_URL', 'http://localhost:8765/index.html')
IPH = 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
E1 = '11111111-1111-1111-1111-111111111111'; T1 = '33333333-3333-3333-3333-333333333333'; P1 = '44444444-4444-4444-4444-444444444444'; PR = '55555555-5555-5555-5555-555555555555'
falhas = []
def ok(c, m):
    print(('OK  ' if c else 'FALHA ') + m)
    if not c: falhas.append(m)
def dia(n): return (datetime.date.today() + datetime.timedelta(days=n)).isoformat()
def itens(concluida=False, feitos=False):
    l = [
      {'chave': 'pf' + PR, 'data': dia(1), 'hora': None, 'tipo': 'Prazo', 'texto': 'Contestação', 'detalhe': None, 'processo': P1, 'demanda': '0001234-56.2026.8.06.0001 · Indenização', 'quem': 'Moisés', 'alerta': True, 'href': 'https://termoinicial.vercel.app/x', 'info': [['Prazo fatal', 'amanhã']], 'clientes': 'Maria Silva', 'acao': {'tipo': 'prazo', 'id': PR}},
      {'chave': 'a1', 'data': dia(0), 'hora': '09:30', 'tipo': 'Audiência', 'rotulo': 'Audiência de conciliação', 'texto': 'Audiência de conciliação', 'detalhe': 'Virtual', 'processo': P1, 'demanda': '0001234-56.2026.8.06.0001 · Indenização', 'quem': 'Ana', 'alerta': True, 'href': 'https://termoinicial.vercel.app/a', 'link': 'https://meet.google.com/x', 'info': [['Modalidade', 'Virtual']], 'clientes': 'Maria Silva'},
    ]
    l.append({'chave': 'tprep', 'data': dia(-1), 'hora': None, 'tipo': 'Tarefa', 'texto': 'Preparar a audiência', 'detalhe': None, 'processo': P1, 'demanda': '0001234-56.2026.8.06.0001 · Indenização', 'quem': 'Moisés', 'alerta': False, 'href': 'https://termoinicial.vercel.app/t', 'info': [], 'clientes': 'Maria Silva', 'acao': {'tipo': 'tarefa', 'id': 'prep'}, 'pai': 'a1'})
    if not concluida or feitos: l.append({**({'feito': True} if concluida else {}), 'chave': 't' + T1, 'data': dia(0), 'hora': None, 'tipo': 'Tarefa', 'texto': 'Minutar réplica', 'detalhe': None, 'processo': P1, 'demanda': '0001234-56.2026.8.06.0001 · Indenização', 'quem': 'Moisés', 'alerta': False, 'href': 'https://termoinicial.vercel.app/t', 'info': [], 'clientes': 'Maria Silva', 'acao': {'tipo': 'tarefa', 'id': T1}})
    return l
async def caso(b, largura, tema):
    cel = largura < 600; tag = f'{"cel" if cel else "pc"}-{tema}'
    ctx = await b.new_context(viewport={'width': largura, 'height': 844 if cel else 900}, user_agent=IPH if cel else None, color_scheme=tema, has_touch=cel, is_mobile=cel)
    await ctx.add_init_script("localStorage.setItem('agendaInicial.conta','teste');")
    est = {'concluida': False, 'conflito': False, 'titulo': None}; pedidos = []
    async def rota(route):
        c = json.loads(route.request.post_data or '{}'); pedidos.append(c)
        if 'escritorio' not in c: r = {'ok': True, 'escritorios': [{'id': E1, 'nome': 'Vale Souza Advocacia', 'cor': None, 'funcao': 'dono', 'gestor': True}]}
        elif c.get('acao'):
            a = c['acao']
            if est['conflito']: r = {'ok': False, 'conflito': True, 'erro': 'Este item mudou no Termo Inicial depois da última leitura.'}
            elif a['tipo'] == 'editar':
                c = a['campos']
                if c['item'] == 'tarefa' and 'titulo' in c: est['titulo'] = c['titulo']
                r = {'ok': True}
            else:
                if a['tipo'] == 'tarefa-concluir': est['concluida'] = True
                if a['tipo'] == 'tarefa-reabrir': est['concluida'] = False
                r = {'ok': True}
        else:
          its = itens(est['concluida'], c.get('feitos') is True)
          for x in its:
            if x['chave'] == 't' + T1 and est['titulo']: x['texto'] = est['titulo']
          r = {'ok': True, 'escritorio': {'id': E1, 'nome': 'Vale Souza Advocacia', 'cor': None, 'funcao': 'dono', 'gestor': True}, 'itens': its, 'membros': [{'id': 'u1', 'nome': 'Moisés'}, {'id': 'u2', 'nome': 'Ana'}], 'calendario': [], 'hoje': dia(0), 'eu': 'u1'}
        await route.fulfill(status=200, content_type='application/json', body=json.dumps(r), headers={'access-control-allow-origin': '*'})
    await ctx.route('https://termoinicial.vercel.app/api/agenda-inicial/escritorio', rota)
    pg = await ctx.new_page(); erros = []
    pg.on('pageerror', lambda e: erros.append(str(e)))
    await pg.goto(URL); await pg.wait_for_timeout(900)
    await pg.evaluate("""(() => { window.__up = [];
      const q = { select(){ return this; }, gt(){ return this; }, order(){ return this; }, limit(){ return this; }, in(){ return this; }, eq(){ return this; }, range(){ return this; }, like(){ return this; }, not(){ return this; },
        upsert(rows){ window.__up.push(...rows); return Promise.resolve({ error: null }); }, then(res){ return Promise.resolve({ data: [], error: null }).then(res); } };
      CLOUD.sb = { from(){ return Object.create(q); }, auth: { getSession: async () => ({ data: { session: { access_token: 'jwt' } } }) } };
      cloudClient = async () => CLOUD.sb; CLOUD.user = { id: 'u1', email: 't@x.com' }; CLOUD.via = 'direto'; })()""")
    await pg.evaluate("escPuxar()"); await pg.wait_for_timeout(500)
    await pg.evaluate(f"escAbrir('{E1}')")
    try: await pg.wait_for_function(f"AMB_ATUAL === 'esc_{E1}' && document.querySelector('.entry.termo')", timeout=15000)
    except Exception as ex: print('espera:', await pg.evaluate("JSON.stringify({a: AMB_ATUAL, b: CLOUD.busy, n: S.entries.length, k: Object.keys(ESC.dados), bus: ESC.busca})"))
    ok(await pg.evaluate(f"AMB_ATUAL === 'esc_{E1}'"), f'{tag}: o escritório é uma agenda (seletor)')
    txt = await pg.inner_text('#main')
    if 'Minutar' not in txt: print(txt[:600]); print(await pg.evaluate("JSON.stringify({a:AMB_ATUAL, k:Object.keys(ESC.dados), n:Object.values(ESC.dados).map(d=>d.itens.length), bus:ESC.busca, inj:ESC.inj.ags, ver:ESC.ver, iv:ESC.inj.ver, same: ESC.inj.arr===S.entries, todas: TODAS.on})"))
    ok('Minutar réplica' in txt and 'Audiência de conciliação' in txt, f'{tag}: itens do Termo no Hoje')
    ok(await pg.locator('.entry.termo .tmref', has_text='0001234-56.2026.8.06.0001 · Maria Silva').count() >= 1, f'{tag}: título com processo e cliente')
    await pg.screenshot(path=SH + f'esc-agenda-{tag}.png', full_page=True)
    st = await pg.locator(f'.entry[data-id="tm_{E1}_tprep"]').get_attribute('style') if await pg.locator(f'.entry[data-id="tm_{E1}_tprep"]').count() else ''
    ok('--d:1' in (st or ''), f'{tag}: tarefa ligada à audiência aparece dentro dela')
    ok(await pg.evaluate("!pendencias().some(e => e.text === 'Preparar a audiência')"), f'{tag}: e não vira pendência da agenda')
    # subregistro seu dentro de um item do Termo, pelo botão (fica só na agenda)
    await pg.evaluate(f"ACT['e-sub']($('.entry[data-id=\"tm_{E1}_a1\"] .bul'))"); await pg.wait_for_timeout(300)
    await pg.fill('#subtext', 'Separar documentos para a audiência'); await pg.press('#subtext', 'Enter'); await pg.wait_for_timeout(400)
    ok(await pg.evaluate(f"S.entries.some(e => e.text === 'Separar documentos para a audiência' && e.parent === 'tm_{E1}_a1' && !e.termo)"), f'{tag}: subregistro criado dentro da audiência')
    ok(not any((p.get('acao') or {}).get('tipo') for p in pedidos if 'Separar' in json.dumps(p)), f'{tag}: subregistro não vai ao Termo')
    await pg.evaluate("ui.subFor = null; render(false)")
    # Projetos do Termo (1.46.0): audiência com tarefa ligada vira projeto (início na tarefa, Dia D na audiência); demanda aberta, em curso
    tps = await pg.evaluate("termoProjetos().map(t => ({ id: t.id, tipo: t.tipo, inicio: t.inicio, date: t.date, n: tpPassos(t).length }))")
    comp = [t for t in tps if t['tipo'] == 'comp']; dem = [t for t in tps if t['tipo'] == 'dem']
    ok(len(comp) == 1 and comp[0]['inicio'] == dia(-1) and comp[0]['date'] == dia(0), f'{tag}: audiência com tarefa ligada vira projeto ({comp})')
    ok(len(dem) == 1 and dem[0]['date'] is None, f'{tag}: demanda aberta vira projeto em curso ({dem})')
    ok(await pg.locator('.pjfaixa [data-act="tproj-abrir"], .pjdias [data-act="tproj-abrir"]').count() == 1, f'{tag}: faixa de projetos no Hoje mostra a audiência')
    await pg.evaluate("go('projetos')"); await pg.wait_for_timeout(300)
    ok(await pg.locator('.pjcard[data-act="tproj-abrir"]').count() == 2, f'{tag}: seção Do Termo Inicial em Projetos')
    await pg.locator('.pjcard[data-act="tproj-abrir"]').first.click(); await pg.wait_for_timeout(300)
    t2 = await pg.inner_text('#main')
    ok('projeto do termo' in t2.lower() and 'Preparar a audiência' in t2 and 'Separar documentos para a audiência' in t2, f'{tag}: página do projeto com a tarefa ligada e o seu subregistro')
    await pg.screenshot(path=SH + f'esc-tproj-{tag}.png', full_page=True)
    bt = await pg.evaluate("(() => { const a = document.querySelector('.topbar a.btn[href]'), r = a.getBoundingClientRect(); return [getComputedStyle(a).textDecorationLine, r.height, a.textContent.trim()]; })()")
    ok(bt[0] == 'none' and bt[1] <= 40 and bt[2] == ('Termo' if cel else 'Abrir no Termo'), f'{tag}: botão Abrir no Termo discreto, sem sublinhado ({bt})')
    ok(await pg.evaluate("!jsonAgenda(S).includes('tproj')"), f'{tag}: projeto do Termo não é gravado')
    await pg.evaluate("go('hoje')"); await pg.wait_for_timeout(300)
    # editar no Termo pela janela: título e data da tarefa
    await pg.evaluate(f"escEditarModal(byId('tm_{E1}_t{T1}'))"); await pg.wait_for_timeout(300)
    await pg.fill('#tme-titulo', 'Minutar a réplica completa'); await pg.fill('#tme-data', dia(2))
    await pg.screenshot(path=SH + f'esc-editar-{tag}.png')
    await pg.locator('[data-act="tme-ok"]').click(); await pg.wait_for_timeout(900)
    ed = [p['acao'] for p in pedidos if (p.get('acao') or {}).get('tipo') == 'editar']
    ok(ed and ed[-1]['campos'] == {'item': 'tarefa', 'titulo': 'Minutar a réplica completa', 'data': dia(2)} and ed[-1]['texto'] == 'Minutar réplica', f'{tag}: edição vai ao Termo só com o que mudou, conferindo o título visto')
    est['titulo'] = None
    # audiência: hora
    await pg.evaluate(f"escEditarModal(byId('tm_{E1}_a1'))"); await pg.wait_for_timeout(300)
    await pg.fill('#tme-hora', '10:15'); await pg.locator('[data-act="tme-ok"]').click(); await pg.wait_for_timeout(800)
    ed = [p['acao'] for p in pedidos if (p.get('acao') or {}).get('tipo') == 'editar']
    ok(ed[-1]['campos'] == {'item': 'audiencia', 'hora': '10:15'} and ed[-1]['hora'] == '09:30', f'{tag}: hora da audiência vai ao Termo')
    # hierarquia do Termo não muda
    ok(await pg.evaluate(f"!indentEntry(byId('tm_{E1}_tprep'), -1) && byId('tm_{E1}_tprep').parent === 'tm_{E1}_a1'"), f'{tag}: subregistro do Termo não sai do item')
    # concluir tarefa pelo símbolo
    li = f'.entry[data-id="tm_{E1}_t{T1}"] .bul'
    await pg.locator(li).click(); await pg.wait_for_timeout(900)
    ok(any((p.get('acao') or {}).get('tipo') == 'tarefa-concluir' and p['acao']['id'] == T1 for p in pedidos), f'{tag}: concluir vai ao Termo')
    ok(any(p.get('feitos') is True for p in pedidos if 'escritorio' in p and not p.get('acao')), f'{tag}: a leitura pede também o que já foi feito')
    ok(await pg.locator(f'.entry.done[data-id="tm_{E1}_t{T1}"]').count() == 1, f'{tag}: depois de concluída, continua no dia marcada como concluída (releu o Termo)')
    ok(await pg.evaluate(f"!escEditavel(byId('tm_{E1}_t{T1}')) && !pendencias().some(e => e.termo)"), f'{tag}: concluída não se edita e não vira pendência')
    await pg.screenshot(path=SH + f'esc-feito-{tag}.png')
    # concluída no Termo por outra pessoa: na próxima leitura aparece marcada
    est['concluida'] = False; await pg.evaluate("escBuscarAgendas(true)"); await pg.wait_for_timeout(600)
    ok(await pg.locator(f'.entry.task:not(.done)[data-id="tm_{E1}_t{T1}"]').count() == 1, f'{tag}: reaberta no Termo, volta aberta')
    est['concluida'] = True; await pg.evaluate("escBuscarAgendas(true)"); await pg.wait_for_timeout(600)
    ok(await pg.locator(f'.entry.done[data-id="tm_{E1}_t{T1}"]').count() == 1, f'{tag}: concluída no próprio Termo, a agenda marca sozinha')
    # reabrir pelo símbolo
    await pg.locator(li).click(); await pg.wait_for_timeout(900)
    ok(any((p.get('acao') or {}).get('tipo') == 'tarefa-reabrir' and p['acao']['id'] == T1 for p in pedidos), f'{tag}: tocar na concluída reabre no Termo')
    ok(await pg.locator(f'.entry.task:not(.done)[data-id="tm_{E1}_t{T1}"]').count() == 1, f'{tag}: reaberta, volta aberta')
    est['concluida'] = True; await pg.evaluate("escBuscarAgendas(true)"); await pg.wait_for_timeout(600)
    # cumprir prazo (amanhã) com anotação: ir ao dia
    await pg.evaluate("ui.date = addDays(today(), 1); ui.keepDate = true; go('hoje')"); await pg.wait_for_timeout(400)
    await pg.locator(f'.entry[data-id="tm_{E1}_pf{PR}"] .bul').click(); await pg.wait_for_timeout(400)
    ok(await pg.locator('#tm-nota').count() == 1, f'{tag}: cumprir pede a anotação')
    await pg.locator('[data-act="tm-nota-ok"]').click(); await pg.wait_for_timeout(300)
    ok(not any((p.get('acao') or {}).get('tipo') == 'prazo-cumprir' for p in pedidos), f'{tag}: sem anotação não envia')
    await pg.fill('#tm-nota', 'Contestação protocolada'); est['conflito'] = True
    await pg.locator('[data-act="tm-nota-ok"]').click(); await pg.wait_for_timeout(900)
    ok(any((p.get('acao') or {}).get('nota') == 'Contestação protocolada' for p in pedidos), f'{tag}: cumprir envia a anotação ao Termo')
    ok('mudou no Termo' in (await pg.inner_text('#toast') if await pg.locator('#toast').count() else ''), f'{tag}: conflito avisa')
    ok(await pg.locator(f'.entry[data-id="tm_{E1}_pf{PR}"]').count() == 1, f'{tag}: com conflito, o item continua (releu)')
    est['conflito'] = False
    # nota sua dentro do item
    await pg.evaluate(f"addEntry({{ type: 'note', text: 'Pedir documentos à cliente', parent: 'tm_{E1}_pf{PR}' }}); save()"); await pg.wait_for_timeout(300)
    loja = await pg.evaluate(f"JSON.parse(localStorage.getItem(lsKey('esc_{E1}')))")
    ok(any(e['text'] == 'Pedir documentos à cliente' for e in loja['entries']), f'{tag}: nota dentro do item fica na agenda do escritório')
    ok(not any(e.get('termo') for e in loja['entries']), f'{tag}: itens do Termo não são gravados')
    ok(await pg.locator('.entry', has_text='Pedir documentos à cliente').count() == 1, f'{tag}: a nota aparece dentro do item')
    await pg.evaluate("cloudSync()"); await pg.wait_for_timeout(800)
    ok(not any(str(r['id']).find('tm_') >= 0 for r in await pg.evaluate("window.__up")), f'{tag}: nada do Termo vai para a nuvem da Agenda')
    ok(await pg.evaluate("!pendencias().some(e => e.termo)"), f'{tag}: itens do Termo não entram nas pendências da agenda')
    # Todas as agendas
    await pg.evaluate("ACT['todas-on'](); ui.date = today(); go('hoje')"); await pg.wait_for_timeout(900)
    ok(await pg.locator('.entry.termo .agselo', has_text='Vale Souza').count() >= 1, f'{tag}: no modo Todas, o escritório aparece com selo')
    await pg.screenshot(path=SH + f'esc-todas-{tag}.png', full_page=True)
    ok(not erros, f'{tag}: sem erros {erros[:2]}')
    await ctx.close()
async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        for l, t in [(1280, 'light'), (1280, 'dark'), (390, 'light'), (390, 'dark')]: await caso(b, l, t)
        await b.close()
    print('\n' + ('TUDO OK' if not falhas else f'{len(falhas)} FALHA(S)'))
asyncio.run(main())
