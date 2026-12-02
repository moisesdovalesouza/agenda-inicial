"""Leitor interno: ODF, RTF, CSV/TSV, e-mail, JSON/XML, SVG, zip, xls antigo e doc/ppt.
Uso: python3 -m http.server 8765 na raiz do repositório e, noutro terminal, python3 testes/teste_leitor.py
Opcional: LEITOR_FX=<pasta> abre também os arquivos reais dessa pasta (feitos no LibreOffice, por exemplo)."""
import os, sys, asyncio, base64, tempfile
from playwright.async_api import async_playwright
SH = os.environ.get('SHOTS', tempfile.gettempdir()) + '/'
URL = os.environ.get('AGENDA_URL', 'http://localhost:8765/index.html')
FX = os.environ.get('LEITOR_FX', '')
INIT = "localStorage.setItem('agendaInicial.conta','teste');"
IPH = 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
falhas = []
def ok(c, m):
    print(('OK  ' if c else 'FALHA ') + m)
    if not c: falhas.append(m)

# Arquivos montados no próprio navegador (o teste não depende de programas instalados).
MONTA = r"""
async (nome) => {
  const enc = new TextEncoder();
  const cp1252 = s => Uint8Array.from([...s].map(c => ({'ã':0xe3,'ç':0xe7,'í':0xed,'é':0xe9,'á':0xe1}[c] || c.charCodeAt(0))));
  const ODT = `<?xml version="1.0" encoding="UTF-8"?><office:document-content xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0" xmlns:style="urn:oasis:names:tc:opendocument:xmlns:style:1.0" xmlns:fo="urn:oasis:names:tc:opendocument:xmlns:xsl-fo-compatible:1.0" xmlns:table="urn:oasis:names:tc:opendocument:xmlns:table:1.0"><office:automatic-styles><style:style style:name="T1" style:family="text"><style:text-properties fo:font-weight="bold"/></style:style></office:automatic-styles><office:body><office:text><text:h text:outline-level="1">Título ODT</text:h><text:p>Texto com <text:span text:style-name="T1">negrito</text:span> e ação.</text:p><text:list><text:list-item><text:p>Item</text:p></text:list-item></text:list><table:table><table:table-row><table:table-cell><text:p>A1</text:p></table:table-cell><table:table-cell><text:p>B1</text:p></table:table-cell></table:table-row></table:table></office:text></office:body></office:document-content>`;
  const ODP = `<?xml version="1.0" encoding="UTF-8"?><office:document-content xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0" xmlns:draw="urn:oasis:names:tc:opendocument:xmlns:drawing:1.0" xmlns:presentation="urn:oasis:names:tc:opendocument:xmlns:presentation:1.0" xmlns:svg="urn:oasis:names:tc:opendocument:xmlns:svg-compatible:1.0"><office:body><office:presentation><draw:page draw:name="p1"><draw:frame presentation:class="title" svg:x="2cm" svg:y="1cm" svg:width="24cm" svg:height="3cm"><draw:text-box><text:p>Slide um</text:p></draw:text-box></draw:frame></draw:page><draw:page draw:name="p2"><draw:frame svg:x="2cm" svg:y="1cm" svg:width="24cm" svg:height="3cm"><draw:text-box><text:p>Slide dois</text:p></draw:text-box></draw:frame></draw:page></office:presentation></office:body></office:document-content>`;
  await lib('jszip');
  const zipDe = async (arqs) => { const z = new JSZip(); for (const [n, c] of Object.entries(arqs)) z.file(n, c); return z.generateAsync({ type: 'uint8array' }); };
  const F = {
    'texto.odt': async () => zipDe({ 'mimetype': 'application/vnd.oasis.opendocument.text', 'content.xml': ODT }),
    'slides.odp': async () => zipDe({ 'mimetype': 'application/vnd.oasis.opendocument.presentation', 'content.xml': ODP }),
    'carta.rtf': async () => enc.encode("{\\rtf1\\ansi\\ansicpg1252{\\fonttbl{\\f0 Arial;}}{\\*\\generator X;}\\pard\\qc{\\b T\\'edtulo RTF}\\par\\pard Linha com {\\i it\\u225?lico} e a\\'e7\\'e3o.\\par}"),
    'dados.csv': async () => cp1252('Nome;Valor\r\nJoão Açaí;1.234,56\r\n"A; B";-2,5\r\n'),
    'dados.tsv': async () => enc.encode('col1\tcol2\n1\t2\n'),
    'mensagem.eml': async () => enc.encode(['From: =?UTF-8?B?Sm/Do28=?= <j@ex.com>', 'To: a@ex.com', 'Subject: =?UTF-8?Q?Reuni=C3=A3o?=', 'Date: Tue, 01 Dec 2026 14:30:00 -0300', 'Content-Type: multipart/mixed; boundary="B"', '', '--B', 'Content-Type: text/html; charset=utf-8', 'Content-Transfer-Encoding: quoted-printable', '', '<p>Ol=C3=A1, <b>pauta</b>.</p><img src=3D"https://exemplo.invalid/a.png"><script>parent.document.title=3D"x"</script>', '--B', 'Content-Type: text/plain; name="pauta.txt"', 'Content-Disposition: attachment; filename="pauta.txt"', 'Content-Transfer-Encoding: base64', '', btoa('Pauta do dia'), '--B--', ''].join('\r\n')),
    'dados.json': async () => enc.encode('{"nome":"Teste","n":[1,2],"ok":true}'),
    'dados.xml': async () => enc.encode('<?xml version="1.0"?><raiz a="1"><item>Olá</item><vazio/></raiz>'),
    'figura.svg': async () => enc.encode('<svg xmlns="http://www.w3.org/2000/svg" width="80" height="40"><rect width="80" height="40" fill="#a87d1e"/></svg>'),
    'pacote.zip': async () => zipDe({ 'pasta/leia.txt': 'Olá zip', 'dados.json': '{"a":1}', 'antigo.doc': 'x' }),
    'planilha.xls': async () => { await lib('xlsx'); const wb = XLSX.utils.book_new(); XLSX.utils.book_append_sheet(wb, XLSX.utils.aoa_to_sheet([['Nome', 'Valor'], ['Ação', 10]]), 'Plan1'); return new Uint8Array(XLSX.write(wb, { bookType: 'biff8', type: 'array' })); },
    'antigo.doc': async () => new Uint8Array([0xD0, 0xCF, 0x11, 0xE0]),
    'antigo.ppt': async () => new Uint8Array([0xD0, 0xCF, 0x11, 0xE0]),
  };
  const b = await F[nome]();
  openViewer([{ name: nome, path: 'arquivos/2026-12/' + nome, file: new File([b], nome) }], 0);
}"""
ESPERA = {
    'texto.odt': ('.odf-pg h1', 'Título ODT'),
    'slides.odp': ('.odp-sl', 'Slide dois'),
    'carta.rtf': ('.odf-pg b', 'Título RTF'),
    'dados.csv': ('.vsheet', 'João Açaí'),
    'dados.tsv': ('.vsheet', 'col2'),
    'mensagem.eml': ('.veml h2', 'Reunião'),
    'dados.json': ('.vtext .ck', '"nome"'),
    'dados.xml': ('.vtext .ck', 'raiz'),
    'figura.svg': ('.vimg img', None),
    'pacote.zip': ('.vzip table', 'leia.txt'),
    'planilha.xls': ('.vsheet', 'Ação'),
    'antigo.doc': ('.vmsg', 'Word 97–2003'),
    'antigo.ppt': ('.vmsg', 'PowerPoint 97–2003'),
}

