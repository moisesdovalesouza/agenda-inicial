-- 0012 (Agenda 1.64.0): compartilhar para editar junto. PREPARADA, AINDA NÃO APLICADA: aplicar só com o sim do Moisés.
-- Cada agenda continua sendo de uma pessoa só. Quem recebe com "Pode editar" manda a mudança para cá; ela vai na hora
-- para a cópia de todos que receberam o mesmo item e entra numa fila para o app do dono juntar no original
-- (o dono reenvia a versão juntada, como já faz hoje). Lista, projeto e registro: as mudanças vão por item
-- (ops), então duas pessoas mexendo em itens diferentes não se atropelam. Caderno: uma pessoa edita por vez
-- ("Ana está editando"), com trava de 2 minutos renovada pelo app enquanto a pessoa edita.
-- Agendas antigas continuam funcionando: ignoram os campos novos e não oferecem "Pode editar".

alter table public.inicial_partilhas add column if not exists perm text not null default 'ver';
alter table public.inicial_partilhas drop constraint if exists inicial_partilhas_perm_check;
alter table public.inicial_partilhas add constraint inicial_partilhas_perm_check check (perm in ('ver', 'editar'));
alter table public.inicial_partilhas add column if not exists editado_por uuid references auth.users (id) on delete set null;
alter table public.inicial_partilhas add column if not exists editado_em timestamptz;
alter table public.inicial_partilhas add column if not exists editando_por uuid references auth.users (id) on delete set null;
alter table public.inicial_partilhas add column if not exists editando_ate timestamptz;
create index if not exists inicial_partilhas_origem on public.inicial_partilhas (de_id, tipo, origem_id);

-- Fila de mudanças para o app do dono juntar no original.
create table if not exists public.inicial_partilha_edicoes (
  id uuid primary key default gen_random_uuid(),
  de_id uuid not null references auth.users (id) on delete cascade,      -- dono do original
  tipo text not null check (tipo in ('lista', 'caderno', 'registro_leitura')),
  origem_id text not null check (length(origem_id) between 1 and 120),
  autor_id uuid not null references auth.users (id) on delete cascade,
  ops jsonb not null check (jsonb_typeof(ops) = 'array' and pg_column_size(ops) <= 200000),
  criado_em timestamptz not null default now(),
  aplicado_em timestamptz
);
create index if not exists inicial_partilha_edicoes_dono on public.inicial_partilha_edicoes (de_id, aplicado_em, criado_em);
alter table public.inicial_partilha_edicoes enable row level security;
revoke all on public.inicial_partilha_edicoes from anon, authenticated;

create or replace function public.inicial_partilha_json(p public.inicial_partilhas, u uuid)
returns jsonb language sql stable security definer set search_path = '' as $fn$
  select jsonb_build_object('id', p.id, 'ambiente_id', p.ambiente_id, 'ambiente', (select nome from public.inicial_ambientes where id = p.ambiente_id),
    'tipo', p.tipo, 'modo', p.modo, 'origem_id', p.origem_id, 'item', p.item, 'mensagem', p.mensagem, 'estado', p.estado,
    'aplicado_id', case when p.para_id = u then p.aplicado_id end, 'criado_em', p.criado_em, 'atualizado_em', p.atualizado_em,
    'recebido', p.para_id = u,
    'pessoa', public.inicial_pessoa(case when p.para_id = u then p.de_id else p.para_id end),
    'perm', p.perm,
    'editado_em', p.editado_em,
    'editado_por', case when p.editado_por is not null then public.inicial_pessoa(p.editado_por) end,
    'editando', case when p.editando_ate > now() and p.editando_por is distinct from u then public.inicial_pessoa(p.editando_por) end)
$fn$;

-- Aviso agrupado: a mesma pessoa mexendo no mesmo item em 30 minutos vira um aviso só, com a contagem.
create or replace function public.inicial_avisar_edicao(p_para uuid, p_amb uuid, p_de uuid, p_titulo text, p_texto text, p_dados jsonb)
returns void language plpgsql security definer set search_path = '' as $fn$
declare v_id uuid; v_n int;
begin
  if p_para is null or p_para = p_de then return; end if;
  select id, coalesce((dados->>'vezes')::int, 1) into v_id, v_n from public.inicial_notificacoes
   where usuario_id = p_para and de_id = p_de and tipo = 'editou' and lida_em is null
     and dados->>'origem' = p_dados->>'origem' and criado_em > now() - interval '30 minutes'
   order by criado_em desc limit 1;
  if v_id is not null then
    update public.inicial_notificacoes set dados = dados || jsonb_build_object('vezes', v_n + 1), texto = left(p_texto, 1000) where id = v_id;
  else
    perform public.inicial_notificar(p_para, p_amb, p_de, 'editou', p_titulo, p_texto, p_dados || jsonb_build_object('vezes', 1));
  end if;
