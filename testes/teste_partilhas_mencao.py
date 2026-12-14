"""Etapa 3, passo 1 (1.50.0): @ com a seção Pessoas e envio do registro mencionado (migração 0007).
A nuvem é falsa: partilhaRpc responde como o banco. Confere: menu com Pessoas (foto, nome, função), peça da pessoa no
texto, envio ao salvar (pedido/designado conforme o banco), sem reenviar o que não mudou, reenvio ao mudar o texto,
ambiente certo, registro rápido e nenhum menu de pessoas sem colegas.
Uso: python3 -m http.server 8765 na raiz e python3 testes/teste_partilhas_mencao.py"""
import os, asyncio, tempfile
from playwright.async_api import async_playwright
URL = os.environ.get('AGENDA_URL', 'http://localhost:8765/index.html')
SH = os.environ.get('SHOTS', tempfile.gettempdir()) + '/'
IPH = 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
JOAO = '11111111-2222-3333-4444-555555555555'; ANA = '66666666-7777-8888-9999-000000000000'; AMB = 'aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee'
falhas = []
def ok(c, m):
    print(('OK  ' if c else 'FALHA ') + m)
    if not c: falhas.append(m)
FAKE = f"""(() => {{
  CLOUD.user = {{ id: 'eu-0000', email: 'moises@x.com' }};
  PES.lista = [
    {{ id: '{JOAO}', nome: 'João Pereira', email: 'joao@x.com', ambientes: [{{ id: '{AMB}', funcao: 'colaborador', designa: true }}] }},
    {{ id: '{ANA}', nome: 'Ana Lima', email: 'ana@x.com', ambientes: [{{ id: '{AMB}', funcao: 'gerente', designa: false }}] }} ];
  window.__chamadas = [];
  partilhaRpc = async (acao, dados) => {{ window.__chamadas.push({{ acao, dados: JSON.parse(JSON.stringify(dados)) }});
    if (acao === 'enviar') return {{ enviados: dados.para.map(id => ({{ modo: id === '{JOAO}' && dados.ambiente ? 'designado' : 'pedido', pessoa: {{ id }} }})) }};
    return []; }};
  cloudSchedule = () => {{}};
}})()"""
async def caso(b, largura, tema):
    cel = largura < 600; tag = f'{"cel" if cel else "pc"}-{tema}'
    ctx = await b.new_context(viewport={'width': largura, 'height': 844 if cel else 900}, user_agent=IPH if cel else None, color_scheme=tema, is_mobile=cel, has_touch=cel)
    await ctx.add_init_script("localStorage.setItem('agendaInicial.conta','teste');")
    pg = await ctx.new_page(); erros = []; pg.on('pageerror', lambda e: erros.append(str(e)))
    await pg.goto(URL); await pg.wait_for_timeout(900)
    # sem colegas: nada de Pessoas
    await pg.evaluate("CLOUD.user = { id: 'eu-0000' }; PES.lista = []")
    ok(await pg.evaluate("fontesMencao('').every(x => x.tipo !== 'pes')"), f'{tag}: sem colegas, o @ não mostra Pessoas')
    await pg.evaluate(FAKE)
    await pg.evaluate("window.R = addEntry({ text: 'Revisar parecer', type: 'task', date: today() }); save(false); render(false)")
    await pg.wait_for_timeout(300)
    t = pg.locator('.entry', has_text='Revisar parecer').locator('.t').first
    await t.dblclick(); await pg.wait_for_timeout(300)
    await pg.keyboard.press('End'); await pg.keyboard.type(' com @jo'); await pg.wait_for_timeout(400)
    ok(await pg.locator('#menc .h', has_text='Pessoas').count() == 1, f'{tag}: seção Pessoas no menu do @')
    det = await pg.locator('#menc .it').first.inner_text()
    ok('João Pereira' in det and 'Colaborador' in det, f'{tag}: pessoa com nome e função ({det!r})')
    await pg.screenshot(path=SH + f'partilha-menc-{tag}.png')
    await pg.keyboard.press('Enter'); await pg.wait_for_timeout(150); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(400)
    ok(await pg.evaluate(f"R.text.includes('](pes:{JOAO})')"), f'{tag}: texto guardado com a citação da pessoa')
    ok(await pg.locator('.entry .ref-pes', has_text='João Pereira').count() >= 1, f'{tag}: peça da pessoa no registro')
    await pg.wait_for_timeout(2000)
    env = await pg.evaluate("window.__chamadas.filter(c => c.acao === 'enviar')")
    ok(len(env) == 1 and env[0]['dados']['para'] == [JOAO] and env[0]['dados']['tipo'] == 'registro' and env[0]['dados']['ambiente'] is None, f'{tag}: enviado ao salvar, da agenda pessoal ({env})')
    ok('com João Pereira' in env[0]['dados']['item']['resumo'] if env else False, f'{tag}: resumo sem marcas')
    ok('Pedido enviado para João' in await pg.inner_text('body'), f'{tag}: aviso de pedido enviado')
    await pg.evaluate("save(false)"); await pg.wait_for_timeout(2000)
    ok(len(await pg.evaluate("window.__chamadas.filter(c => c.acao === 'enviar')")) == 1, f'{tag}: sem reenvio quando nada mudou')
    await pg.evaluate("R.text += ' até sexta'; save(false)"); await pg.wait_for_timeout(2000)
    env = await pg.evaluate("window.__chamadas.filter(c => c.acao === 'enviar')")
    ok(len(env) == 2 and 'até sexta' in env[1]['dados']['item']['texto'], f'{tag}: texto mudou, cópia atualizada')
    # numa agenda de ambiente: o ambiente vai junto
    await pg.evaluate(f"AMB_ATUAL = '{AMB}'; window.D = addEntry({{ text: 'Minuta para @[João Pereira](pes:{JOAO})', type: 'task', date: today() }}); save(false)"); await pg.wait_for_timeout(2000)
    env = await pg.evaluate("window.__chamadas.filter(c => c.acao === 'enviar')")
    ok(env[-1]['dados']['ambiente'] == AMB, f'{tag}: envio leva o ambiente da agenda')
    ok('Designado para João' in await pg.inner_text('body'), f'{tag}: aviso de designado')
    await pg.evaluate("AMB_ATUAL = ''; go('hoje')"); await pg.wait_for_timeout(2500)
    # registro rápido (computador)
    if not cel:
        await pg.click('#qtext'); await pg.keyboard.type('Ligar para @ana'); await pg.wait_for_timeout(300)
        await pg.keyboard.press('Enter'); await pg.wait_for_timeout(100)
        v = await pg.input_value('#qtext'); ok(v == 'Ligar para @Ana Lima ', f'{tag}: registro rápido mostra @Nome ({v!r})')
        await pg.keyboard.press('Enter'); await pg.wait_for_timeout(2200)
        env = await pg.evaluate("window.__chamadas.filter(c => c.acao === 'enviar')")
        ok(env[-1]['dados']['para'] == [ANA], f'{tag}: registro rápido envia para a pessoa')
    await pg.evaluate("render(false)"); await pg.wait_for_timeout(200)
    await pg.screenshot(path=SH + f'partilha-hoje-{tag}.png', full_page=True)
    ok(not erros, f'{tag}: sem erros {erros[:2]}')
    await ctx.close()
async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        for l, t in [(1280, 'light'), (1280, 'dark'), (390, 'light'), (390, 'dark')]: await caso(b, l, t)
        await b.close()
    print('\n' + ('TUDO OK' if not falhas else f'{len(falhas)} FALHA(S)'))
asyncio.run(main())
