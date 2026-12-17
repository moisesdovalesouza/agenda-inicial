-- 0011 (Agenda 1.62.0): registro principal compartilhado só para ver.
-- Novo tipo 'registro_leitura' em inicial_partilhas: sempre modo 'compartilhado', estado 'aceito' (não vira registro
-- na agenda de quem recebe; aparece em Arquivos > Compartilhados comigo). Agendas antigas ignoram o tipo novo.
-- A função é a mesma da 0007 (conferida com a do banco em 17/12/2026), com duas mudanças: aceita o tipo novo e o
-- aviso diz "compartilhou um registro com você". "Para a pessoa fazer" continua sendo o tipo 'registro'.
alter table public.inicial_partilhas drop constraint if exists inicial_partilhas_tipo_check;
alter table public.inicial_partilhas add constraint inicial_partilhas_tipo_check
  check (tipo in ('registro', 'lista', 'caderno', 'arquivo', 'registro_leitura'));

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
    if v_tipo not in ('registro', 'lista', 'caderno', 'arquivo', 'registro_leitura') then raise exception 'tipo inválido'; end if;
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
               else v_nome || ' compartilhou ' || case v_tipo when 'arquivo' then 'um arquivo' when 'lista' then 'uma lista' when 'registro_leitura' then 'um registro' else 'um caderno' end || ' com você' end,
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

revoke all on function public.inicial_partilha_de(uuid, text, jsonb) from public, anon, authenticated;
