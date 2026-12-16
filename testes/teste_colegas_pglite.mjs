// Etapa 4, passo 1: migração 0009 (inicial_colegas e agendainicial_ponte_colegas) no PGlite, sobre as migrações do Termo.
// Rodar numa pasta com @electric-sql/pglite instalado: NODE_PATH=... node testes/teste_colegas_pglite.mjs
import { PGlite } from "@electric-sql/pglite";
import { readdirSync, readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
const FALSO = `
create schema auth;
create table auth.users (id uuid primary key, email text, raw_user_meta_data jsonb, created_at timestamptz default now());
create function auth.uid() returns uuid language sql stable as $$ select nullif(current_setting('app.usuario', true), '')::uuid $$;
create role authenticated; create role anon; grant usage on schema auth to authenticated;
create function gen_random_bytes(n int) returns bytea language sql volatile as $$ select decode(substr(repeat(md5(random()::text), 4), 1, n * 2), 'hex') $$;
create function digest(t text, a text) returns bytea language sql immutable as $$ select decode(md5(t), 'hex') $$;
create schema storage;
create table storage.buckets (id text primary key, name text, public boolean, file_size_limit bigint, allowed_mime_types text[]);
create table storage.objects (id uuid primary key default gen_random_uuid(), bucket_id text, name text, owner uuid);
create function storage.foldername(name text) returns text[] language sql immutable as $$ select string_to_array(name, '/') $$;
alter table storage.objects enable row level security;`;
const db = new PGlite(); await db.exec(FALSO);
const A = fileURLToPath(new URL('../supabase', import.meta.url));
const T = process.env.TERMO_MIGRACOES || fileURLToPath(new URL('../../termoinicial/supabase/migrations', import.meta.url));
for (const f of readdirSync(T).sort()) { try { await db.exec(readFileSync(T+'/'+f,'utf8').replace(/create extension[^;]+;/gi,'')); } catch(e){ console.log('termo', f, e.message); } }
let erroMig = false;
for (const f of readdirSync(A).filter(x=>x.endsWith('.sql')).sort()) { try { await db.exec(readFileSync(A+'/'+f,'utf8').replace(/create extension[^;]+;/gi,'')); console.log('ok', f); } catch(e){ console.log('ERRO', f, e.message); if (f.startsWith('0009')) erroMig = true; } }
const ANA='00000000-0000-0000-0000-00000000000a', BETO='00000000-0000-0000-0000-00000000000b', CARLA='00000000-0000-0000-0000-00000000000c', DAVI='00000000-0000-0000-0000-00000000000d', EVA='00000000-0000-0000-0000-00000000000e';
const ESC='10000000-0000-0000-0000-000000000001', AMB='20000000-0000-0000-0000-000000000001';
await db.exec(`grant usage on schema public to authenticated, anon; set session_replication_role = replica;
insert into auth.users (id,email,raw_user_meta_data) values ('${ANA}','ana@x.com','{"full_name":"Ana"}'),('${BETO}','beto@x.com','{"full_name":"Beto"}'),('${CARLA}','carla@x.com','{"full_name":"Carla"}'),('${DAVI}','davi@x.com','{"full_name":"Davi"}'),('${EVA}','eva@x.com','{"full_name":"Eva"}');
insert into public.escritorios (id, nome, criado_por) values ('${ESC}', 'Moisés do Vale Advogado', '${ANA}');
insert into public.membros (escritorio_id, usuario_id, funcao, ativo) values ('${ESC}','${ANA}','dono',true),('${ESC}','${BETO}','advogado',true),('${ESC}','${EVA}','advogado',false);
insert into public.inicial_ambientes (id, nome, criado_por) values ('${AMB}', 'Cagece', '${ANA}');
insert into public.inicial_membros (ambiente_id, usuario_id, funcao) values ('${AMB}','${ANA}','proprietario'),('${AMB}','${BETO}','colaborador'),('${AMB}','${CARLA}','colaborador');
insert into public.agendainicial_chaves (usuario, resumo, nome) values ('${ANA}', encode(sha256(convert_to('${'k'.repeat(48)}', 'UTF8')), 'hex'), 'Trabalho'); set session_replication_role = origin;`);
let falhas = 0; const ok = (c, m) => { console.log(c ? '  ok' : '  FALHOU', m); if (!c) falhas++; };
ok(!erroMig, '0009 aplica sem erro');
async function como(u, sql, args = []){ await db.exec(u ? `set app.usuario='${u}'; set role authenticated;` : `reset app.usuario; set role anon;`); try { return (await db.query(sql, args)).rows[0].r; } finally { await db.exec('reset role;'); } }
const a = await como(ANA, 'select public.inicial_colegas() r');
ok(a.eu.email === 'ana@x.com' && a.eu.membro === true, 'Ana: eu com e-mail e membro');
const nomes = a.colegas.map(c => c.nome);
ok(JSON.stringify(nomes) === JSON.stringify(['Beto', 'Carla']), 'Ana: colegas Beto e Carla, sem Eva (inativa) e sem Davi');
const beto = a.colegas.find(c => c.nome === 'Beto');
ok(beto.lugares.length === 2 && beto.lugares.some(l => l.nome === 'Cagece') && beto.lugares.some(l => l.nome === 'Moisés do Vale Advogado'), 'Beto com as duas tags (escritório e ambiente)');
ok(a.colegas.find(c => c.nome === 'Carla').lugares.length === 1 && beto.email === 'beto@x.com', 'Carla só Cagece; e-mail vem junto');
const d = await como(DAVI, 'select public.inicial_colegas() r');
ok(d.eu.membro === false && d.colegas.length === 0, 'Davi (fora de tudo): não é membro, sem colegas');
const p = await como(null, `select public.agendainicial_ponte_colegas($1) r`, ['k'.repeat(48)]);
ok(p.eu.email === 'ana@x.com' && p.colegas.length === 2, 'ponte: a chave do aparelho devolve a Ana e os colegas');
try { await como(null, `select public.agendainicial_ponte_colegas($1) r`, ['x'.repeat(48)]); ok(false, 'chave errada recusa'); } catch(e){ ok(/chave inválida/.test(e.message), 'chave errada recusa → ' + e.message); }
try { await como(null, 'select public.inicial_colegas() r'); ok(false, 'anon sem acesso a inicial_colegas'); } catch(e){ ok(true, 'anon sem acesso a inicial_colegas → ' + e.message); }
try { await como(ANA, `select public.inicial_colegas_de('${BETO}') r`); ok(false, 'função interna fechada'); } catch(e){ ok(true, 'função interna fechada → ' + e.message); }
console.log(falhas ? `\n${falhas} FALHA(S)` : '\nTUDO OK'); process.exit(falhas ? 1 : 0);
