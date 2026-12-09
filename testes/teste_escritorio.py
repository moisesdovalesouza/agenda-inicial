import asyncio, json, os, tempfile
from playwright.async_api import async_playwright
SH=os.environ.get('SHOTS', tempfile.gettempdir())+'/'
URL=os.environ.get('AGENDA_URL','http://localhost:8765/index.html')  # python3 -m http.server 8765 na raiz do repositório
IPH='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
E1='11111111-1111-1111-1111-111111111111'
falhas=[]
def ok(c,m):
    print(('OK  ' if c else 'FALHA ')+m)
    if not c: falhas.append(m)
def dia(n):
    import datetime; return (datetime.date.today()+datetime.timedelta(days=n)).isoformat()
ITENS=[
 {'chave':'pf1','data':dia(-2),'hora':None,'tipo':'Prazo','texto':'Contestação','detalhe':None,'demanda':'0001234-56.2026 · Indenização · Fulano × Banco','quem':'Moisés do Vale','alerta':True,'href':'https://termoinicial.vercel.app/escritorio/abrir?e='+E1+'&para=%2Fprocessos%2Fp1','info':[['Prazo fatal','10/12/2026'],['Responsável','Moisés do Vale']]},
 {'chave':'a1','data':dia(0),'hora':'09:30','tipo':'Audiência','texto':'Audiência de conciliação','detalhe':'Virtual','demanda':'0009999-00.2026 · Alimentos','quem':'Ana Carolina','alerta':True,'href':'https://termoinicial.vercel.app/x','link':'https://meet.google.com/abc','info':[['Quando','hoje, 09:30 às 10:30'],['Modalidade','Virtual'],['Participantes','Cliente; Parte contrária']],'clientes':'Maria'},
 {'chave':'t1','data':dia(3),'hora':None,'tipo':'Tarefa','texto':'Minutar réplica','detalhe':None,'demanda':None,'quem':'Moisés do Vale','alerta':False,'href':'https://termoinicial.vercel.app/tarefas','info':[['Prioridade','Alta']]},
]
async def caso(b, largura, tema):
    cel = largura < 600
    ctx = await b.new_context(viewport={'width':largura,'height':900 if not cel else 844}, user_agent=IPH if cel else None, color_scheme=tema, has_touch=cel, is_mobile=cel)
    await ctx.add_init_script("localStorage.setItem('agendaInicial.conta','teste');")
    pedidos=[]
    async def rota(route):
        corpo=json.loads(route.request.post_data or '{}'); pedidos.append(corpo)
        if 'escritorio' not in corpo:
            r={'ok':True,'escritorios':[{'id':E1,'nome':'Vale Souza Advocacia','cor':None,'funcao':'dono','gestor':True}]}
        else:
            r={'ok':True,'escritorio':{'id':E1,'nome':'Vale Souza Advocacia','cor':None,'funcao':'dono','gestor':True},'itens':ITENS if corpo.get('pessoa')!='eu' else ITENS[:1],
               'membros':[{'id':'u1','nome':'Moisés do Vale'},{'id':'u2','nome':'Ana Carolina'}],'calendario':[{'data':dia(3),'ate':None,'nome':'Feriado municipal','tipo':'feriado','comarca':None}],'hoje':dia(0),'eu':'u1'}
        await route.fulfill(status=200, content_type='application/json', body=json.dumps(r), headers={'access-control-allow-origin':'*'})
    await ctx.route('https://termoinicial.vercel.app/api/agenda-inicial/escritorio', rota)
    p = await ctx.new_page(); erros=[]
    p.on('pageerror', lambda e: erros.append(str(e)))
    await p.goto(URL+'#escritorio='+E1); await p.wait_for_timeout(1200)
    tag=f'{largura}-{tema}'
    # sem login: pede para entrar
    ok(await p.locator('.page', has_text='Entre com a conta Google').count()>0 or await p.locator('.page', has_text='não está entre').count()>0, f'{tag}: sem login, aviso')
    await p.evaluate("CLOUD.user={id:'u1',email:'t@x.com'}; CLOUD.via='direto'; cloudClient=async()=>({auth:{getSession:async()=>({data:{session:{access_token:'jwt'}}})}}); escPuxar()"); await p.wait_for_timeout(600)
    ok(await p.evaluate("ESC.lista.length")==1, f'{tag}: escritórios carregados')
    await p.evaluate("render()"); await p.wait_for_timeout(800)
    ok(await p.locator('.escrow').count()==3, f'{tag}: três itens do Termo')
    ok(await p.locator('h2', has_text='Atrasados').count()==1, f'{tag}: atrasados separados')
    ok(await p.locator('.escfer', has_text='Feriado municipal').count()==1, f'{tag}: feriado do escritório no dia')
    await p.screenshot(path=SH+f'esc-{tag}.png', full_page=True)
    await p.locator('.escrow[data-k="a1"]').click(); await p.wait_for_timeout(400)
    ok(await p.locator('#modalbox a', has_text='Entrar na sala').count()==1, f'{tag}: audiência virtual com link da sala')
    ok(await p.locator('#modalbox a', has_text='Abrir no Termo').count()==1, f'{tag}: abrir no Termo')
    ok(await p.locator('#modalbox dt', has_text='Participantes').count()==1, f'{tag}: campos do Termo na janela')
    await p.screenshot(path=SH+f'esc-item-{tag}.png')
    await p.keyboard.press('Escape'); await p.evaluate("closeModal()"); await p.wait_for_timeout(300)
    await p.locator('[data-act="esc-pessoa"][data-k="eu"]').click(); await p.wait_for_timeout(800)
    ok(pedidos[-1].get('pessoa')=='eu', f'{tag}: filtro Meus pede ao Termo')
    ok(await p.locator('.escrow').count()==1, f'{tag}: só os meus')
    # menu de agendas e barra lateral
    if not cel:
        ok(await p.locator('#side [data-act="esc-ir"]').count()==1, f'{tag}: escritório na barra lateral')
    # a agenda pessoal continua intacta
    await p.evaluate("go('hoje')"); await p.wait_for_timeout(300)
    ok(await p.evaluate("S.entries.some(e => /Contestação|réplica/.test(e.text))")==False, f'{tag}: nada copiado para a agenda pessoal')
    # cópia guardada no aparelho
    ok('Vale Souza' in (await p.evaluate("localStorage.getItem('agendaInicial.escritorios')") or ''), f'{tag}: leitura guardada para abrir sem internet')
    ok(not erros, f'{tag}: sem erros de página {erros[:2]}')
    await ctx.close()
async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        for l,t in [(1280,'light'),(1280,'dark'),(390,'light'),(390,'dark')]: await caso(b,l,t)
        await b.close()
    print('\n'+('TUDO OK' if not falhas else f'{len(falhas)} FALHA(S)'))
asyncio.run(main())
