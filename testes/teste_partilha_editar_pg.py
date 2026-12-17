# Migração 0012 (editar junto) testada num Postgres 16 local, sobre as do Termo Inicial e da Agenda (0001-0012).
# Rodar: Postgres 16 local em /tmp/pgt porta 55432 e o repositório termoinicial em /home/claude/termoinicial.
import subprocess, json, os, sys
PG = ['psql', '-h', '/tmp/pgt', '-p', '55432', '-U', 'postgres', '-v', 'ON_ERROR_STOP=1', '-At', '-q']
DB = 't12'
subprocess.run(PG + ['-c', f'drop database if exists {DB}'], check=True); subprocess.run(PG + ['-c', f'create database {DB}'], check=True)
def sql(q, db=DB):
    r = subprocess.run(PG + ['-d', db], input=q, capture_output=True, text=True)
    if r.returncode: raise Exception([l for l in r.stderr.split('\n') if l.startswith('ERROR')][0] if 'ERROR' in r.stderr else r.stderr)
    return r.stdout.strip()
FALSO = """create extension if not exists pgcrypto;
create schema auth;
create table auth.users (id uuid primary key, email text, raw_user_meta_data jsonb, created_at timestamptz default now());
create function auth.uid() returns uuid language sql stable as $$ select nullif(current_setting('app.usuario', true), '')::uuid $$;
do $$ begin create role authenticated; exception when others then null; end $$; do $$ begin create role anon; exception when others then null; end $$;
grant usage on schema auth to authenticated;
create schema storage;
create table storage.buckets (id text primary key, name text, public boolean, file_size_limit bigint, allowed_mime_types text[]);
create table storage.objects (id uuid primary key default gen_random_uuid(), bucket_id text, name text, owner uuid);
create function storage.foldername(name text) returns text[] language sql immutable as $$ select string_to_array(name, '/') $$;
alter table storage.objects enable row level security;"""
sql(FALSO)
T = '/home/claude/termoinicial/supabase/migrations'; A = '/home/claude/agenda-inicial/supabase'
import re
for f in sorted(os.listdir(T)):
    try: sql(re.sub(r'create extension[^;]+;', '', open(f'{T}/{f}').read(), flags=re.I))
    except Exception as e: pass
for f in sorted(x for x in os.listdir(A) if x.endswith('.sql')):
    try: sql(re.sub(r'create extension[^;]+;', '', open(f'{A}/{f}').read(), flags=re.I)); print('ok', f)
    except Exception as e: print('ERRO', f, e)
ANA, BETO, CARLA, DAVI = ['00000000-0000-0000-0000-00000000000' + c for c in 'abcd']
sql(f"""grant usage on schema public to authenticated, anon;
insert into auth.users (id,email,raw_user_meta_data) values ('{ANA}','ana@x.com','{{"full_name":"Ana"}}'),('{BETO}','beto@x.com','{{"full_name":"Beto"}}'),('{CARLA}','carla@x.com','{{"full_name":"Carla"}}'),('{DAVI}','davi@x.com','{{"full_name":"Davi"}}');""")
def como(u, fn, acao, dados):
    q = f"set app.usuario='{u}'; set role authenticated; select public.{fn}('{acao}', $j${json.dumps(dados)}$j$::jsonb);"
    return json.loads(sql(q))
falhas = 0
def ok(c, m):
    global falhas
    print('  ok' if c else '  FALHOU', m)
    if not c: falhas += 1
def erro(f, m):
    try: f(); ok(False, m)
    except Exception as e: ok(True, m + ' -> ' + str(e)[:90])
