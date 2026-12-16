"""Etapa 4 (1.55.0; desenho aprovado em 1.56.0): chat do Pacote Inicial (msagem) na agenda. Convex simulado (window.convex falso).
1.56.0: grupos Disponíveis/Offline, barra "Chat (N)", mensagem pessoal, configurações guardadas no servidor, chamar atenção
(a janela balança), aba minimizada que pisca quando chega mensagem, Entregue/Lida/Recado deixado.
Confere: entra com a sessão (token) e, na rede do trabalho, com a chave do aparelho; lista com colegas (tags) e amigos;
filtro por tag e busca; abrir conversa, enviar com Enter, Ctrl+B; marcar como lidas; trocar status; adicionar colega
como amigo; colega sem conta desligado; embutida no Termo não aparece; celular com botão acima da barra e tela cheia.
Uso: python3 -m http.server 8765 na raiz e python3 testes/teste_chat.py"""
import os, asyncio, tempfile
from playwright.async_api import async_playwright
URL = os.environ.get('AGENDA_URL', 'http://localhost:8765/index.html')
SH = os.environ.get('SHOTS', tempfile.gettempdir()) + '/'
IPH = 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
falhas = []
def ok(c, m):
    print(('OK  ' if c else 'FALHA ') + m)
    if not c: falhas.append(m)
