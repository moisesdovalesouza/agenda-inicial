-- 0010 — Cartão da pessoa no chat do Pacote Inicial (16/12): cada lugar em comum passa a trazer, além do nome,
-- a função da pessoa ali e os dados de trabalho. Só leitura; não muda tabela nem dado.
--   escritório do Termo: funcao (dono, socio, advogado, estagiario, colaborador), oab, desde (criado_em do membro)
--   ambiente da Agenda: funcao (proprietario, gerente, coordenador, colaborador), cargo, setor, desde (entrou_em)
-- Resposta igual à 0009: { eu, colegas: [ pessoa + { lugares: [{ tipo, id, nome, funcao, cargo, setor, oab, desde }] } ] }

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
    select m.usuario_id pessoa, 'escritorio'::text tipo, m.escritorio_id id, m.funcao::text funcao, null::text cargo, null::text setor,
           nullif(btrim(m.oab), '') oab, m.criado_em desde
      from public.membros m where m.ativo and m.usuario_id <> u
    union all
    select a.usuario_id, 'ambiente', a.ambiente_id, a.funcao, nullif(btrim(a.cargo), ''), s.nome, null, a.entrou_em
      from public.inicial_membros a left join public.inicial_setores s on s.id = a.setor_id
     where a.usuario_id <> u
  ),
  juntos as (
    select o.pessoa, jsonb_agg(jsonb_strip_nulls(jsonb_build_object('tipo', mm.tipo, 'id', mm.id, 'nome', mm.nome, 'funcao', o.funcao,
             'cargo', o.cargo, 'setor', o.setor, 'oab', o.oab, 'desde', o.desde)) order by mm.nome) lugares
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

revoke all on function public.inicial_colegas_de(uuid) from public, anon, authenticated;
