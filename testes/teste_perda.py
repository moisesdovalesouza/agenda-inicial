"""Proteção contra perda de registros (1.39.0).
Simula a nuvem (cliente falso do Supabase) e os casos que apagavam registros sem a pessoa pedir:
outra aba ou janela gravando uma agenda mais antiga, e a pasta trocando a agenda inteira.
Uso: python3 -m http.server 8765 na raiz do repositório e python3 testes/teste_perda.py"""
import os, asyncio
from playwright.async_api import async_playwright
URL = os.environ.get('AGENDA_URL', 'http://localhost:8765/index.html')
falhas = []
def ok(c, m):
    print(('OK  ' if c else 'FALHA ') + m)
    if not c: falhas.append(m)
MONTA = """(() => {
  window.__nuvem = new Map(); window.__up = [];
  const q = { select(){ return this; }, gt(){ return this; }, order(){ return this; }, limit(){ return this; },
    upsert(rows){ for (const r of rows){ window.__up.push(r); window.__nuvem.set(r.tipo + ':' + r.id, Object.assign({}, r, { atualizado: new Date(Date.now() + window.__up.length).toISOString() })); } return Promise.resolve({ error: null }); },
    then(res){ return Promise.resolve({ data: [...window.__nuvem.values()].sort((a, b) => a.atualizado.localeCompare(b.atualizado)), error: null }).then(res); } };
  CLOUD.sb = { from(){ return Object.create(q); } }; CLOUD.via = 'direto';
  CLOUD.user = { id: 'u-teste', email: 'teste@exemplo.com' }; SYNC.user = 'u-teste';
  const t = today();
  const a = addEntry({ type: 'event', text: 'Audiência migrada', date: addDays(t, 3), time: '10:00' });
  const b = addEntry({ type: 'task', text: 'Tarefa que fica', date: t });
  save(false); window.__ids = { a: a.id, b: b.id };
})()"""
async def main():
    async with async_playwright() as pw:
        br = await pw.chromium.launch()
        ctx = await br.new_context(viewport={'width': 1280, 'height': 800})
        await ctx.add_init_script("localStorage.setItem('agendaInicial.conta','teste');")
        pg = await ctx.new_page(); erros = []
        pg.on('pageerror', lambda e: erros.append(str(e)))
        await pg.goto(URL); await pg.wait_for_timeout(900)
        await pg.evaluate(MONTA); await pg.evaluate("cloudSync(true)"); await pg.wait_for_timeout(500)
        ok(await pg.evaluate("window.__nuvem.has('registro:' + __ids.a)"), 'registro enviado à nuvem')
        # 1. outra aba grava uma agenda antiga (sem o registro A)
        await pg.evaluate("""(() => { const velho = JSON.parse(JSON.stringify(S)); velho.entries = velho.entries.filter(e => e.id !== __ids.a);
          window.dispatchEvent(new StorageEvent('storage', { key: lsKey(), newValue: JSON.stringify(velho) })); })()""")
        ok(await pg.evaluate("!S.entries.some(e => e.id === __ids.a)"), 'a outra aba trocou a agenda (registro A some daqui)')
        await pg.evaluate("window.__up = []; cloudSync()"); await pg.wait_for_timeout(2500)
        ok(not await pg.evaluate("window.__up.some(r => r.excluido)"), 'nada é apagado na nuvem por causa da troca')
        ok(await pg.evaluate("S.entries.some(e => e.id === __ids.a)"), 'o registro A volta da nuvem sozinho')
        # 2. a pasta (outro computador) troca a agenda inteira: com a nuvem ligada, a pasta não manda
        await pg.evaluate("""(() => { const velho = JSON.parse(JSON.stringify(S)); velho.entries = velho.entries.filter(e => e.id !== __ids.a); velho.updatedAt = Date.now() + 99999;
          FS.state = 'granted'; FS.lastWrite = 0; FS.root = { getDirectoryHandle: async () => ({ getFileHandle: async () => ({ getFile: async () => ({ lastModified: Date.now() + 5000, text: async () => JSON.stringify(velho) }) }) }) };
          return checkDiskChanged(); })()""")
        ok(await pg.evaluate("S.entries.some(e => e.id === __ids.a)"), 'com a nuvem ligada, a cópia da pasta não substitui a agenda')
        await pg.evaluate("FS.state = 'none'; FS.root = null")
        # 3. exclusão pedida pela pessoa continua indo para a nuvem, e vai para a Lixeira
        await pg.evaluate("deleteEntry(byId(__ids.b)); save(false); window.__up = []; cloudSync()"); await pg.wait_for_timeout(800)
        ok(await pg.evaluate("window.__up.some(r => r.excluido && r.id === __ids.b)"), 'exclusão feita pela pessoa vai para a nuvem')
        ok(await pg.evaluate("lixoLer().some(x => x.key === 'registro:' + __ids.b)"), 'o registro apagado fica na Lixeira')
        # 4. recuperar
        await pg.evaluate("ACT['recup']()"); await pg.wait_for_timeout(500)
        ok(await pg.locator('.recup .recrow', has_text='Tarefa que fica').count() == 1, 'Recuperar mostra o registro apagado')
        await pg.screenshot(path='/tmp/shots/recup.png')
        await pg.locator('[data-act="recup-ok"]').click(); await pg.wait_for_timeout(300)
        await pg.evaluate("window.__up = []; cloudSync()"); await pg.wait_for_timeout(800)
        ok(await pg.evaluate("S.entries.some(e => e.id === __ids.b)"), 'registro recuperado volta à agenda')
        ok(await pg.evaluate("window.__up.some(r => !r.excluido && r.id === __ids.b)"), 'e volta para a nuvem (outros aparelhos)')
        ok(not erros, f'sem erros de página {erros[:2]}')
        await br.close()
    print('\n' + ('TUDO OK' if not falhas else f'{len(falhas)} FALHA(S)'))
asyncio.run(main())
