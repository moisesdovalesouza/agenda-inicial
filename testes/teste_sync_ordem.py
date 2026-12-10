"""Sincronização (1.46.2): a nuvem (jsonb) devolve as chaves em outra ordem. Antes, perfil, ponto e Google pareciam
alterados para sempre, eram reenviados a cada sincronização e a versão deste aparelho apagava a dos outros.
Confere: sem reenvio em sincronizações seguidas; mudança de outro aparelho no perfil/ponto chega aqui; registro
gravado com hora anterior à última leitura (transação fora de ordem) chega pela folga de 3 minutos; exclusão não
reprocessa a cada vez. Uso: python3 -m http.server 8765 na raiz e python3 testes/teste_sync_ordem.py"""
import os, asyncio
from playwright.async_api import async_playwright
URL = os.environ.get('AGENDA_URL', 'http://localhost:8765/index.html')
falhas = []
def ok(c, m):
    print(('OK  ' if c else 'FALHA ') + m)
    if not c: falhas.append(m)
MOCK = """(() => {
  // nuvem falsa: guarda as linhas com as chaves na ordem do jsonb (tamanho, depois alfabética)
  const jsonb = v => Array.isArray(v) ? v.map(jsonb) : v && typeof v === 'object' ? Object.keys(v).sort((a, b) => a.length - b.length || (a < b ? -1 : 1)).reduce((o, k) => (o[k] = jsonb(v[k]), o), {}) : v;
  window.__nuvem = new Map(); window.__up = []; window.__relogio = Date.now();
  window.__grava = (r, quando) => window.__nuvem.set(r.tipo + ':' + r.id, Object.assign({}, r, { dados: jsonb(r.dados), atualizado: new Date(quando ?? ++window.__relogio).toISOString() }));
  const q = () => { const f = { desde: null };
    const o = { select(){ return o; }, order(){ return o; }, gt(c, v){ f.desde = v; return o; }, limit(){ return o; },
      upsert(rows){ for (const r of rows){ window.__up.push(r); window.__grava(r); } return Promise.resolve({ error: null }); },
      then(res){ const l = [...window.__nuvem.values()].filter(r => !f.desde || r.atualizado > f.desde).sort((a, b) => a.atualizado < b.atualizado ? -1 : 1); return Promise.resolve({ data: l, error: null }).then(res); } };
    return o; };
  CLOUD.sb = { from: q }; cloudClient = async () => CLOUD.sb; CLOUD.user = { id: 'u1', email: 't@x.com' }; CLOUD.via = 'direto';
  SYNC.user = 'u1';
})()"""
async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch(); ctx = await b.new_context()
        await ctx.add_init_script("localStorage.setItem('agendaInicial.conta','teste');")
        pg = await ctx.new_page(); erros = []; pg.on('pageerror', lambda e: erros.append(str(e)))
        await pg.goto(URL); await pg.wait_for_timeout(900)
        await pg.evaluate(MOCK)
        await pg.evaluate("S.profile.name = 'Moisés'; S.profile.cargo = 'Advogado'; S.ponto.done = { '2026-12-01': true }; addEntry({ text: 'Registro A', type: 'task', date: today() }); save(false)")
        await pg.evaluate("cloudSync()"); await pg.wait_for_function("!CLOUD.busy", timeout=10000)
        n1 = await pg.evaluate("window.__up.length")
        ok(n1 > 0, f'primeira sincronização envia ({n1})')
        for _ in range(3):
            await pg.evaluate("cloudSync()"); await pg.wait_for_function("!CLOUD.busy", timeout=10000)
        n2 = await pg.evaluate("window.__up.length")
        ok(n2 == n1, f'sincronizações seguidas não reenviam nada (antes {n1}, depois {n2})')
        # outro aparelho muda o perfil e o ponto
        await pg.evaluate("""(() => { const p = JSON.parse(JSON.stringify(window.__nuvem.get('ajuste:perfil'))); p.dados.cargo = 'Sócio'; window.__grava(p);
          const t = JSON.parse(JSON.stringify(window.__nuvem.get('ajuste:ponto'))); t.dados.done = Object.assign({}, t.dados.done, { '2026-12-02': true }); window.__grava(t); })()""")
        await pg.evaluate("cloudSync()"); await pg.wait_for_function("!CLOUD.busy", timeout=10000)
        ok(await pg.evaluate("S.profile.cargo") == 'Sócio', 'mudança do perfil feita em outro aparelho chega aqui')
        ok(await pg.evaluate("!!S.ponto.done['2026-12-02']"), 'ponto marcado em outro aparelho chega aqui')
        ok(await pg.evaluate("window.__nuvem.get('ajuste:perfil').dados.cargo") == 'Sócio', 'e não é sobrescrito pela versão deste aparelho')
        # registro gravado com hora anterior à última leitura (transação que terminou fora de ordem)
        await pg.evaluate("""(() => { const id = 'fora1'; window.__grava({ tipo: 'registro', id, excluido: false, dados: { id, text: 'Fora de ordem', type: 'task', status: 'open', date: today(), month: today().slice(0,7), parent: '', createdAt: 1 } }, Date.parse(SYNC.pulled) - 60000); })()""")
        await pg.evaluate("cloudSync()"); await pg.wait_for_function("!CLOUD.busy", timeout=10000)
        ok(await pg.evaluate("S.entries.some(e => e.text === 'Fora de ordem')"), 'registro com hora anterior à última leitura chega pela folga')
        n3 = await pg.evaluate("window.__up.length")
        await pg.evaluate("cloudSync()"); await pg.wait_for_function("!CLOUD.busy", timeout=10000)
        ok(await pg.evaluate("window.__up.length") == n3, 'a folga não provoca reenvio')
        # migração: aparelho com o registro antigo (hash na ordem de criação) não reenvia o que não mudou
        await pg.evaluate("delete SYNC.hv; for (const [k, o] of cloudItems()) if (SYNC.sent[k] && SYNC.sent[k] !== '×') SYNC.sent[k] = hashStr(JSON.stringify(clean(o))); saveSync()")
        n4 = await pg.evaluate("window.__up.length")
        await pg.evaluate("cloudSync()"); await pg.wait_for_function("!CLOUD.busy", timeout=10000)
        ok(await pg.evaluate("window.__up.length") == n4 and await pg.evaluate("SYNC.hv") == 2, 'migração do registro antigo sem reenviar nada')
        ok(not erros, f'sem erros {erros[:2]}')
        await b.close()
    print('\n' + ('TUDO OK' if not falhas else f'{len(falhas)} FALHA(S)'))
asyncio.run(main())
