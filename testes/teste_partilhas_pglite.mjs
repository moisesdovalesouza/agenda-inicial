// Etapa 3 (menções e compartilhamento): migração 0007 testada no PGlite, sobre as migrações do Termo Inicial.
// Rodar numa pasta com @electric-sql/pglite instalado: NODE_PATH=... node testes/teste_partilhas_pglite.mjs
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
// colaborador menciona Carla → pedido pendente
let r = await como(BETO,'inicial_partilha',['enviar',JSON.stringify({ambiente:amb, para:CARLA, tipo:'registro', origem_id:'r1', item:{texto:'Revisar **contrato**', resumo:'Revisar contrato'}})]);
ok(r.enviados[0].modo==='pedido' && r.enviados[0].estado==='pendente', 'colaborador → pedido pendente');
const idPed = r.enviados[0].id;
// Carla designa para Beto → designado aceito
r = await como(CARLA,'inicial_partilha',['enviar',JSON.stringify({ambiente:amb, para:[BETO, ANA], tipo:'registro', origem_id:'r9', item:{texto:'Levantar dados'}})]);
ok(r.enviados.find(x=>x.pessoa.id===BETO).modo==='designado' && r.enviados.find(x=>x.pessoa.id===ANA).modo==='pedido', 'coordenadora: designa colaborador, pede à proprietária');
await erro(como(DAVI,'inicial_partilha',['enviar',JSON.stringify({para:ANA, tipo:'registro', origem_id:'x', item:{}})]), 'quem não está em ambiente comum não menciona');
await erro(como(BETO,'inicial_partilha',['enviar',JSON.stringify({ambiente:amb, para:DAVI, tipo:'registro', origem_id:'x', item:{}})]), 'não menciona quem está fora do ambiente');
// caixa e notificação
const cx = await como(CARLA,'inicial_partilha',['caixa','{}']);
ok(cx.itens.length===3 && cx.itens.filter(i=>i.recebido).length===1 && cx.itens.some(i=>i.recebido && i.pessoa.nome==='Beto'), 'caixa da Carla: 1 recebido e 2 enviados');
const nt = await como(CARLA,'inicial_notif',['listar','{}']);
ok(nt.itens.some(n=>n.tipo==='mencao' && n.texto==='Revisar contrato'), 'sininho da Carla avisa a menção, texto limpo');
// Beto não responde pelo pedido dele mesmo; Carla aceita
await erro(como(BETO,'inicial_partilha',['responder',JSON.stringify({id:idPed, aceitar:true})]), 'quem enviou não responde');
r = await como(CARLA,'inicial_partilha',['responder',JSON.stringify({id:idPed, aceitar:true})]); ok(r.estado==='aceito','Carla aceita');
r = await como(CARLA,'inicial_partilha',['aplicado',JSON.stringify({id:idPed, item_id:'loc1'})]); ok(r.aplicado_id==='loc1','cópia registrada');
r = await como(CARLA,'inicial_partilha',['concluir',JSON.stringify({id:idPed})]); ok(r.estado==='concluido','Carla conclui');
const ntB = await como(BETO,'inicial_notif',['listar','{}']);
ok(ntB.itens.some(n=>n.tipo==='aceito') && ntB.itens.some(n=>n.tipo==='concluir') && ntB.itens.some(n=>n.tipo==='designacao'), 'Beto avisado: aceito, concluído e designação');
// reenviar atualiza sem novo aviso nem perder o estado
const antes = (await como(CARLA,'inicial_notif',['listar','{}'])).itens.length;
r = await como(BETO,'inicial_partilha',['enviar',JSON.stringify({ambiente:amb, para:CARLA, tipo:'registro', origem_id:'r1', item:{texto:'Revisar contrato v2'}})]);
ok(r.enviados[0].estado==='concluido' && r.enviados[0].item.texto==='Revisar contrato v2', 'reenvio atualiza o texto e mantém o estado');
ok((await como(CARLA,'inicial_notif',['listar','{}'])).itens.length===antes, 'reenvio não repete o aviso');
// arquivo compartilhado
r = await como(BETO,'inicial_partilha',['enviar',JSON.stringify({ambiente:amb, para:ANA, tipo:'arquivo', origem_id:'f1', item:{nome:'Relatório.pdf', nuvem:{prov:'gdrive', url:'https://x'}}})]);
ok(r.enviados[0].modo==='compartilhado' && r.enviados[0].estado==='aceito','arquivo: compartilhado direto');
// cancelar
r = await como(BETO,'inicial_partilha',['cancelar',JSON.stringify({id:r.enviados[0].id})]); ok(r.estado==='cancelado','quem enviou cancela');
await erro(como(DAVI,'inicial_partilha',['cancelar',JSON.stringify({id:idPed})]), 'estranho não mexe');
// acesso direto à tabela bloqueado
await db.exec(`set app.usuario='${ANA}'; set role authenticated;`); try { await db.query('select * from public.inicial_partilhas'); ok(false,'tabela fechada'); } catch(e){ ok(true,'tabela fechada para acesso direto'); } await db.exec('reset role;');
// ponte
const ch = await db.query(`select proname from pg_proc where proname='agendainicial_ponte_partilha'`); ok(ch.rows.length===1,'função da ponte existe');
console.log(falhas ? `FALHAS: ${falhas}` : 'TUDO OK');
