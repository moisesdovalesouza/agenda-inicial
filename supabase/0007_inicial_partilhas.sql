-- Pacote Inicial · etapa 3: menções de pessoas, designações e compartilhamento (proposta de 11/12/2026).
-- Cada agenda continua sendo de uma pessoa só; o que passa de uma pessoa para outra fica nesta tabela,
-- como uma "caixa de entrada": quem recebe lê, e o próprio app cria a cópia na agenda dele (com o vínculo de volta).
--   pedido       → registro mencionado por colaborador (ou fora de um ambiente): espera Aceitar / Recusar;
--   designado    → registro mencionado por coordenador, gerente ou proprietário para alguém de função igual ou menor
--                  no mesmo ambiente: entra direto na agenda de quem recebe;
--   compartilhado→ arquivo, lista ou caderno: aparece em "Compartilhados comigo", só para ler.
-- Só se menciona ou compartilha com quem está num ambiente em comum. Todo acesso passa pelas funções
-- (security definer); a tabela não tem acesso direto para anon/authenticated.

create table if not exists public.inicial_partilhas (
  id uuid primary key default gen_random_uuid(),
  ambiente_id uuid references public.inicial_ambientes (id) on delete cascade,
  de_id uuid not null references auth.users (id) on delete cascade,
  para_id uuid not null references auth.users (id) on delete cascade,
  tipo text not null check (tipo in ('registro', 'lista', 'caderno', 'arquivo')),
  modo text not null check (modo in ('pedido', 'designado', 'compartilhado')),
  origem_id text not null check (length(origem_id) between 1 and 120),   -- id do item na agenda de quem enviou
  item jsonb not null default '{}' check (pg_column_size(item) <= 200000), -- cópia do item (texto, tipo, data, subitens; arquivo: nome, nuvem, link)
  mensagem text check (mensagem is null or length(mensagem) <= 500),
  estado text not null default 'pendente' check (estado in ('pendente', 'aceito', 'recusado', 'concluido', 'cancelado')),
  aplicado_id text check (aplicado_id is null or length(aplicado_id) <= 120), -- id da cópia na agenda de quem recebeu
  criado_em timestamptz not null default now(),
  atualizado_em timestamptz not null default now(),
  unique (de_id, para_id, tipo, origem_id),
  check (de_id <> para_id)
);
create index if not exists inicial_partilhas_para on public.inicial_partilhas (para_id, atualizado_em);
create index if not exists inicial_partilhas_de on public.inicial_partilhas (de_id, atualizado_em);
alter table public.inicial_partilhas enable row level security;
revoke all on public.inicial_partilhas from anon, authenticated;

create or replace function public.inicial_funcao_peso(f text)
returns int language sql immutable set search_path = '' as $fn$
  select case f when 'proprietario' then 4 when 'gerente' then 3 when 'coordenador' then 2 when 'colaborador' then 1 else 0 end
$fn$;

create or replace function public.inicial_partilha_json(p public.inicial_partilhas, u uuid)
returns jsonb language sql stable security definer set search_path = '' as $fn$
  select jsonb_build_object('id', p.id, 'ambiente_id', p.ambiente_id, 'ambiente', (select nome from public.inicial_ambientes where id = p.ambiente_id),
    'tipo', p.tipo, 'modo', p.modo, 'origem_id', p.origem_id, 'item', p.item, 'mensagem', p.mensagem, 'estado', p.estado,
    'aplicado_id', case when p.para_id = u then p.aplicado_id end, 'criado_em', p.criado_em, 'atualizado_em', p.atualizado_em,
    'recebido', p.para_id = u,
    'pessoa', public.inicial_pessoa(case when p.para_id = u then p.de_id else p.para_id end))
$fn$;

create or replace function public.inicial_partilha_de(u uuid, acao text, d jsonb)
returns jsonb language plpgsql security definer set search_path = '' as $fn$
declare
  v_amb uuid := nullif(d->>'ambiente', '')::uuid;
  v_p public.inicial_partilhas; v_para uuid; v_minha text; v_dele text; v_modo text; v_tipo text := d->>'tipo';
  v_nome text; v_txt text; v_ant text; v_ids jsonb := '[]'; v_n int := 0; v_desde timestamptz;
