#!/usr/bin/env python3
"""Novidades por versão (versao.json).

Uso:
  python3 ferramentas/versao.py 1.34.0 "Nota 1" "Nota 2"   # nova versão: as notas atuais vão para o histórico
  python3 ferramentas/versao.py --refazer                    # reconstrói o histórico pelo git (uma vez, se bagunçar)

Formato: {"version", "date", "notes": [só as da versão atual], "historico": [{"version","date","notes"}, ...]}
(o histórico começa pela versão atual, mais recente primeiro). Notas em linguagem simples; o que vem antes dos
dois-pontos vira o título na tela de Novidades e o resto aparece em "ver mais".
"""
import datetime, json, subprocess, sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ARQ = RAIZ / 'versao.json'


def ler():
    return json.loads(ARQ.read_text(encoding='utf-8'))


def gravar(v):
    ARQ.write_text(json.dumps(v, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')


def refazer():
    revs = subprocess.run(['git', 'log', '--format=%H', '--reverse', '--', 'versao.json'], cwd=RAIZ, capture_output=True, text=True).stdout.split()
    hist, antes = [], []
    for r in revs:
        try:
            v = json.loads(subprocess.run(['git', 'show', f'{r}:versao.json'], cwd=RAIZ, capture_output=True, text=True).stdout)
        except Exception:
            continue
        notas = v.get('notes', [])
        novas = [n for n in notas if n not in antes]
        if novas:
            if hist and hist[-1]['version'] == v['version']:
                hist[-1]['notes'] = novas + hist[-1]['notes']
            else:
                hist.append({'version': v['version'], 'date': v.get('date', ''), 'notes': novas})
        antes = notas
    hist.reverse()
    v = ler()
    # notas da cópia de trabalho ainda não gravadas no git
    pend = [n for n in v.get('notes', []) if all(n not in h['notes'] for h in hist)]
    if pend:
        if hist and hist[0]['version'] == v['version']:
            hist[0]['notes'] = pend + hist[0]['notes']
        else:
            hist.insert(0, {'version': v['version'], 'date': v.get('date', ''), 'notes': pend})
    v['notes'] = hist[0]['notes'] if hist else v.get('notes', [])
    v['historico'] = hist
    gravar(v)
    print(f"{len(hist)} versões; atual {v['version']} com {len(v['notes'])} nota(s).")


def nova(versao, notas):
    v = ler()
    hist = v.get('historico') or [{'version': v['version'], 'date': v.get('date', ''), 'notes': v.get('notes', [])}]
    hoje = datetime.date.today().isoformat()
    if hist and hist[0]['version'] == versao:
        hist[0]['notes'] = notas + [n for n in hist[0]['notes'] if n not in notas]
    else:
        hist.insert(0, {'version': versao, 'date': hoje, 'notes': notas})
    v.update({'version': versao, 'date': hoje, 'notes': hist[0]['notes'], 'historico': hist})
    gravar(v)
    print(f"versao.json: {versao} com {len(hist[0]['notes'])} nota(s); {len(hist)} versões no histórico.")


if __name__ == '__main__':
    a = sys.argv[1:]
    if a == ['--refazer']:
        refazer()
    elif len(a) >= 2:
        nova(a[0], a[1:])
    else:
        print(__doc__)
        sys.exit(1)
