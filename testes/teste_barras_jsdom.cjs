// 1.67.2: barras de rolagem discretas. Confere as regras no CSS e que a agenda abre sem erros, no jsdom (que não desenha barras).
// Uso: NODE_PATH=<pasta com jsdom@24>/node_modules node testes/teste_barras_jsdom.cjs (CEL=1 para o celular).
const fs = require('fs'), path = require('path'); const { JSDOM, VirtualConsole } = require('jsdom');
const html = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8').replace(/<script[^>]*src="https?:[^"]*"[^>]*><\/script>/g, '');
const css = html.slice(html.indexOf('<style>'), html.indexOf('</style>'));
const vc = new VirtualConsole(), erros = []; vc.on('jsdomError', e => erros.push(String(e.message || e))); vc.on('error', (...a) => erros.push(a.join(' ')));
const dom = new JSDOM(html, { runScripts: 'dangerously', pretendToBeVisual: true, url: 'http://localhost:8765/index.html', virtualConsole: vc, beforeParse(w){
  w.matchMedia = q => ({ matches: false, media: q, addEventListener(){}, removeEventListener(){}, addListener(){}, removeListener(){} });
  w.IntersectionObserver = w.ResizeObserver = class { observe(){} unobserve(){} disconnect(){} }; w.scrollTo = () => {};
  w.Element.prototype.animate = function(){ return { finished: Promise.resolve(), cancel(){}, finish(){} }; }; w.Element.prototype.scrollIntoView = function(){};
  w.localStorage.setItem('agendaInicial.conta', 'teste');
  if (process.env.CEL) Object.defineProperty(w.navigator, 'userAgent', { value: 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) Mobile/15E148 Safari/604.1' });
} });
const falhas = []; const ok = (c, m) => { console.log((c ? 'OK  ' : 'FALHA ') + m); if (!c) falhas.push(m); };
ok(/:root\{color-scheme:light\}/.test(css) && /html\[data-theme="dark"\]\{color-scheme:dark\}/.test(css) && /html\[data-theme="auto"\]\{color-scheme:dark\}/.test(css), 'color-scheme segue o tema claro, escuro e automático');
ok(/html:not\(\.cel\) \*\{scrollbar-width:thin;scrollbar-color:var\(--border\) transparent\}/.test(css), 'barras finas no cinza das bordas, só no computador');
ok(/::-webkit-scrollbar-button\{display:none/.test(css), 'sem setas nos navegadores antigos');
ok(/\.side \.nav\{scrollbar-gutter:stable;scrollbar-color:transparent transparent\}/.test(css) && /\.side \.nav:hover\{scrollbar-color:var\(--border\)/.test(css), 'menu lateral: barra só com o mouse, espaço reservado');
ok(/html\.side-mini \.side \.nav\{scrollbar-width:none/.test(css), 'menu recolhido sem barra');
ok(/\.chat-filtros\{[^}]*scrollbar-width:none/.test(css), 'quem escondia a barra continua escondendo');
setTimeout(() => {
  const w = dom.window, tag = w.eval('CEL') ? 'cel' : 'pc';
  ok(!!w.document.querySelector('#side, #tabbar') && w.eval("typeof APP_RELEASE") === 'string' && /^1\.\d+\.\d+$/.test(w.eval('APP_RELEASE')), `${tag}: agenda abre (versão ${w.eval('APP_RELEASE')})`);
  const errs = erros.filter(e => !/parse CSS/.test(e)); ok(!errs.length, `${tag}: sem erros (${errs.slice(0, 3).join(' | ')})`);
  console.log(falhas.length ? `${falhas.length} FALHA(S)` : 'TUDO OK'); process.exit(falhas.length ? 1 : 0);
}, 1500);
