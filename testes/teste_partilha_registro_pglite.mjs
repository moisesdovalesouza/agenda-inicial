// 1.62.0: migração 0011 (registro principal compartilhado só para ver) testada no PGlite, sobre as do Termo Inicial.
// Rodar numa pasta com @electric-sql/pglite instalado: NODE_PATH=... node testes/teste_partilha_registro_pglite.mjs
// (TERMO_MIGRACOES aponta para termoinicial/supabase/migrations; padrão: repositório vizinho).
import { PGlite } from "@electric-sql/pglite";
import { readdirSync, readFileSync } from "node:fs";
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
import { fileURLToPath } from "node:url";
const A = fileURLToPath(new URL('../supabase', import.meta.url));
const T = process.env.TERMO_MIGRACOES || fileURLToPath(new URL('../../termoinicial/supabase/migrations', import.meta.url));
for (const f of readdirSync(T).sort()) { try { await db.exec(readFileSync(T+'/'+f,'utf8').replace(/create extension[^;]+;/gi,'')); } catch(e){ console.log('termo', f, e.message); } }
for (const f of readdirSync(A).filter(x=>x.endsWith('.sql')).sort()) { try { await db.exec(readFileSync(A+'/'+f,'utf8').replace(/create extension[^;]+;/gi,'')); console.log('ok', f); } catch(e){ console.log('ERRO', f, e.message); } }
const ANA='00000000-0000-0000-0000-00000000000a', BETO='00000000-0000-0000-0000-00000000000b', CARLA='00000000-0000-0000-0000-00000000000c', DAVI='00000000-0000-0000-0000-00000000000d';
await db.exec(`grant usage on schema public to authenticated, anon;
insert into auth.users (id,email,raw_user_meta_data) values ('${ANA}','ana@x.com','{"full_name":"Ana"}'),('${BETO}','beto@x.com','{"full_name":"Beto"}'),('${CARLA}','carla@x.com','{"full_name":"Carla"}'),('${DAVI}','davi@x.com','{"full_name":"Davi"}');`);
async function como(u, fn, args){ await db.exec(`set app.usuario='${u}'; set role authenticated;`); try { const r = await db.query(`select public.${fn}($1, $2::jsonb) r`, args); return r.rows[0].r; } finally { await db.exec('reset role;'); } }
let falhas=0; const ok=(c,m)=>{ console.log(c?'  ok':'  FALHOU', m); if(!c) falhas++; };
async function erro(p, m){ try { await p; ok(false, m); } catch(e){ ok(true, m+' → '+e.message); } }
// Ana cria ambiente; Beto colaborador, Carla coordenadora; Davi fora
const est = await como(ANA,'inicial_amb',['criar', JSON.stringify({nome:'Cagece'})]); const amb = est.criado;
await db.exec(`insert into public.inicial_membros (ambiente_id, usuario_id, funcao) values ('${amb}','${BETO}','colaborador'),('${amb}','${CARLA}','coordenador')`);
const pes = await como(BETO,'inicial_partilha',['pessoas','{}']);
ok(pes.length===2 && pes.every(p=>p.ambientes[0].designa===false), 'colaborador vê 2 colegas e não designa');
const pesC = await como(CARLA,'inicial_partilha',['pessoas',JSON.stringify({ambiente:amb})]);
ok(pesC.find(p=>p.id===BETO).ambientes[0].designa===true && pesC.find(p=>p.id===ANA).ambientes[0].designa===false, 'coordenadora designa colaborador, não proprietária');
// Beto (colaborador) compartilha um registro só para ver com Carla e Ana
let r = await como(BETO,'inicial_partilha',['enviar',JSON.stringify({ambiente:amb, para:[CARLA,ANA], tipo:'registro_leitura', origem_id:'r9', item:{nome:'Audiência TAM', texto:'Audiência TAM', subitens:[{t:'Levar procuração',tipo:'task',st:'open',n:0}]}})]);
ok(r.enviados.length===2 && r.enviados.every(x=>x.modo==='compartilhado' && x.estado==='aceito' && x.tipo==='registro_leitura'), 'só para ver: compartilhado e aceito para as duas');
const cxC = await como(CARLA,'inicial_partilha',['caixa','{}']);
ok(cxC.itens.some(x=>x.recebido && x.tipo==='registro_leitura' && x.item.subitens.length===1), 'Carla recebe com o subitem');
const ntC = await como(CARLA,'inicial_notif',['listar','{}']);
ok(ntC.itens.some(n=>/Beto compartilhou um registro com você/.test(n.titulo||'')), 'aviso: compartilhou um registro com você');
const nAntes = ntC.itens.length;
r = await como(BETO,'inicial_partilha',['enviar',JSON.stringify({ambiente:amb, para:[CARLA], tipo:'registro_leitura', origem_id:'r9', item:{nome:'Audiência TAM', subitens:[]}})]);
ok(r.enviados[0].estado==='aceito' && (await como(CARLA,'inicial_notif',['listar','{}'])).itens.length===nAntes, 'reenvio atualiza sem novo aviso');
await erro(como(CARLA,'inicial_partilha',['concluir',JSON.stringify({id:r.enviados[0].id})]), 'só para ver não se conclui');
// o mesmo registro para fazer (tipo registro) convive com o só para ver
r = await como(BETO,'inicial_partilha',['enviar',JSON.stringify({ambiente:amb, para:CARLA, tipo:'registro', origem_id:'r9', item:{texto:'Audiência TAM'}})]);
ok(r.enviados[0].modo==='pedido' && r.enviados[0].estado==='pendente', 'para fazer: continua pedido');
// fora do ambiente não recebe
await erro(como(BETO,'inicial_partilha',['enviar',JSON.stringify({ambiente:amb, para:DAVI, tipo:'registro_leitura', origem_id:'r9', item:{nome:'x'}})]), 'quem não é do ambiente não recebe');
// Carla tira da lista dela
const idC = cxC.itens.find(x=>x.tipo==='registro_leitura').id;
r = await como(CARLA,'inicial_partilha',['cancelar',JSON.stringify({id:idC})]); ok(r.estado==='recusado', 'quem recebeu tira da lista');
// tipo desconhecido continua barrado, inclusive direto na tabela
await erro(como(BETO,'inicial_partilha',['enviar',JSON.stringify({ambiente:amb, para:CARLA, tipo:'outro', origem_id:'z', item:{}})]), 'tipo inventado é barrado');
await erro(db.exec(`insert into public.inicial_partilhas (de_id, para_id, tipo, modo, origem_id, item, estado) values ('${BETO}','${CARLA}','outro','compartilhado','z','{}','aceito')`), 'a tabela também barra tipo inventado');
console.log(falhas ? `FALHAS: ${falhas}` : 'TUDO OK');
process.exit(falhas ? 1 : 0);