begin
  if u is null then raise exception 'precisa estar logado'; end if;
  select coalesce(public.inicial_pessoa(u)->>'nome', 'Alguém') into v_nome;

  -- Pessoas que podem ser mencionadas: colegas dos ambientes em comum (ou só os do ambiente pedido).
  if acao = 'pessoas' then
    return coalesce((select jsonb_agg(x order by x->>'nome') from (
      select public.inicial_pessoa(o.usuario_id) || jsonb_build_object(
          'ambientes', jsonb_agg(jsonb_build_object('id', o.ambiente_id, 'funcao', o.funcao,
             'designa', public.inicial_funcao_peso(m.funcao) >= 2 and public.inicial_funcao_peso(m.funcao) >= public.inicial_funcao_peso(o.funcao)))) x
        from public.inicial_membros m join public.inicial_membros o on o.ambiente_id = m.ambiente_id and o.usuario_id <> u
       where m.usuario_id = u and (v_amb is null or m.ambiente_id = v_amb)
       group by o.usuario_id) t), '[]');
  end if;

  -- Enviar (ou atualizar) a cópia para uma ou mais pessoas. d: ambiente, para (uuid ou lista), tipo, origem_id, item, mensagem.
  if acao = 'enviar' then
    if v_tipo not in ('registro', 'lista', 'caderno', 'arquivo') then raise exception 'tipo inválido'; end if;
    if length(coalesce(d->>'origem_id', '')) not between 1 and 120 then raise exception 'item sem id'; end if;
    if v_amb is not null then select funcao into v_minha from public.inicial_membros where ambiente_id = v_amb and usuario_id = u;
      if v_minha is null then raise exception 'você não faz parte deste ambiente'; end if; end if;
    for v_para in select (x)::uuid from jsonb_array_elements_text(case jsonb_typeof(d->'para') when 'array' then d->'para' else jsonb_build_array(d->'para') end) x loop
      v_n := v_n + 1; if v_n > 50 then raise exception 'no máximo 50 pessoas por vez'; end if;
      if v_para = u then continue; end if;
      if v_amb is not null then
        select funcao into v_dele from public.inicial_membros where ambiente_id = v_amb and usuario_id = v_para;
        if v_dele is null then raise exception 'a pessoa não está neste ambiente'; end if;
      elsif not exists (select 1 from public.inicial_membros a join public.inicial_membros b on b.ambiente_id = a.ambiente_id where a.usuario_id = u and b.usuario_id = v_para) then
        raise exception 'só dá para mencionar quem está num ambiente com você';
      end if;
      v_modo := case when v_tipo <> 'registro' then 'compartilhado'
                     when v_amb is not null and public.inicial_funcao_peso(v_minha) >= 2 and public.inicial_funcao_peso(v_minha) >= public.inicial_funcao_peso(v_dele) then 'designado'
                     else 'pedido' end;
      select estado into v_ant from public.inicial_partilhas where de_id = u and para_id = v_para and tipo = v_tipo and origem_id = d->>'origem_id';
      insert into public.inicial_partilhas as p (ambiente_id, de_id, para_id, tipo, modo, origem_id, item, mensagem, estado)
        values (v_amb, u, v_para, v_tipo, v_modo, d->>'origem_id', coalesce(d->'item', '{}'), nullif(left(btrim(d->>'mensagem'), 500), ''),
                case when v_modo = 'pedido' then 'pendente' else 'aceito' end)
        on conflict (de_id, para_id, tipo, origem_id) do update set
          item = excluded.item, mensagem = coalesce(excluded.mensagem, p.mensagem), atualizado_em = now(),
          -- reenviar o que foi cancelado ou recusado começa de novo; o resto mantém a resposta de quem recebeu
          estado = case when p.estado in ('cancelado', 'recusado') then excluded.estado else p.estado end,
          modo = case when p.estado in ('cancelado', 'recusado') then excluded.modo else p.modo end
        returning * into v_p;
      if v_ant is null or v_ant in ('cancelado', 'recusado') then   -- aviso só na primeira vez (ou ao reenviar o desfeito)
        v_txt := left(coalesce(d->'item'->>'resumo', d->'item'->>'nome', d->'item'->>'texto', ''), 140);
        perform public.inicial_notificar(v_para, v_amb, u,
          case v_modo when 'pedido' then 'mencao' when 'designado' then 'designacao' else 'compartilhou' end,
          case v_modo when 'pedido' then v_nome || ' mencionou você' when 'designado' then v_nome || ' designou para você'
               else v_nome || ' compartilhou ' || case v_tipo when 'arquivo' then 'um arquivo' when 'lista' then 'uma lista' else 'um caderno' end || ' com você' end,
          nullif(v_txt, ''), jsonb_build_object('partilha', v_p.id, 'tipo', v_tipo, 'modo', v_modo));
      end if;
      v_ids := v_ids || jsonb_build_array(public.inicial_partilha_json(v_p, u));
    end loop;
    return jsonb_build_object('enviados', v_ids);
  end if;

  -- Caixa: o que chegou para mim e o que eu enviei, alterado desde d.desde (a primeira leitura traz tudo).
  if acao = 'caixa' then
    v_desde := coalesce(nullif(d->>'desde', '')::timestamptz, '-infinity');
    delete from public.inicial_partilhas where (de_id = u or para_id = u) and estado in ('cancelado', 'recusado') and atualizado_em < now() - interval '90 days';
    return jsonb_build_object('agora', now(),
      'itens', coalesce((select jsonb_agg(public.inicial_partilha_json(p, u) order by p.atualizado_em)
        from public.inicial_partilhas p where (p.para_id = u or p.de_id = u) and p.atualizado_em > v_desde - interval '3 minutes'), '[]'));
  end if;

  select * into v_p from public.inicial_partilhas where id = nullif(d->>'id', '')::uuid;
  if v_p.id is null or u not in (v_p.de_id, v_p.para_id) then raise exception 'item compartilhado não encontrado'; end if;

  if acao = 'responder' then   -- quem recebeu um pedido: aceitar (d.aceitar = true) ou recusar
    if v_p.para_id <> u or v_p.estado <> 'pendente' then raise exception 'não há o que responder'; end if;
    update public.inicial_partilhas set estado = case when (d->>'aceitar')::boolean then 'aceito' else 'recusado' end, atualizado_em = now()
      where id = v_p.id returning * into v_p;
    perform public.inicial_notificar(v_p.de_id, v_p.ambiente_id, u, case when v_p.estado = 'aceito' then 'aceito' else 'recusado' end,
      v_nome || case when v_p.estado = 'aceito' then ' aceitou' else ' recusou' end, left(coalesce(v_p.item->>'resumo', v_p.item->>'texto', ''), 140), jsonb_build_object('partilha', v_p.id));
  elsif acao = 'aplicado' then   -- o app de quem recebeu criou a cópia na agenda dele
    if v_p.para_id <> u then raise exception 'só quem recebeu'; end if;
    update public.inicial_partilhas set aplicado_id = left(d->>'item_id', 120) where id = v_p.id returning * into v_p;
  elsif acao in ('concluir', 'reabrir') then   -- vale para os dois lados; o outro é avisado
    if v_p.estado not in ('aceito', 'concluido') or v_p.tipo <> 'registro' then raise exception 'só registro aceito'; end if;
    update public.inicial_partilhas set estado = case when acao = 'concluir' then 'concluido' else 'aceito' end, atualizado_em = now()
      where id = v_p.id returning * into v_p;
    perform public.inicial_notificar(case when v_p.para_id = u then v_p.de_id else v_p.para_id end, v_p.ambiente_id, u, acao,
      v_nome || case when acao = 'concluir' then ' concluiu' else ' reabriu' end, left(coalesce(v_p.item->>'resumo', v_p.item->>'texto', ''), 140), jsonb_build_object('partilha', v_p.id));
  elsif acao = 'cancelar' then   -- quem enviou desfaz; quem recebeu tira da sua lista
    update public.inicial_partilhas set estado = case when v_p.de_id = u then 'cancelado' else 'recusado' end, atualizado_em = now()
      where id = v_p.id returning * into v_p;
  else
    raise exception 'ação desconhecida';
  end if;
  return public.inicial_partilha_json(v_p, u);