# Convex falso: guarda chamadas e responde as consultas assinadas; __push(nome) reenvia os dados às assinaturas.
FAKE = r"""(via) => {
  CLOUD.user = { id: 'eu-0000', email: 'moises@x.com' }; CLOUD.via = via; cloudSchedule = () => {};
  if (via === 'ponte') localStorage.setItem(PONTE_KEY, 'k'.repeat(48));
  cloudClient = async () => ({ auth: { getSession: async () => ({ data: { session: { access_token: 'tk-moises' } } }) } });
  const nome = (p) => new Proxy({}, { get: (_, k) => typeof k === 'string' ? (p ? p + ':' + k : nome(k)) : undefined });
  const api = new Proxy({}, { get: (_, m) => new Proxy({}, { get: (_, f) => m + ':' + f }) });
  window.__db = {
    contatos: { contatos: [
      { tipo: 'colega', userId: 'u1', nome: 'Ana Carolina Nogueira', tags: ['Moisés do Vale Advogado'], status: 'online', naoLidas: 2 },
      { tipo: 'colega', userId: 'u2', nome: 'Beto Lima', tags: ['Cagece', 'Moisés do Vale Advogado'], status: 'away', amizade: 'amigo' },
      { tipo: 'colega', userId: 'u3', nome: 'Carla Reis', tags: ['Cagece'], status: 'busy' },
      { tipo: 'colega', nome: 'Eva Rocha', tags: ['Cagece'], status: 'offline' },
      { tipo: 'amigo', userId: 'u6', nome: 'Zeca Almeida', tags: [], status: 'online' },
    ] },
    eu: { userId: 'me', nome: 'Moisés do Vale Souza', status: 'online', statusMessage: 'Na Cagece até 17h' },
    prefs: { amigos: true, semConta: true, lugaresOcultos: [], entrarComo: 'ultimo', enterEnvia: true, som: false, abrirAberto: false, compacta: false, todos: 'status', offline: 'separado' },
    secoes: [{ id: 'fam', nome: 'Família' }],
    atencoes: [],
    cartao: { u1: { userId: 'u1', nome: 'Ana Carolina Nogueira', username: 'anacarolina', status: 'online', tipo: 'colega', email: 'ana@exemplo.com.br', redes: [],
      lugares: [{ tipo: 'escritorio', nome: 'Moisés do Vale Advogado', funcao: 'advogado', oab: 'CE 00.000', desde: '2025-03-10T12:00:00Z' }] },
      u3: { userId: 'u3', nome: 'Carla Reis', status: 'offline', onlineEm: Date.now() - 20 * 60000, tipo: 'colega', redes: [], lugares: [{ tipo: 'ambiente', nome: 'Cagece', funcao: 'coordenador', setor: 'Contratos' }] } },
    conversa: { u1: [{ id: 'm1', minha: false, texto: 'Bom dia! Viu o **prazo**?', tipo: 'text', em: Date.now() - 60000, lida: true }] },
  };
  window.__ch = []; const subs = [];
  window.__push = () => subs.forEach(s => s.cb(s.dado()));
  class ConvexClient {
    constructor(url){ this.url = url; }
    setAuth(f){ this.auth = f; __ch.push({ t: 'setAuth' }); }
    async action(n, a){ __ch.push({ t: 'action', n, a: JSON.parse(JSON.stringify(a)) }); if (n === 'auth:signIn') return { tokens: { token: 'h.' + btoa(JSON.stringify({ exp: Date.now() / 1000 + 3600 })) + '.s', refreshToken: 'r' } }; return { colegas: 4 }; }
    async query(n, a){ __ch.push({ t: 'query', n, a }); return n === 'pacote:cartao' ? (__db.cartao[a.userId] || null) : null; }
    async mutation(n, a){ __ch.push({ t: 'mutation', n, a: JSON.parse(JSON.stringify(a)) });
      if (n === 'pacote:enviar'){ (__db.conversa[a.para] = __db.conversa[a.para] || []).push({ id: 'n' + __ch.length, minha: true, texto: a.texto, mencoes: a.mencoes, tipo: 'text', em: Date.now(), lida: false }); setTimeout(__push, 10); }
      if (n === 'pacote:urlEnvio') return 'https://upload.test/u';
      if (n === 'pacote:enviarArquivo'){ (__db.conversa[a.para] = __db.conversa[a.para] || []).push({ id: 'f' + __ch.length, minha: true, texto: a.nome, tipo: 'file', arq: { nome: a.nome, tipo: a.tipo, tamanho: 2048, url: 'https://upload.test/arquivo', ...(a.audio ? { audio: a.audio } : {}) }, em: Date.now(), lida: false }); setTimeout(__push, 10); }
      if (n === 'pacote:marcarLidas'){ const c = __db.contatos.contatos.find(x => x.userId === a.de); if (c) c.naoLidas = 0; setTimeout(__push, 10); }
      if (n === 'pacote:adicionarAmigo'){ __db.contatos.contatos.find(x => x.userId === a.userId).amizade = 'pedido'; setTimeout(__push, 10); }
      if (n === 'userStatus:updateStatus'){ __db.eu.status = a.status; setTimeout(__push, 10); }
      if (n === 'pacote:salvarPreferencias'){ Object.assign(__db.prefs, a); setTimeout(__push, 10); }
      if (n === 'pacote:salvarRecado'){ __db.eu.statusMessage = a.texto; setTimeout(__push, 10); }
      return null; }
    onUpdate(n, a, cb){ const dado = () => JSON.parse(JSON.stringify(n === 'pacote:contatos' ? __db.contatos : n === 'pacote:meuStatus' ? __db.eu : n === 'pacote:preferencias' ? __db.prefs : n === 'pacote:atencoes' ? __db.atencoes : n === 'pacote:cartao' ? (__db.cartao[a.userId] || null) : n === 'pacote:secoes' ? __db.secoes : (__db.conversa[a.com] || [])));
      const s = { n, a, cb, dado }; subs.push(s); setTimeout(() => cb(dado()), 5); return () => subs.splice(subs.indexOf(s), 1); }
    close(){}
  }
  window.convex = { ConvexClient, ConvexHttpClient: ConvexClient, anyApi: api };
  _libs.convex = Promise.resolve();
}"""
async def caso(b, largura, tema, via='direto'):
    cel = largura < 600; tag = f'{"cel" if cel else "pc"}-{tema}-{via}'
    ctx = await b.new_context(viewport={'width': largura, 'height': 900}, user_agent=IPH if cel else None, color_scheme=tema, is_mobile=cel, has_touch=cel, permissions=['microphone'])
    await ctx.add_init_script("localStorage.setItem('agendaInicial.conta','teste');")
    pg = await ctx.new_page(); erros = []; pg.on('pageerror', lambda e: erros.append(str(e)))
    await pg.goto(URL); await pg.wait_for_timeout(900)
    await pg.evaluate(FAKE, via); await pg.evaluate("chatIniciar()"); await pg.wait_for_timeout(400)
    ch = await pg.evaluate("__ch")
    si = [c for c in ch if c.get('n') == 'auth:signIn']
    esperado = {'chave': 'k' * 48} if via == 'ponte' else {'token': 'tk-moises'}
    ok(len(si) == 1 and si[0]['a'] == {'provider': 'pacote', 'params': esperado}, f'{tag}: entra no msagem com a credencial do Pacote ({via})')
    ok(any(c.get('n') == 'pacote:atualizar' for c in ch) and any(c.get('n') == 'userStatus:initializeUserStatus' for c in ch), f'{tag}: renova colegas e inicia o status')
    barra = pg.locator('#chat .chat-barra')
    ok(await barra.count() == 1 and '2' in await barra.inner_text() and (cel or '(4)' in await barra.inner_text()), f'{tag}: barra "Chat (4)" com 2 não lidas')
    await pg.screenshot(path=SH + f'chat-barra-{tag}.png')
    await barra.click(); await pg.wait_for_timeout(200)
    nomes = await pg.locator('#chat .chat-ct .cn').all_inner_texts()
    ok(nomes == ['Ana Carolina Nogueira', 'Zeca Almeida', 'Carla Reis', 'Beto Lima'], f'{tag}: Disponíveis em ordem {nomes}')
    grupos = await pg.locator('#chat .chat-grupo').all_inner_texts()
    ok(len(grupos) == 2 and grupos[0].startswith('DISPON') and grupos[0].endswith('4') and 'OFFLINE' in grupos[1].upper() and grupos[1].endswith('1'), f'{tag}: grupos {grupos}')
    ok('Na Cagece até 17h' in await pg.locator('#chat .chat-lista .chat-rec').inner_text(), f'{tag}: mensagem pessoal sob o nome')
    await pg.locator('#chat [data-ca=sec][data-k="todos/offline"]').click(); await pg.wait_for_timeout(100)
    ok(await pg.locator('#chat .chat-ct.sem .chat-cta[disabled]').count() == 1, f'{tag}: Offline abre e mostra colega sem conta desligado')
    ok(await pg.locator('#chat .chat-ct', has_text='Carla Reis').locator('[data-ca=amigo]').count() == 1 and await pg.locator('#chat .chat-ct', has_text='Beto Lima').locator('[data-ca=amigo]').count() == 0, f'{tag}: + só em colega que não é amigo')
    # Todos por seções: Colegas (por lugar) e Amigos (por seção), Offline no fim; a pessoa aparece em cada seção dela
    await pg.evaluate("__db.prefs.todos = 'secoes'; __push()"); await pg.wait_for_timeout(150)
    g = await pg.locator('#chat .chat-grupo').all_inner_texts()
    ok([x.split('\n')[0].strip() for x in g] == ['TRABALHO 3/4', 'AMIGOS 2/2', 'OFFLINE 1'] or [' '.join(x.split()) for x in g] == ['TRABALHO 3/4', 'AMIGOS 2/2', 'OFFLINE 1'], f'{tag}: Todos por seções {g}')
    subs = [' '.join(x.split()) for x in await pg.locator('#chat .chat-subg').all_inner_texts()]
    ok(subs == ['Cagece 2', 'Moisés do Vale Advogado 2'] and await pg.locator('#chat .chat-ct', has_text='Zeca Almeida').count() == 1, f'{tag}: subseções {subs}')
    ok(await pg.locator('#chat .chat-ct', has_text='Beto Lima').count() == 3, f'{tag}: Beto em cada seção dele')
    await pg.screenshot(path=SH + f'chat-secoes-{tag}.png')
    await pg.locator('#chat .chat-abl [data-f=colegas]').click(); await pg.wait_for_timeout(100)
    g = [' '.join(x.split()) for x in await pg.locator('#chat .chat-grupo').all_inner_texts()]
    ok(g == ['CAGECE 2', 'MOISÉS DO VALE ADVOGADO 2', 'OFFLINE 1'] and await pg.locator('#chat .chat-ct', has_text='Eva Rocha').count() == 0, f'{tag}: aba Colegas, offline recolhido {g}')
    await pg.locator('#chat .chat-grupo', has_text='CAGECE').click(); await pg.wait_for_timeout(100)
    ok(await pg.locator('#chat .chat-ct', has_text='Carla Reis').count() == 0 and 'colegas/l:Cagece' in await pg.evaluate("localStorage.getItem('agendaInicial.chat.fechados')"), f'{tag}: seção recolhe e fica lembrada')
    await pg.locator('#chat .chat-grupo', has_text='CAGECE').click(); await pg.wait_for_timeout(100)
    await pg.locator('#chat .chat-abl [data-f=amigos]').click(); await pg.wait_for_timeout(100)
    g = [' '.join(x.split()) for x in await pg.locator('#chat .chat-grupo').all_inner_texts()]
    ok(g == [] and await pg.locator('#chat .chat-soltos .chat-ct').count() == 2 and await pg.locator('#chat .chat-abl [data-f=colegas]').inner_text() == 'Trabalho', f'{tag}: aba Amigos, sem seção soltos no topo {g}')
    await pg.locator('#chat .chat-abl [data-f=todos]').click()
    await pg.evaluate("__db.prefs.todos = 'status'; __push()"); await pg.wait_for_timeout(150)
    await pg.locator('#chat .chat-busca').fill('zec'); await pg.wait_for_timeout(100)
    ok(await pg.locator('#chat .chat-ct').count() == 1, f'{tag}: busca')
    await pg.locator('#chat .chat-busca').fill('')
    await pg.locator('#chat [data-ca=sec][data-k="todos/offline"]').click(); await pg.wait_for_timeout(100)
    await pg.screenshot(path=SH + f'chat-lista-{tag}.png')
    # cartão a partir da lista: Carla offline mostra "online há 20 min"; Chamar atenção desligado
    await pg.evaluate("__db.contatos.contatos[2].status = 'offline'; __push()"); await pg.wait_for_timeout(100)
    await pg.locator('#chat [data-ca=sec][data-k="todos/offline"]').click(); await pg.wait_for_timeout(100)
    await pg.locator('#chat .chat-ct', has_text='Carla Reis').locator('.cfb').click(); await pg.wait_for_timeout(150)
    card = pg.locator('#chat .chat-card')
    ok(await card.count() == 1 and 'online há 20 min' in await card.inner_text() and 'Coordenador · Contratos' in await card.inner_text() and await card.locator('[data-ca=atencao]').is_disabled(), f'{tag}: cartão da lista com online há e função')
    if not cel:
        cb = await card.bounding_box(); lb = await pg.locator('#chat .chat-lista').bounding_box()
        ok(cb['x'] + cb['width'] <= lb['x'], f'{tag}: cartão ao lado da lista, sem cobri-la')
    await pg.mouse.click(5, 5); await pg.wait_for_timeout(100)
    ok(await pg.locator('#chat .chat-card').count() == 0, f'{tag}: clique fora fecha o cartão')
    await pg.evaluate("__db.contatos.contatos[2].status = 'busy'; __push()"); await pg.wait_for_timeout(100)
    await pg.locator('#chat [data-ca=sec][data-k="todos/offline"]').click(); await pg.wait_for_timeout(100)
    # mensagem pessoal: clique, escreve, Enter salva
    await pg.locator('#chat .chat-lista .chat-rec').click(); campo = pg.locator('#chat .chat-rec-campo')
    await campo.fill('Em audiência'); await campo.press('Enter'); await pg.wait_for_timeout(150)
    ok(any(c.get('n') == 'pacote:salvarRecado' and c['a'] == {'texto': 'Em audiência'} for c in await pg.evaluate("__ch")) and 'Em audiência' in await pg.locator('#chat .chat-lista .chat-rec').inner_text(), f'{tag}: mensagem pessoal salva no servidor')
    # configurações: esconder amigos pessoais e um lugar
    await pg.locator('#chat [data-ca=config]').click(); await pg.wait_for_timeout(100)
    await pg.screenshot(path=SH + f'chat-config-{tag}.png')
    await pg.locator('#chat .chat-op', has_text='Mostrar amigos pessoais').click(); await pg.wait_for_timeout(150)
    ok(any(c.get('n') == 'pacote:salvarPreferencias' and c['a'] == {'amigos': False} for c in await pg.evaluate("__ch")), f'{tag}: configuração salva no servidor')
    await pg.locator('#chat [data-ca=voltar-cfg]').click(); await pg.wait_for_timeout(100)
    ok('Zeca Almeida' not in await pg.locator('#chat .chat-grupos').inner_text() and await pg.locator('#chat .chat-filtros button', has_text='Amigos').count() == 0, f'{tag}: sem amigos pessoais na lista')
    await pg.locator('#chat [data-ca=config]').click(); await pg.locator('#chat .chat-op', has_text='Mostrar amigos pessoais').click(); await pg.locator('#chat [data-ca=voltar-cfg]').click(); await pg.wait_for_timeout(150)
    # adicionar amigo
    await pg.locator('#chat .chat-ct', has_text='Carla Reis').locator('[data-ca=amigo]').click(); await pg.wait_for_timeout(150)
    ok(await pg.locator('#chat .chat-ct', has_text='Carla Reis').locator('.cped').count() == 1, f'{tag}: pedido enviado à Carla')
    # status
    await pg.locator('#chat .chat-stb').click(); await pg.locator('#chat .chat-menu [data-s=busy]').click(); await pg.wait_for_timeout(100)
    ok(any(c.get('n') == 'userStatus:updateStatus' and c['a'].get('status') == 'busy' for c in await pg.evaluate("__ch")), f'{tag}: troca de status')
    # conversa
    await pg.locator('#chat .chat-ct', has_text='Ana Carolina').locator('.chat-cta').click(); await pg.wait_for_timeout(250)
    conv = pg.locator('#chat .chat-conv')
    ok(await conv.count() == 1 and await conv.locator('.cmt b', has_text='prazo').count() == 1, f'{tag}: conversa aberta com o texto formatado')
    ok(any(c.get('n') == 'pacote:marcarLidas' and c['a'] == {'de': 'u1'} for c in await pg.evaluate("__ch")), f'{tag}: marca como lidas ao abrir')
    ta = conv.locator('textarea')
    await ta.fill('ver prazo'); await ta.evaluate("e=>e.setSelectionRange(4,9)"); await ta.press('Control+b'); await ta.press('Enter'); await pg.wait_for_timeout(200)
    env = [c for c in await pg.evaluate("__ch") if c.get('n') == 'pacote:enviar']
    ok(len(env) == 1 and env[0]['a'] == {'para': 'u1', 'texto': 'ver **prazo**'}, f'{tag}: Enter envia com Ctrl+B')
    ok(await conv.locator('.cm.minha .cmt b', has_text='prazo').count() == 1 and await ta.input_value() == '', f'{tag}: mensagem aparece e o campo limpa')
    ok(await conv.locator('.csit').inner_text() == 'Entregue', f'{tag}: Entregue na última mensagem minha')
    # @ cita pessoa, arquivo e caderno; arquivo sem acesso pergunta e compartilha; #tag vira marcador
    await pg.evaluate("""() => { S.files.push({ id: 'f1', name: 'Contrato.pdf', nuvem: { prov: 'gdrive', id: 'g1', url: 'https://drive.google.com/file/d/g1' } }, { id: 'c1', kind: 'caderno', title: 'Caderno Denyse', name: 'c.md' });
      PES.lista = [{ id: 'p-ana', email: 'ana@exemplo.com.br', nome: 'Ana Carolina' }]; window.compEnviar = async (t, o, para) => { __ch.push({ t: 'comp', tipo: t, id: o.id, para }); }; }""")
    dialogos = []
    async def aceitar(d): dialogos.append(d.message); await d.accept()
    pg.on('dialog', aceitar)
    await ta.click(); await ta.type('Veja @be'); await pg.wait_for_timeout(100)
    ok(await conv.locator('.chat-menc button', has_text='Beto Lima').count() == 1, f'{tag}: @ mostra pessoas')
    await ta.press('Enter'); await ta.type('e @contr'); await pg.wait_for_timeout(100)
    grupos_m = await conv.locator('.chat-menc-g').all_inner_texts()
    ok('ARQUIVOS' in [g.upper() for g in grupos_m], f'{tag}: @ mostra arquivos {grupos_m}')
    await pg.screenshot(path=SH + f'chat-arroba-{tag}.png')
    await ta.press('Enter'); await ta.type('e @cadern'); await pg.wait_for_timeout(100); await ta.press('Enter'); await ta.type('#prazo'); await ta.press('Enter'); await pg.wait_for_timeout(400)
    env = [c for c in await pg.evaluate("__ch") if c.get('n') == 'pacote:enviar']
    ultimo = env[-1]['a'] if env else {}
    ok(ultimo.get('texto') == 'Veja @Beto Lima e @Contrato.pdf e @Caderno Denyse #prazo' and [m['tipo'] for m in ultimo.get('mencoes', [])] == ['pessoa', 'arquivo', 'arquivo'] and ultimo['mencoes'][1].get('url') == 'https://drive.google.com/file/d/g1', f'{tag}: envia com menções {ultimo}')
    comp = [c for c in await pg.evaluate("__ch") if c.get('t') == 'comp']
    ok(len(dialogos) == 2 and 'só leitura' in dialogos[0] and [(c['tipo'], c['para']) for c in comp] == [('arquivo', ['p-ana']), ('caderno', ['p-ana'])], f'{tag}: pergunta e compartilha {dialogos} {comp}')
    ok(await conv.locator('.chat-mencao[data-id=u2]').count() == 1 and await conv.locator('a.chat-mencao.arq[href*=drive]').count() == 1 and await conv.locator('.chat-tag[data-tag=prazo]').count() == 1, f'{tag}: menções e tag na mensagem')
    # arquivo pelo clipe e áudio gravado
    await pg.route('https://upload.test/**', lambda r: r.fulfill(status=200, content_type='application/json', body='{"storageId":"st1"}'))
    await conv.locator('.chat-sel').set_input_files({'name': 'Petição.pdf', 'mimeType': 'application/pdf', 'buffer': b'%PDF-1.4'}); await pg.wait_for_timeout(500)
    ea = [c for c in await pg.evaluate("__ch") if c.get('n') == 'pacote:enviarArquivo']
    ok(len(ea) == 1 and ea[0]['a'] == {'para': 'u1', 'fileId': 'st1', 'nome': 'Petição.pdf', 'tipo': 'application/pdf'} and await conv.locator('.chat-carq', has_text='Petição.pdf').count() == 1, f'{tag}: arquivo enviado aparece como cartão')
    # o anexo abre no leitor da agenda, por cima da página; o ícone ao lado só baixa
    ok(await conv.locator('.chat-carq a.chat-carq-a[download]').count() == 1, f'{tag}: ícone de baixar ao lado do cartão')
    await pg.route('https://upload.test/arquivo', lambda r: r.fulfill(status=200, content_type='application/pdf', body=b'%PDF-1.4'))
    await conv.locator('.chat-carq-abrir', has_text='Petição.pdf').click(); await pg.wait_for_timeout(500)
    barra = await pg.locator('#vbar .nm').inner_text() if await pg.locator('#vbar .nm').count() else ''
    ok(await pg.locator('#viewer').is_visible() and 'Petição.pdf' in barra and 'anexo do chat' in barra and len(pg.context.pages) == 1, f'{tag}: anexo abre no leitor sem sair da página {barra!r}')
    await pg.screenshot(path=SH + f'chat-leitor-{tag}.png')
    await pg.locator('#vbar [data-act=v-close]').click(); await pg.wait_for_timeout(150)
    ok(not await pg.locator('#viewer').is_visible(), f'{tag}: fechar o leitor volta à conversa')
    await pg.route('https://upload.test/arquivo', lambda r: r.abort())
    await conv.locator('.chat-carq-abrir', has_text='Petição.pdf').click(); await pg.wait_for_timeout(400)
    ok('Abrir em janela' in await pg.locator('#vbody').inner_text(), f'{tag}: sem cópia, o leitor oferece abrir em janela')
    await pg.locator('#vbar [data-act=v-close]').click(); await pg.wait_for_timeout(150)
    await conv.locator('[data-ca=gravar]').click(); await pg.wait_for_timeout(1600)
    ok(await conv.locator('.chat-grav').count() == 1, f'{tag}: gravando')
    await pg.screenshot(path=SH + f'chat-gravando-{tag}.png')
    await conv.locator('[data-g=enviar]').click(); await pg.wait_for_timeout(800)
    ea = [c for c in await pg.evaluate("__ch") if c.get('n') == 'pacote:enviarArquivo']
    au = ea[-1]['a'] if ea else {}
    ok(len(ea) == 2 and au.get('nome') == 'Áudio' and 1 < au['audio']['duracao'] < 4 and len(au['audio']['onda']) == 48 and await conv.locator('.chat-player').count() == 1, f'{tag}: áudio enviado com onda e player')
    await pg.screenshot(path=SH + f'chat-midia-{tag}.png')
    pg.remove_listener('dialog', aceitar)
    ok(await conv.locator('[data-ca=atencao]').count() == 0, f'{tag}: chamar atenção saiu do cabeçalho')
    await conv.locator('.cfb').click(); await pg.wait_for_timeout(150)
    card = pg.locator('#chat .chat-card')
    txt = await card.inner_text() if await card.count() else ''
    ok('Advogado · OAB CE 00.000 · desde mar. 2025' in txt and 'ana@exemplo.com.br' in txt and '@anacarolina' in txt, f'{tag}: cartão com trabalho, e-mail e usuário')
    await pg.screenshot(path=SH + f'chat-cartao-{tag}.png')
    await card.locator('[data-ca=atencao]').click(); await pg.wait_for_timeout(150)
    ok(any(c.get('n') == 'pacote:chamarAtencao' and c['a'] == {'para': 'u1'} for c in await pg.evaluate("__ch")) and 'Atenção chamada' in await card.inner_text(), f'{tag}: chamar atenção pelo cartão')
    await pg.keyboard.press('Escape'); await pg.wait_for_timeout(100)
    ok(await pg.locator('#chat .chat-card').count() == 0, f'{tag}: Esc fecha o cartão')
    await pg.evaluate("__db.atencoes = [{ id: 'n1', de: 'u1', em: Date.now() }]; __push()"); await pg.wait_for_timeout(60)
    ok(await pg.locator('#chat .chat-conv.balanca').count() == 1, f'{tag}: chamaram a atenção: a janela balança')
    await pg.screenshot(path=SH + f'chat-conversa-{tag}.png')
    if cel:
        await ta.focus(); await pg.wait_for_timeout(150)
        ok(await pg.evaluate("!document.querySelector('#barrafmt') || document.querySelector('#barrafmt').hidden"), f'{tag}: barra de formatação da agenda não aparece no chat')
    if cel:
        await conv.locator('[aria-label=Voltar]').click(); await pg.wait_for_timeout(100)
        ok(await pg.locator('#chat .chat-conv').count() == 0, f'{tag}: Voltar fecha a conversa')
        await pg.locator('#chat [data-ca=recolher]').click(); await pg.wait_for_timeout(100)
        bb = await pg.locator('#chat .chat-barra').bounding_box(); tb = await pg.locator('.tabbar').bounding_box()
        ok(bb and tb and bb['y'] + bb['height'] <= tb['y'], f'{tag}: botão redondo acima da barra de abas')
    else:
        await conv.locator('[data-ca=minimizar]').click(); await pg.wait_for_timeout(100)
        ok(await pg.locator('#chat .chat-amin', has_text='Ana').count() == 1, f'{tag}: minimizar vira aba pequena')
        # recarregar: abas e aberto lembrados
        ok(await pg.evaluate("JSON.parse(localStorage.getItem('agendaInicial.chat.abas'))[0].min") is True, f'{tag}: abas lembradas')
        await pg.evaluate("__db.contatos.contatos[1].naoLidas = 1; __push()"); await pg.wait_for_timeout(100)
        ok(await pg.locator('#chat .chat-amin.pisca', has_text='Beto').count() == 1, f'{tag}: mensagem do Beto vira aba que pisca')
        await pg.screenshot(path=SH + f'chat-abas-{tag}.png')
    # Offline: desconectado do chat
    await pg.evaluate("__db.contatos = { contatos: [], offline: true }; __db.eu.status = 'offline'; __push()"); await pg.wait_for_timeout(150)
    if not await pg.locator('#chat .chat-lista').count(): await pg.locator('#chat .chat-barra').click(); await pg.wait_for_timeout(100)
    ok(await pg.locator('#chat .chat-off').count() == 1 and not await pg.locator('#chat .chat-corpo').is_visible() and await pg.locator('#chat .chat-ct:visible').count() == 0 and await pg.locator('#chat .chat-conv, #chat .chat-amin').count() == 0, f'{tag}: offline mostra "Você está offline", sem lista nem conversas')
    await pg.screenshot(path=SH + f'chat-offline-{tag}.png')
    await pg.locator('#chat .chat-off [data-s=online]').click(); await pg.wait_for_timeout(100)
    ok(any(c.get('n') == 'userStatus:updateStatus' and c['a'].get('status') == 'online' for c in await pg.evaluate("__ch")), f'{tag}: Ficar disponível muda o status')
    ok(not erros, f'{tag}: sem erros {erros[:2]}')
    await ctx.close()
async def embutida(b):
    ctx = await b.new_context(viewport={'width': 1200, 'height': 800})
    await ctx.add_init_script("localStorage.setItem('agendaInicial.conta','teste');")
    pg = await ctx.new_page()
    await pg.set_content(f'<iframe src="{URL}?embutido=1" style="width:1100px;height:700px"></iframe>'); await pg.wait_for_timeout(1500)
    fr = pg.frames[1]
    await fr.evaluate(FAKE, 'direto'); await fr.evaluate("chatIniciar()"); await pg.wait_for_timeout(300)
    ok(await fr.locator('#chat').count() == 0 and not any(c.get('n') == 'auth:signIn' for c in await fr.evaluate("__ch")), 'embutida no Termo: sem chat (o do Termo já aparece)')
    await ctx.close()
async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream'])
        for l, t in [(1440, 'light'), (1440, 'dark'), (390, 'light'), (390, 'dark')]: await caso(b, l, t)
        await caso(b, 1440, 'light', 'ponte')
        await embutida(b)
        await b.close()
    print('\n' + ('TUDO OK' if not falhas else f'{len(falhas)} FALHA(S)'))
    raise SystemExit(1 if falhas else 0)
asyncio.run(main())