amb = como(ANA, 'inicial_amb', 'criar', {'nome': 'Cagece'})['criado']
sql(f"insert into public.inicial_membros (ambiente_id, usuario_id, funcao) values ('{amb}','{BETO}','colaborador'),('{amb}','{CARLA}','coordenador')")
# Ana compartilha uma lista com Beto (pode editar) e Carla (pode ver)
lista = {'nome': 'Provas', 'itens': [{'id': 'i1', 't': 'Procuração', 'd': False, 'n': 0}, {'id': 'i2', 't': 'RG', 'd': False, 'n': 0}]}
r = como(ANA, 'inicial_partilha', 'enviar', {'ambiente': amb, 'para': [BETO], 'tipo': 'lista', 'origem_id': 'L1', 'item': lista, 'perm': 'editar'})
ok(r['enviados'][0]['perm'] == 'editar', 'enviar com perm editar devolve perm')
r = como(ANA, 'inicial_partilha', 'enviar', {'ambiente': amb, 'para': [CARLA], 'tipo': 'lista', 'origem_id': 'L1', 'item': lista})
ok(r['enviados'][0]['perm'] == 'ver', 'sem perm: pode ver')
r = como(ANA, 'inicial_partilha', 'enviar', {'ambiente': amb, 'para': [BETO, CARLA], 'tipo': 'lista', 'origem_id': 'L1', 'item': lista})
ok({x['pessoa']['id']: x['perm'] for x in r['enviados']} == {BETO: 'editar', CARLA: 'ver'}, 'reenvio sem perm mantém a de cada um')
erro(lambda: como(ANA, 'inicial_partilha', 'enviar', {'ambiente': amb, 'para': [BETO], 'tipo': 'lista', 'origem_id': 'L1', 'item': lista, 'perm': 'dono'}), 'perm inventada é barrada')
cxB = como(BETO, 'inicial_partilha', 'caixa', {}); pB = [x for x in cxB['itens'] if x['recebido'] and x['tipo'] == 'lista'][0]
cxC = como(CARLA, 'inicial_partilha', 'caixa', {}); pC = [x for x in cxC['itens'] if x['recebido'] and x['tipo'] == 'lista'][0]
# Carla só vê
erro(lambda: como(CARLA, 'inicial_partilha', 'editar', {'id': pC['id'], 'ops': [{'op': 'set', 'id': 'i1', 'd': True}], 'item': lista}), 'quem só vê não edita')
# Davi, de fora, não edita
erro(lambda: como(DAVI, 'inicial_partilha', 'editar', {'id': pB['id'], 'ops': [{'op': 'set', 'id': 'i1', 'd': True}], 'item': lista}), 'quem não recebeu não edita')
# Beto marca a Procuração
novo = json.loads(json.dumps(lista)); novo['itens'][0]['d'] = True
r = como(BETO, 'inicial_partilha', 'editar', {'id': pB['id'], 'ops': [{'op': 'set', 'id': 'i1', 'd': True}], 'item': novo})
ok(r['editado_por']['id'] == BETO and r['item']['itens'][0]['d'] is True, 'Beto edita: a cópia dele muda')
cxC2 = como(CARLA, 'inicial_partilha', 'caixa', {'desde': cxC['agora']})
x = [y for y in cxC2['itens'] if y['id'] == pC['id']]
ok(bool(x) and x[0]['item']['itens'][0]['d'] is True, 'a cópia da Carla muda na hora')
cxA = como(ANA, 'inicial_partilha', 'caixa', {})
ok(len(cxA['edicoes']) == 1 and cxA['edicoes'][0]['ops'][0]['id'] == 'i1' and cxA['edicoes'][0]['autor']['id'] == BETO, 'a dona recebe a mudança na fila')
ok(all('edicoes' not in como(u, 'inicial_partilha', 'caixa', {}) or not como(u, 'inicial_partilha', 'caixa', {})['edicoes'] for u in (BETO, CARLA)), 'a fila é só da dona')
# avisos agrupados
como(BETO, 'inicial_partilha', 'editar', {'id': pB['id'], 'ops': [{'op': 'txt', 'id': 'i2', 't': 'RG e CPF'}], 'item': novo})
ntA = como(ANA, 'inicial_notif', 'listar', {})['itens']; ed = [n for n in ntA if n['tipo'] == 'editou']
ok(len(ed) == 1 and ed[0]['dados']['vezes'] == 2 and 'Beto editou a lista Provas' in ed[0]['titulo'], 'aviso agrupado para a dona: 1 aviso, 2 mudanças')
ntC = como(CARLA, 'inicial_notif', 'listar', {})['itens']
ok(len([n for n in ntC if n['tipo'] == 'editou']) == 1, 'Carla também é avisada (1 aviso)')
ntB = como(BETO, 'inicial_notif', 'listar', {})['itens']
ok(not [n for n in ntB if n['tipo'] == 'editou'], 'quem editou não se avisa')
r = como(ANA, 'inicial_partilha', 'edicoes_aplicadas', {'ids': [e['id'] for e in como(ANA, 'inicial_partilha', 'caixa', {})['edicoes']]})
ok(como(ANA, 'inicial_partilha', 'caixa', {})['edicoes'] == [], 'depois de juntar, a fila esvazia')
# caderno: uma pessoa por vez
cad = {'nome': 'Notas TAM', 'md': '# TAM\n'}
como(ANA, 'inicial_partilha', 'enviar', {'ambiente': amb, 'para': [BETO, CARLA], 'tipo': 'caderno', 'origem_id': 'C1', 'item': cad, 'perm': 'editar'})
cB = [x for x in como(BETO, 'inicial_partilha', 'caixa', {})['itens'] if x['recebido'] and x['tipo'] == 'caderno'][0]
cC = [x for x in como(CARLA, 'inicial_partilha', 'caixa', {})['itens'] if x['recebido'] and x['tipo'] == 'caderno'][0]
ok(como(BETO, 'inicial_partilha', 'editando', {'id': cB['id']})['ok'] is True, 'Beto pega a vez no caderno')
r = como(CARLA, 'inicial_partilha', 'editando', {'id': cC['id']})
ok(r['ok'] is False and r['por']['id'] == BETO, 'Carla vê que Beto está editando')
r = como(ANA, 'inicial_partilha', 'editando', {'tipo': 'caderno', 'origem_id': 'C1'})
ok(r['ok'] is False, 'a dona também espera a vez')
cxA = como(ANA, 'inicial_partilha', 'caixa', {})
ok(any(x['tipo'] == 'caderno' and x.get('editando') and x['editando']['id'] == BETO for x in cxA['itens']), 'a caixa mostra quem está editando')
erro(lambda: como(CARLA, 'inicial_partilha', 'editar', {'id': cC['id'], 'ops': [{'op': 'md', 'md': 'x'}], 'item': cad}), 'Carla não salva enquanto Beto edita')
r = como(BETO, 'inicial_partilha', 'editar', {'id': cB['id'], 'ops': [{'op': 'md', 'md': '# TAM\nProcuração ok\n'}], 'item': {**cad, 'md': '# TAM\nProcuração ok\n'}})
ok(r['item']['md'].endswith('ok\n'), 'Beto salva o caderno')
como(BETO, 'inicial_partilha', 'soltar', {'id': cB['id']})
ok(como(CARLA, 'inicial_partilha', 'editando', {'id': cC['id']})['ok'] is True, 'depois que Beto solta, Carla pega a vez')
sql(f"update public.inicial_partilhas set editando_ate = now() - interval '1 second' where origem_id = 'C1'")
ok(como(BETO, 'inicial_partilha', 'editando', {'id': cB['id']})['ok'] is True, 'a vez expira sozinha (2 minutos)')
erro(lambda: como(BETO, 'inicial_partilha', 'editando', {'id': pB['id']}), 'lista não tem vez')
# Ana tira o Beto: ele não edita mais
como(ANA, 'inicial_partilha', 'cancelar', {'id': [x for x in como(ANA, 'inicial_partilha', 'caixa', {})['itens'] if not x['recebido'] and x['tipo'] == 'lista' and x['pessoa']['id'] == BETO][0]['id']})
erro(lambda: como(BETO, 'inicial_partilha', 'editar', {'id': pB['id'], 'ops': [{'op': 'set', 'id': 'i1', 'd': False}], 'item': lista}), 'depois de parar de compartilhar, não edita')
# volta a "ver": muda perm
como(ANA, 'inicial_partilha', 'enviar', {'ambiente': amb, 'para': [BETO], 'tipo': 'caderno', 'origem_id': 'C1', 'item': cad, 'perm': 'ver'})
erro(lambda: como(BETO, 'inicial_partilha', 'editando', {'id': cB['id']}), 'mudou para ver: não pega mais a vez')
# arquivo pode ir com editar (permissão no Drive), mas não se edita pela agenda
r = como(ANA, 'inicial_partilha', 'enviar', {'ambiente': amb, 'para': [BETO], 'tipo': 'arquivo', 'origem_id': 'A1', 'item': {'nome': 'x.pdf'}, 'perm': 'editar'})
aB = r['enviados'][0]; ok(aB['perm'] == 'editar', 'arquivo com pode editar')
aBid = [x for x in como(BETO, 'inicial_partilha', 'caixa', {})['itens'] if x['recebido'] and x['tipo'] == 'arquivo'][0]['id']
erro(lambda: como(BETO, 'inicial_partilha', 'editar', {'id': aBid, 'ops': [{'op': 'x'}], 'item': {}}), 'arquivo se edita no Drive, não pela agenda')
erro(lambda: como(ANA, 'inicial_partilha', 'enviar', {'ambiente': amb, 'para': [BETO], 'tipo': 'registro', 'origem_id': 'R1', 'item': {'texto': 'x'}, 'perm': 'editar'}), 'registro para fazer não tem pode editar')
# ações antigas continuam
r = como(ANA, 'inicial_partilha', 'enviar', {'ambiente': amb, 'para': CARLA, 'tipo': 'registro', 'origem_id': 'R2', 'item': {'texto': 'Audiência'}})
ok(r['enviados'][0]['modo'] == 'designado', 'menção continua igual (designado)')
ok(len(como(BETO, 'inicial_partilha', 'pessoas', {})) == 2, 'pessoas continua igual')
# ponte usa a mesma função nova
ok('inicial_partilha_v2' in sql("select prosrc from pg_proc where proname='agendainicial_ponte_partilha'"), 'a ponte passa pela função nova')
# sem acesso direto
erro(lambda: sql(f"set role authenticated; select * from public.inicial_partilha_edicoes"), 'a fila não tem acesso direto')
print('FALHAS: %d' % falhas if falhas else 'TUDO OK'); sys.exit(1 if falhas else 0)
