"""1.52.2: no telefone a agenda não pede mais a pasta (o celular não guarda a autorização e pedia a cada abertura).
Simula um Android cujo navegador tem showDirectoryPicker e uma pasta guardada de antes: nenhum pedido de permissão,
nenhum "Autorizar pasta" e a situação "Salvo neste aparelho". No computador, a pasta continua como antes.
Uso: python3 -m http.server 8765 na raiz do repositório e python3 testes/teste_pasta_celular.py"""
import os, asyncio
from playwright.async_api import async_playwright
URL = os.environ.get('AGENDA_URL', 'http://localhost:8765/index.html')
UA_AND = 'Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Mobile Safari/537.36'
INIT = """localStorage.setItem('agendaInicial.conta','teste');
window.__pedidos = 0;
window.showDirectoryPicker = async () => { window.__pedidos++; throw new DOMException('x', 'AbortError'); };
const _get = IDBObjectStore.prototype.get;
IDBObjectStore.prototype.get = function(k){ if (k === 'root'){ const r = _get.call(this, '__nada__');
  const h = { name: 'Agenda Inicial', kind: 'directory', queryPermission: async () => 'prompt', requestPermission: async () => { window.__pedidos++; return 'prompt'; } };
  Object.defineProperty(r, 'result', { get: () => h }); return r; } return _get.call(this, k); };"""
falhas = []
def ok(c, m):
    print(('OK  ' if c else 'FALHA ') + m)
    if not c: falhas.append(m)
async def roda(b, cel):
    kw = dict(viewport={'width': 390, 'height': 844}, user_agent=UA_AND, is_mobile=True, has_touch=True) if cel else dict(viewport={'width': 1440, 'height': 900})
    c = await b.new_context(**kw); await c.add_init_script(INIT); pg = await c.new_page(); erros = []
    pg.on('pageerror', lambda e: erros.append(str(e)))
    await pg.goto(URL); await pg.wait_for_timeout(900)
    for _ in range(3): await pg.mouse.click(200, 300); await pg.wait_for_timeout(150)
    r = await pg.evaluate("({ st: FS.state, pedidos: window.__pedidos, txt: document.body.innerText })")
    nome = 'celular' if cel else 'computador'
    if cel:
        ok(r['st'] == 'unsupported' and r['pedidos'] == 0, f"{nome}: sem pedido de pasta ({r['st']}, {r['pedidos']} pedidos)")
        ok('Autorizar pasta' not in r['txt'] and 'Autorize a pasta' not in r['txt'], f'{nome}: sem aviso para autorizar a pasta')
        await pg.evaluate("go('arquivos')"); await pg.wait_for_timeout(300)
        ok('Conectar pasta' not in await pg.inner_text('body'), f'{nome}: Arquivos sem botão de pasta')
    else:
        ok(r['st'] == 'prompt' and r['pedidos'] >= 1, f"{nome}: pasta guardada volta no primeiro clique ({r['st']}, {r['pedidos']} pedidos)")
    ok(not erros, f'{nome}: sem erros {erros}')
    await c.close()
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        await roda(b, True); await roda(b, False)
        await b.close()
    print('\n' + ('TUDO CERTO' if not falhas else f'{len(falhas)} FALHA(S)'))
    raise SystemExit(1 if falhas else 0)
asyncio.run(main())