async def caso(b, largura, tema):
    cel = largura < 600
    ctx = await b.new_context(viewport={'width': largura, 'height': 900 if not cel else 844}, user_agent=IPH if cel else None, color_scheme=tema, has_touch=cel, is_mobile=cel)
    await ctx.add_init_script(INIT)
    p = await ctx.new_page(); erros = []
    await p.route('**/exemplo.invalid/**', lambda r: r.fulfill(status=200, content_type='image/png', body=b''))
    p.on('console', lambda m: erros.append(m.text) if m.type == 'error' else None)
    p.on('pageerror', lambda e: erros.append(str(e)))
    await p.goto(URL); await p.wait_for_timeout(1200)
    tag = f'{largura}-{tema}'
    for nome, (sel, txt) in ESPERA.items():
        await p.evaluate(MONTA, nome); await p.wait_for_timeout(700)
        el = p.locator('#vbody ' + sel).first
        achou = await el.count() > 0
        conteudo = await p.locator('#vbody').inner_text() if achou else ''
        ok(achou and (txt is None or txt in conteudo), f'{tag}: {nome} abre no leitor')
        await p.screenshot(path=SH + f'leitor-{nome}-{tag}.png')
        if nome == 'carta.rtf':
            ok('itálico' in conteudo and 'ação' in conteudo, f'{tag}: RTF com acentos (\\u e \\\'hh)')
        if nome == 'dados.csv':
            ok(await p.locator('#vbody td.n').count() >= 2, f'{tag}: CSV reconhece números brasileiros')
            ok('A; B' in conteudo, f'{tag}: CSV respeita aspas com ;')
        if nome == 'mensagem.eml':
            ok(await p.title() != 'x', f'{tag}: e-mail não roda scripts')
            ok(await p.locator('#vbody [data-act="v-sub"]').count() == 1, f'{tag}: e-mail lista o anexo')
            ok(await p.locator('#vbody [data-act="eml-imgs"]').count() == 1, f'{tag}: botão Mostrar imagens')
            await p.locator('#vbody [data-act="eml-imgs"]').click(); await p.wait_for_timeout(400)
            src = await p.locator('#vbody .eml-html').get_attribute('srcdoc')
            ok('exemplo.invalid' in src and 'img-src data: https:' in src and await p.locator('#vbody [data-act="eml-imgs"]').count() == 0, f'{tag}: Mostrar imagens libera as imagens da internet')
            await p.locator('#vbody [data-act="v-sub"]').first.click(); await p.wait_for_timeout(500)
            ok('Pauta do dia' in await p.locator('#vbody').inner_text(), f'{tag}: anexo abre no leitor')
            ok(await p.locator('#vbar [data-act="v-voltar"]').count() == 1, f'{tag}: botão Voltar aparece')
            await p.locator('#vbar [data-act="v-voltar"]').click(); await p.wait_for_timeout(500)
            ok(await p.locator('#vbody .veml').count() == 1, f'{tag}: Voltar retorna ao e-mail')
        if nome == 'pacote.zip':
            ok(await p.locator('#vbody .vzip tbody tr').count() == 3, f'{tag}: zip lista 3 arquivos')
            await p.locator('#vbody .vzip a[data-act="v-sub"]', has_text='leia.txt').click(); await p.wait_for_timeout(500)
            ok('Olá zip' in await p.locator('#vbody').inner_text(), f'{tag}: arquivo de dentro do zip abre')
            await p.keyboard.press('Escape'); await p.wait_for_timeout(400)
            ok(await p.locator('#vbody .vzip').count() == 1, f'{tag}: Esc volta ao zip')
        if nome == 'antigo.doc':
            prog = await p.locator('#vbody [data-act="o-open"]').count()
            ok(prog == (0 if cel else 1), f'{tag}: doc mostra "Abrir no programa" só no computador')
            ok(await p.locator('#vbody [data-act="v-dl"]').count() == 1, f'{tag}: doc oferece Baixar')
        await p.evaluate('closeViewer()')
    if FX and os.path.isdir(FX):
        for n in sorted(os.listdir(FX)):
            if n.endswith('.html') or n.endswith('.png'): continue
            dados = base64.b64encode(open(os.path.join(FX, n), 'rb').read()).decode()
            await p.evaluate("([n, d]) => { const b = Uint8Array.from(atob(d), c => c.charCodeAt(0)); openViewer([{ name: n, file: new File([b], n) }], 0); }", [n, dados])
            await p.wait_for_timeout(1500)
            t = await p.locator('#vbody').inner_text()
            ok('Não consegui' not in t, f'{tag}: real {n} sem erro')
            await p.screenshot(path=SH + f'real-{n}-{tag}.png')
            await p.evaluate('closeViewer()')
    ok(not erros, f'{tag}: sem erros no console {erros[:3]}')
    await ctx.close()

async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        for largura in (1440, 390):
            for tema in ('light', 'dark'):
                await caso(b, largura, tema)
        await b.close()
    print('\nFALHAS:', len(falhas))
    sys.exit(1 if falhas else 0)
asyncio.run(main())