end $fn$;

-- Com login (Supabase acessível)
create or replace function public.inicial_partilha(acao text, dados jsonb default '{}')
returns jsonb language sql security definer set search_path = '' as $fn$ select public.inicial_partilha_de(auth.uid(), acao, coalesce(dados, '{}')) $fn$;
-- Pela ponte (rede que bloqueia o Supabase), com a chave pessoal
create or replace function public.agendainicial_ponte_partilha(p_chave text, p_acao text, p_dados jsonb default '{}')
returns jsonb language sql security definer set search_path = '' as $fn$ select public.inicial_partilha_de(public.agendainicial_dono(p_chave), p_acao, coalesce(p_dados, '{}')) $fn$;

revoke all on function public.inicial_funcao_peso(text) from public, anon, authenticated;
revoke all on function public.inicial_partilha_json(public.inicial_partilhas, uuid) from public, anon, authenticated;
revoke all on function public.inicial_partilha_de(uuid, text, jsonb) from public, anon, authenticated;
revoke all on function public.inicial_partilha(text, jsonb) from public, anon;
revoke all on function public.agendainicial_ponte_partilha(text, text, jsonb) from public;
grant execute on function public.inicial_partilha(text, jsonb) to authenticated;
grant execute on function public.agendainicial_ponte_partilha(text, text, jsonb) to anon, authenticated;
