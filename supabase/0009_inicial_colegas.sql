-- 0009 — Chat do Pacote Inicial (etapa 4, passo 1): quem é a pessoa e quem são os colegas dela.
-- Usado pelo servidor do msagem (Convex) para entrar sem novo login e montar os contatos.
--   inicial_colegas()                      → com a sessão do Termo/Agenda (o próprio PostgREST confere o token)
--   agendainicial_ponte_colegas(p_chave)   → na rede da Cagece, com a chave do aparelho (sem sessão no navegador)
-- Resposta: { eu: pessoa + { membro }, colegas: [ pessoa + { lugares: [{ tipo, id, nome }] } ] }
--   pessoa = inicial_pessoa(): id, email, nome, foto_caminho, foto_google
--   lugares = escritórios do Termo (membros ativos) e ambientes da Agenda em comum; viram as tags do contato.

create or replace function public.inicial_colegas_de(u uuid)
returns jsonb language sql stable security definer set search_path = '' as $fn$
  with meus as (
    select 'escritorio'::text tipo, m.escritorio_id id, e.nome
      from public.membros m join public.escritorios e on e.id = m.escritorio_id
     where m.usuario_id = u and m.ativo
    union all
    select 'ambiente', a.ambiente_id, x.nome
      from public.inicial_membros a join public.inicial_ambientes x on x.id = a.ambiente_id
     where a.usuario_id = u
  ),
  outros as (
    select m.usuario_id pessoa, 'escritorio'::text tipo, m.escritorio_id id
      from public.membros m where m.ativo and m.usuario_id <> u
    union all
    select a.usuario_id, 'ambiente', a.ambiente_id from public.inicial_membros a where a.usuario_id <> u
  ),
  juntos as (
    select o.pessoa, jsonb_agg(distinct jsonb_build_object('tipo', mm.tipo, 'id', mm.id, 'nome', mm.nome)) lugares
      from outros o join meus mm on mm.tipo = o.tipo and mm.id = o.id
     group by o.pessoa
  )
  select jsonb_build_object(
    'eu', public.inicial_pessoa(u) || jsonb_build_object('membro', exists (select 1 from meus)),
    'colegas', coalesce((
      select jsonb_agg(public.inicial_pessoa(j.pessoa) || jsonb_build_object('lugares', j.lugares) order by lower(coalesce(public.inicial_pessoa(j.pessoa)->>'nome', '')))
        from juntos j where public.inicial_pessoa(j.pessoa) is not null), '[]'::jsonb))
  where u is not null;
$fn$;

create or replace function public.inicial_colegas()
returns jsonb language plpgsql stable security definer set search_path = '' as $fn$
begin
  if auth.uid() is null then raise exception 'sem sessão'; end if;
  return public.inicial_colegas_de(auth.uid());
end $fn$;

create or replace function public.agendainicial_ponte_colegas(p_chave text)
returns jsonb language sql stable security definer set search_path = '' as $fn$
  select public.inicial_colegas_de(public.agendainicial_dono(p_chave));
$fn$;

revoke all on function public.inicial_colegas_de(uuid) from public, anon, authenticated;
revoke all on function public.inicial_colegas() from public, anon;
revoke all on function public.agendainicial_ponte_colegas(text) from public;
grant execute on function public.inicial_colegas() to authenticated;
grant execute on function public.agendainicial_ponte_colegas(text) to anon, authenticated;
