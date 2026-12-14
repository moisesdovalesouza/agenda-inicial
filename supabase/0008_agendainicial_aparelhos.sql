-- Agenda Inicial · aparelhos conectados por código (substitui a chave única da ponte).
-- Antes: uma chave só por pessoa; gerar outra derrubava o computador do trabalho (só valia a última).
-- Agora: cada aparelho tem a sua chave. Num aparelho já conectado gera-se um código curto (vale 15 minutos, uso único);
-- no aparelho novo (ex.: computador da rede da Cagece, sem login do Google) digita-se o código e pronto.
-- Funciona pela ponte do Google (função agendainicial_ponte_parear, que a ponte já repassa) e direto.

-- 1. Várias chaves por pessoa, com nome do aparelho e último uso.
alter table public.agendainicial_chaves drop constraint if exists agendainicial_chaves_pkey;
alter table public.agendainicial_chaves add column if not exists id uuid not null default gen_random_uuid();
alter table public.agendainicial_chaves add primary key (id);
alter table public.agendainicial_chaves alter column usuario set not null;
alter table public.agendainicial_chaves add column if not exists nome text not null default 'Aparelho';
alter table public.agendainicial_chaves add column if not exists uso timestamptz;
update public.agendainicial_chaves set nome = 'Chave da rede do trabalho' where nome = 'Aparelho';
create index if not exists agendainicial_chaves_usuario on public.agendainicial_chaves (usuario);

-- 2. Códigos de conexão (só o resumo fica guardado).
create table if not exists public.agendainicial_pareamentos (
  resumo text primary key,
  usuario uuid not null references auth.users (id) on delete cascade,
  expira timestamptz not null default now() + interval '15 minutes'
);
alter table public.agendainicial_pareamentos enable row level security;
revoke all on public.agendainicial_pareamentos from anon, authenticated;

-- "Gerar chave" (modo antigo) passa a acrescentar uma chave, sem derrubar as outras.
create or replace function public.agendainicial_definir_chave(p_chave text)
returns void language plpgsql security definer set search_path = '' as $fn$
begin
  if auth.uid() is null then raise exception 'precisa estar logado'; end if;
  if p_chave is null or length(p_chave) < 40 then raise exception 'chave curta demais'; end if;
  insert into public.agendainicial_chaves (usuario, resumo, nome)
  values (auth.uid(), encode(sha256(convert_to(p_chave, 'UTF8')), 'hex'), 'Chave gerada')
  on conflict (resumo) do nothing;
end $fn$;

-- Cria um código de conexão (aparelho já conectado com a conta Google).
create or replace function public.agendainicial_codigo(p_codigo text)
returns timestamptz language plpgsql security definer set search_path = '' as $fn$
declare e timestamptz := now() + interval '15 minutes';
begin
  if auth.uid() is null then raise exception 'precisa estar logado'; end if;
  if p_codigo is null or length(p_codigo) < 8 then raise exception 'código curto demais'; end if;
  delete from public.agendainicial_pareamentos where usuario = auth.uid() or expira < now();
  insert into public.agendainicial_pareamentos (resumo, usuario, expira)
  values (encode(sha256(convert_to(upper(p_codigo), 'UTF8')), 'hex'), auth.uid(), e);
  return e;
end $fn$;

-- Troca o código por uma chave deste aparelho (gerada no próprio aparelho; aqui fica só o resumo).
-- p_chave é o código (a ponte sempre manda o que recebe em "chave"); p_nova é a chave nova do aparelho.
create or replace function public.agendainicial_ponte_parear(p_chave text, p_nova text, p_nome text default 'Aparelho')
returns jsonb language plpgsql security definer set search_path = '' as $fn$
declare u uuid; r text := encode(sha256(convert_to(upper(coalesce(p_chave, '')), 'UTF8')), 'hex');
begin
  if p_nova is null or length(p_nova) < 40 then raise exception 'chave do aparelho curta demais'; end if;
  delete from public.agendainicial_pareamentos where resumo = r and expira >= now() returning usuario into u;
  if u is null then raise exception 'código inválido ou vencido'; end if;
  insert into public.agendainicial_chaves (usuario, resumo, nome)
  values (u, encode(sha256(convert_to(p_nova, 'UTF8')), 'hex'), left(coalesce(nullif(trim(p_nome), ''), 'Aparelho'), 60));
  return jsonb_build_object('usuario', u);
end $fn$;

-- Lista e remove aparelhos (aparelho conectado com a conta Google).
create or replace function public.agendainicial_aparelhos()
returns jsonb language sql stable security definer set search_path = '' as $fn$
  select coalesce(jsonb_agg(jsonb_build_object('id', id, 'nome', nome, 'criado', criado, 'uso', uso) order by criado desc), '[]'::jsonb)
  from public.agendainicial_chaves where usuario = auth.uid();
$fn$;
create or replace function public.agendainicial_aparelho_remover(p_id uuid)
returns void language sql security definer set search_path = '' as $fn$
  delete from public.agendainicial_chaves where usuario = auth.uid() and id = p_id;
$fn$;

-- Último uso do aparelho: registrado ao gravar.
create or replace function public.agendainicial_ponte_gravar(p_chave text, p_itens jsonb)
returns int language plpgsql security definer set search_path = '' as $fn$
declare u uuid := public.agendainicial_dono(p_chave); n int;
begin
  if jsonb_typeof(p_itens) <> 'array' or jsonb_array_length(p_itens) > 500 then raise exception 'lote inválido'; end if;
  update public.agendainicial_chaves set uso = now() where resumo = encode(sha256(convert_to(p_chave, 'UTF8')), 'hex');
  insert into public.agendainicial_itens (usuario, tipo, id, dados, excluido, alterado_em)
  select u, i->>'tipo', i->>'id', coalesce(i->'dados', '{}'::jsonb), coalesce((i->>'excluido')::boolean, false), coalesce((i->>'alterado_em')::bigint, 0)
  from jsonb_array_elements(p_itens) i
  on conflict (usuario, tipo, id) do update
    set dados = excluded.dados, excluido = excluded.excluido, alterado_em = excluded.alterado_em;
  get diagnostics n = row_count;
  return n;
end $fn$;

revoke all on function public.agendainicial_codigo(text) from public, anon;
revoke all on function public.agendainicial_aparelhos() from public, anon;
revoke all on function public.agendainicial_aparelho_remover(uuid) from public, anon;
revoke all on function public.agendainicial_ponte_parear(text, text, text) from public;
grant execute on function public.agendainicial_codigo(text) to authenticated;
grant execute on function public.agendainicial_aparelhos() to authenticated;
grant execute on function public.agendainicial_aparelho_remover(uuid) to authenticated;
grant execute on function public.agendainicial_ponte_parear(text, text, text) to anon, authenticated;
