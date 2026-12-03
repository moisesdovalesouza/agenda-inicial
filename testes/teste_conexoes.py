import sys, asyncio
from playwright.async_api import async_playwright
import os, tempfile
SH=os.environ.get('SHOTS', tempfile.gettempdir())+'/'
URL=os.environ.get('AGENDA_URL','http://localhost:8765/index.html')  # python3 -m http.server 8765 na raiz do repositório
INIT="localStorage.setItem('agendaInicial.conta','teste');"
IPH='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
falhas=[]
def ok(c,m):
    print(('OK  ' if c else 'FALHA ')+m)
    if not c: falhas.append(m)
async def caso(b, largura, tema):
    cel = largura < 600
    ctx = await b.new_context(viewport={'width':largura,'height':900 if not cel else 844}, user_agent=IPH if cel else None, color_scheme=tema, has_touch=cel, is_mobile=cel)
    await ctx.add_init_script(INIT)
    p = await ctx.new_page(); erros=[]
    p.on('console', lambda m: erros.append(m.text) if m.type=='error' else None)
    p.on('pageerror', lambda e: erros.append(str(e)))
    await p.goto(URL); await p.wait_for_timeout(1200)
    tag=f'{largura}-{tema}'
    # registro e edição (regressão)
    await p.evaluate("go('hoje')"); await p.wait_for_timeout(300)
    await p.evaluate("addEntry({type:'task',text:'Teste de edição',date:today(),time:'',prio:false}); save();")
    await p.wait_for_timeout(400)
    t = p.locator('.entry .txt', has_text='Teste de edição').first
    if not cel:
        await t.dblclick(); await p.wait_for_timeout(300)
        ed = await p.evaluate("document.activeElement && document.activeElement.isContentEditable")
        ok(ed, f'{tag}: duplo clique edita o registro')
        await p.keyboard.press('Escape')
    # configurações
    await p.evaluate("go('config')"); await p.wait_for_timeout(500)
    n = await p.locator('#conexoes .cx').count()
    ok(n >= (5 if cel else 6), f'{tag}: seção Conexões com {n} itens')
    ok(await p.locator('text=Conta e nuvem').count()==0, f'{tag}: seções antigas removidas')
    await p.locator('#conexoes').scroll_into_view_if_needed()
    await p.screenshot(path=SH+f'config-{tag}.png', full_page=False)
    # sincronização (uma conta para anexos, agenda e contatos); sem conta Google a linha fica sem botão
    ok(await p.locator('.cx[data-cx="sinc"] [data-act="cx-abrir"]').count()==0, f'{tag}: sem conta, sincronização sem botão')
    await p.evaluate("CLOUD.user={id:'t',email:'t@x.com'}; NUV.conectadas=[]; render(false)"); await p.wait_for_timeout(300)
    await p.locator('.cx[data-cx="sinc"] [data-act="cx-abrir"]').click(); await p.wait_for_timeout(300)
    ok(await p.locator('.cx[data-cx="sinc"] [data-act="sinc-prov"]').count()==2, f'{tag}: sincronização mostra Google e Microsoft')
    await p.locator('.cx[data-cx="sinc"]').screenshot(path=SH+f'sinc-{tag}.png')
    await p.locator('.cx[data-cx="sinc"] [data-act="cx-abrir"]').click(); await p.wait_for_timeout(300)
    ok(await p.locator('.cx[data-cx="sinc"] [data-act="sinc-prov"]').count()==0, f'{tag}: sincronização fecha')
    ok(await p.locator('.cx[data-cx="gcal"], .cx[data-cx="nuvem"], #g-url').count()==0, f'{tag}: sem o Apps Script nem a nuvem separada')
    await p.evaluate("CLOUD.user=null; NUV.conectadas=null; render(false)"); await p.wait_for_timeout(200)
    # rede
    await p.locator('.cx[data-cx="rede"] [data-act="cx-abrir"]').click(); await p.wait_for_timeout(200)
    ok(await p.locator('#ponteIn').count()==1, f'{tag}: campo da chave aparece')
    # assistente
    await p.locator('[data-act="cx-tudo"]').click(); await p.wait_for_timeout(400)
    ok(await p.locator('#modalbox .cxw').count()==1, f'{tag}: assistente abriu')
    ks = await p.evaluate("ui.cxw.ks"); print('   passos:', ks)
    await p.screenshot(path=SH+f'cxw1-{tag}.png')
    for i in range(len(ks)):
        h = await p.locator('#modalbox .cxw h2').inner_text()
        if ks[i]=='sinc':
            await p.screenshot(path=SH+f'cxw-{ks[i]}-{tag}.png')
        await p.locator('#modalbox [data-act="cxw-proximo"]').last.click(); await p.wait_for_timeout(300)
    ok(await p.evaluate("!ui.cxw && document.getElementById('modal').hidden"), f'{tag}: assistente concluiu e fechou')
    # oferta após o tutorial
    await p.evaluate("delete S.settings.conexoesOferecidas; delete S.settings.cxAparelho; tutorial(5)"); await p.wait_for_timeout(300)
    await p.locator('[data-act="tut-proximo"]').click(); await p.wait_for_timeout(400)
    ok(await p.locator('#modalbox .cxw [data-act="cxw-comecar"]').count()==1, f'{tag}: oferta "Conectar tudo" depois do tutorial')
    await p.screenshot(path=SH+f'oferta-{tag}.png')
    await p.locator('[data-act="cxw-comecar"]').click(); await p.wait_for_timeout(300)
    ok('conexão 1 de' in (await p.locator('#modalbox .cxw .kicker').inner_text()).lower(), f'{tag}: começar leva ao 1º passo')
    await p.locator('[data-act="cxw-fim"]').click(); await p.wait_for_timeout(300)
    await p.evaluate("tutorial(5)"); await p.wait_for_timeout(200)
    await p.locator('[data-act="tut-proximo"]').click(); await p.wait_for_timeout(400)
    ok(await p.locator('#modalbox .cxw').count()==0 or await p.evaluate("document.getElementById('modal').hidden"), f'{tag}: oferta não se repete')
    # aparelho novo de conta já usada: pede só o que depende do aparelho
    await p.evaluate("S.settings.conexoesOferecidas = Date.now(); delete S.settings.cxAparelho; S.google = Object.assign({}, S.google, {enabled:true,url:'https://script.google.com/x/exec',token:'t'}); cxOfertar()"); await p.wait_for_timeout(400)
    ok(await p.locator('#modalbox .cxw h2', has_text='Conectar este aparelho').count()==1, f'{tag}: aparelho novo mostra "Conectar este aparelho"')
    ks = await p.evaluate("ui.cxw.ks"); print('   faltam:', ks)
    ok('gcal' not in ks, f'{tag}: Google Agenda vem sozinha (não é pedida)')
    ok(('pasta' in ks) == await p.evaluate("fsSupported"), f'{tag}: pasta Documentos pedida só onde o navegador grava na pasta')
    await p.screenshot(path=SH+f'aparelho-{tag}.png')
    await p.locator('[data-act="cxw-fim"]').click(); await p.wait_for_timeout(300)
    await p.evaluate("S.google.enabled = false; delete S.settings.cxAparelho; S.settings.openerOn = true; window._r = cxOfertar(); S.settings.openerOn = false"); await p.wait_for_timeout(200)
    ok(await p.evaluate("window._r === false && document.getElementById('modal').hidden") if not cel else True, f'{tag}: aparelho com algo ligado não recebe a oferta')
    ok(await p.evaluate("!cxOfertar()"), f'{tag}: oferta uma vez por aparelho')
    # fechar pelo fundo não reabre
    await p.evaluate("cxwAbrir(0)"); await p.wait_for_timeout(300); await p.evaluate("closeModal()"); await p.wait_for_timeout(300); await p.evaluate("render(false)"); await p.wait_for_timeout(200)
    ok(await p.evaluate("document.getElementById('modal').hidden && !ui.cxw"), f'{tag}: janela fechada não volta ao redesenhar')
    # outras páginas, sem erro
    for v in ['hoje','cal','arquivos','perfil','config']:
        await p.evaluate(f"go('{v}')"); await p.wait_for_timeout(250)
    # O detalhe de um assistente é independente dos totais e do outro assistente.
    await p.evaluate("""async () => {
      const acessos = { chatgpt: false, claude: false };
      window.rpcAssistentes = [];
      CLOUD.user = { id: 'conta-ficticia' };
      CLOUD.via = 'direto';
      CLOUD.sb = { rpc: async (nome, args) => {
        if (nome === 'inicial_ia_elegibilidade') return { data: true };
        if (nome === 'inicial_ia_conexoes') return { data: [] };
        if (args.p_decisao !== 'consultar') window.rpcAssistentes.push([nome, args]);
        if (nome === 'inicial_ia_consentimento_detalhes') {
          if (args.p_decisao !== 'consultar') acessos[args.p_assistente] = args.p_decisao === 'autorizar';
          return { data: { ok: true, autorizado: acessos[args.p_assistente] } };
        }
        return { data: { ok: true, autorizado: true } };
      } };
      await iaCarregar();
    }""")
    chatgpt = p.locator('.cx[data-cx="ia-chatgpt"]')
    claude = p.locator('.cx[data-cx="ia-claude"]')
    autorizar = chatgpt.get_by_role('button', name='Autorizar detalhes')
    revogar = chatgpt.get_by_role('button', name='Revogar detalhes')
    await autorizar.click()
    await revogar.wait_for()
    ok(await claude.get_by_role('button', name='Autorizar detalhes').count() == 1, f'{tag}: detalhes do outro assistente continuam sem autorização')
    await revogar.click()
    await autorizar.wait_for()
    ok(await p.evaluate("""rpcAssistentes.length === 2 && rpcAssistentes.every(([rpc, args]) =>
      rpc === 'inicial_ia_consentimento_detalhes' && args.p_produto === 'agenda' && args.p_assistente === 'chatgpt')"""),
      f'{tag}: conceder e revogar detalhes usa o RPC e o produto corretos')
    ok(await chatgpt.get_by_role('button', name='Revogar acesso').count() == 1, f'{tag}: revogação de detalhes preserva os totais')
    ok(not erros, f'{tag}: sem erros no console {erros[:3]}')
    await ctx.close()
async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        for l in (1440,390):
            for t in ('light','dark'):
                await caso(b,l,t)
        await b.close()
    print('FALHAS:',len(falhas)); sys.exit(1 if falhas else 0)
asyncio.run(main())