end $fn$;

-- Ações novas; o resto continua em inicial_partilha_de (0011), sem mudança.
--   enviar          + d.perm ('ver' ou 'editar'; sem perm, mantém o que já estava)
--   caixa           + edicoes (o que quem recebeu mudou nos meus itens e o app ainda não juntou)
--   editar          quem recebeu com "Pode editar": d.id, d.ops, d.item (a cópia já com a mudança)
--   editando/soltar trava do caderno: d.id (quem recebeu) ou d.tipo + d.origem_id (o dono)
--   edicoes_aplicadas  o app do dono juntou: d.ids
create or replace function public.inicial_partilha_v2(u uuid, acao text, d jsonb)
returns jsonb language plpgsql security definer set search_path = '' as $fn$
declare
  v_r jsonb; v_p public.inicial_partilhas; v_nome text; v_perm text := nullif(d->>'perm', ''); v_dono uuid; v_tipo text; v_origem text;
  v_q text; x record;
begin
  if u is null then raise exception 'precisa estar logado'; end if;

  if acao = 'enviar' then
    if v_perm is not null and v_perm not in ('ver', 'editar') then raise exception 'permissão inválida'; end if;
    if v_perm = 'editar' and d->>'tipo' not in ('lista', 'caderno', 'registro_leitura', 'arquivo') then raise exception 'este tipo não se edita junto'; end if;
    v_r := public.inicial_partilha_de(u, acao, d);
    if v_perm is null then return v_r; end if;
    update public.inicial_partilhas set perm = v_perm, atualizado_em = now()
     where de_id = u and tipo = d->>'tipo' and origem_id = d->>'origem_id' and perm <> v_perm
       and id in (select (e->>'id')::uuid from jsonb_array_elements(v_r->'enviados') e);
    return jsonb_build_object('enviados', coalesce((select jsonb_agg(public.inicial_partilha_json(p, u)) from public.inicial_partilhas p
      where p.id in (select (e->>'id')::uuid from jsonb_array_elements(v_r->'enviados') e)), '[]'));
  end if;

  if acao = 'caixa' then
    v_r := public.inicial_partilha_de(u, acao, d);
    delete from public.inicial_partilha_edicoes where de_id = u and aplicado_em < now() - interval '30 days';
    return v_r || jsonb_build_object('edicoes', coalesce((select jsonb_agg(jsonb_build_object('id', e.id, 'tipo', e.tipo, 'origem_id', e.origem_id,
        'ops', e.ops, 'criado_em', e.criado_em, 'autor', public.inicial_pessoa(e.autor_id)) order by e.criado_em)
      from (select * from public.inicial_partilha_edicoes where de_id = u and aplicado_em is null order by criado_em limit 200) e), '[]'));
  end if;

  if acao = 'edicoes_aplicadas' then
    update public.inicial_partilha_edicoes set aplicado_em = now()
     where de_id = u and aplicado_em is null and id in (select (j.v)::uuid from jsonb_array_elements_text(coalesce(d->'ids', '[]')) as j(v));
    return jsonb_build_object('ok', true);
  end if;

  if acao in ('editar', 'editando', 'soltar') then
    select coalesce(public.inicial_pessoa(u)->>'nome', 'Alguém') into v_nome;
    if nullif(d->>'id', '') is not null then
      select * into v_p from public.inicial_partilhas where id = (d->>'id')::uuid;
      if v_p.id is null or v_p.para_id <> u then raise exception 'item compartilhado não encontrado'; end if;
      if v_p.estado <> 'aceito' then raise exception 'este item não está mais compartilhado com você'; end if;
      if v_p.perm <> 'editar' then raise exception 'você pode ver, mas não editar este item'; end if;
      v_dono := v_p.de_id; v_tipo := v_p.tipo; v_origem := v_p.origem_id;
    else   -- o dono, pelo próprio item
      v_dono := u; v_tipo := d->>'tipo'; v_origem := d->>'origem_id';
      if not exists (select 1 from public.inicial_partilhas where de_id = u and tipo = v_tipo and origem_id = v_origem and estado = 'aceito') then
        return jsonb_build_object('ok', true);   -- não está compartilhado: nada a travar
      end if;
    end if;

    if acao = 'editando' then
      if v_tipo <> 'caderno' then raise exception 'só o caderno tem uma pessoa editando por vez'; end if;
      select editando_por into x from public.inicial_partilhas
       where de_id = v_dono and tipo = v_tipo and origem_id = v_origem and editando_ate > now() and editando_por <> u limit 1;
      if found then return jsonb_build_object('ok', false, 'por', public.inicial_pessoa(x.editando_por)); end if;
      update public.inicial_partilhas set editando_por = u, editando_ate = now() + interval '2 minutes',
             atualizado_em = case when editando_por is distinct from u or editando_ate <= now() then now() else atualizado_em end
       where de_id = v_dono and tipo = v_tipo and origem_id = v_origem and estado = 'aceito';
      return jsonb_build_object('ok', true);
    end if;

    if acao = 'soltar' then
      update public.inicial_partilhas set editando_por = null, editando_ate = null, atualizado_em = now()
       where de_id = v_dono and tipo = v_tipo and origem_id = v_origem and editando_por = u;
      return jsonb_build_object('ok', true);
    end if;

    -- editar (só quem recebeu)
    if v_p.id is null then raise exception 'o dono edita o próprio item na agenda'; end if;
    if v_tipo not in ('lista', 'caderno', 'registro_leitura') then raise exception 'este tipo não se edita pela agenda'; end if;
    if jsonb_typeof(d->'ops') <> 'array' or jsonb_array_length(d->'ops') = 0 then raise exception 'nada para salvar'; end if;
    if pg_column_size(d->'item') > 200000 then raise exception 'item grande demais'; end if;
    if v_tipo = 'caderno' and exists (select 1 from public.inicial_partilhas where de_id = v_dono and tipo = v_tipo and origem_id = v_origem
         and editando_ate > now() and editando_por <> u) then
      raise exception 'outra pessoa está editando este caderno agora';
    end if;
    insert into public.inicial_partilha_edicoes (de_id, tipo, origem_id, autor_id, ops) values (v_dono, v_tipo, v_origem, u, d->'ops');
    update public.inicial_partilhas set item = coalesce(d->'item', item), editado_por = u, editado_em = now(), atualizado_em = now()
     where de_id = v_dono and tipo = v_tipo and origem_id = v_origem and estado = 'aceito';
    v_q := case v_tipo when 'lista' then 'a lista ' when 'caderno' then 'o caderno ' else 'o registro ' end || coalesce(d->'item'->>'nome', v_p.item->>'nome', '');
    perform public.inicial_avisar_edicao(v_dono, v_p.ambiente_id, u, v_nome || ' editou ' || left(v_q, 150), left(v_q, 140),
      jsonb_build_object('partilha', v_p.id, 'tipo', v_tipo, 'origem', v_dono::text || ':' || v_tipo || ':' || v_origem));
    for x in select id, para_id from public.inicial_partilhas where de_id = v_dono and tipo = v_tipo and origem_id = v_origem and estado = 'aceito' and para_id <> u loop
      perform public.inicial_avisar_edicao(x.para_id, v_p.ambiente_id, u, v_nome || ' editou ' || left(v_q, 150), left(v_q, 140),
        jsonb_build_object('partilha', x.id, 'tipo', v_tipo, 'origem', v_dono::text || ':' || v_tipo || ':' || v_origem));
    end loop;
    select * into v_p from public.inicial_partilhas where id = v_p.id;
    return public.inicial_partilha_json(v_p, u);
  end if;

  return public.inicial_partilha_de(u, acao, d);
end $fn$;

create or replace function public.inicial_partilha(acao text, dados jsonb default '{}')
returns jsonb language sql security definer set search_path = '' as $fn$ select public.inicial_partilha_v2(auth.uid(), acao, coalesce(dados, '{}')) $fn$;
create or replace function public.agendainicial_ponte_partilha(p_chave text, p_acao text, p_dados jsonb default '{}')
returns jsonb language sql security definer set search_path = '' as $fn$ select public.inicial_partilha_v2(public.agendainicial_dono(p_chave), p_acao, coalesce(p_dados, '{}')) $fn$;

revoke all on function public.inicial_partilha_json(public.inicial_partilhas, uuid) from public, anon, authenticated;
revoke all on function public.inicial_avisar_edicao(uuid, uuid, uuid, text, text, jsonb) from public, anon, authenticated;
revoke all on function public.inicial_partilha_v2(uuid, text, jsonb) from public, anon, authenticated;
revoke all on function public.inicial_partilha(text, jsonb) from public, anon;
revoke all on function public.agendainicial_ponte_partilha(text, text, jsonb) from public;
grant execute on function public.inicial_partilha(text, jsonb) to authenticated;
grant execute on function public.agendainicial_ponte_partilha(text, text, jsonb) to anon, authenticated;
