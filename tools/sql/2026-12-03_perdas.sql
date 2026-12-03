-- Controle de perdas (03/12/2026)
-- 1) Tabela única de perdas, nas três etapas: Corte (cortou e não mandou p/ facção),
--    Facção (mandou e não voltou) e Lançamento (voltou e não foi lançado).
create table if not exists public.perdas (
  id uuid primary key default gen_random_uuid(),
  created_at timestamptz default now(),
  data date not null default current_date,
  etapa text not null check (etapa in ('Corte','Facção','Lançamento')),
  corte_id uuid,
  lote_id uuid,
  grupo_id uuid,
  lanc_modelo_id uuid,
  modelo text,
  colecao text,
  responsavel text,           -- cortador (Corte) ou facção (Facção)
  qtd integer not null check (qtd > 0),
  motivo text not null,
  destino text not null,      -- Bazar | Descarte | Pendente | Não se aplica | Não registrado
  obs text,
  origem text not null default 'sistema'  -- 'sistema' ou 'histórico' (lançado pela migração)
);
create index if not exists perdas_corte_idx on public.perdas(corte_id);
create index if not exists perdas_lote_idx on public.perdas(lote_id);
create index if not exists perdas_lanc_idx on public.perdas(lanc_modelo_id);
alter table public.perdas enable row level security;
drop policy if exists public_all on public.perdas;
create policy public_all on public.perdas for all using (true) with check (true);

-- 2) Perdas que já estavam registradas na facção (texto livre) -> motivo da lista
insert into public.perdas (data, etapa, corte_id, lote_id, grupo_id, modelo, colecao, responsavel, qtd, motivo, destino, obs, origem)
select coalesce(g.data_retorno, g.created_at::date), 'Facção', l.corte_id, l.id, g.id, l.modelo, l.colecao, l.faccao, g.qtd_perdida,
  case
    when g.obs_perda ilike '%CONTAGEM%' or g.obs_perda ilike '%CADASTRADO%' then 'Erro de contagem no corte'
    when g.obs_perda ilike '%INCOMPLETA%' then 'Faltou parte'
    when g.obs_perda ilike '%PILOTO%' or g.obs_perda ilike '%STUDIO%' then 'Feita fora (Studio / piloto)'
    when g.obs_perda ilike '%TECIDO%' or g.obs_perda ilike '%DANIFIC%' then 'Defeito de tecido / tecido insuficiente'
    else 'Outro' end,
  'Não registrado', g.obs_perda, 'histórico'
from public.grupos_peca g join public.lotes_faccao l on l.id = g.lote_id
where coalesce(g.qtd_perdida,0) > 0
  and not exists (select 1 from public.perdas p where p.grupo_id = g.id);

-- 3) Lotes antigos dados como concluídos com peças faltando -> baixa como "Não registrado"
with g as (select lote_id, sum(case when status in ('OK','Pago') then quantidade else 0 end) ok,
                  sum(coalesce(qtd_perdida,0)) perd from public.grupos_peca group by lote_id),
     r as (select lote_origem_id id, sum(qtd_enviada) redir from public.lotes_faccao where lote_origem_id is not null group by 1),
     falta as (
       select l.*, l.qtd_enviada - coalesce(g.ok,0) - coalesce(g.perd,0) - coalesce(r.redir,0) as qtd_falta
       from public.lotes_faccao l left join g on g.lote_id = l.id left join r on r.id = l.id
       where l.qtd_enviada is not null and l.status like 'Concluído%'),
     novos as (
       insert into public.grupos_peca (lote_id, quantidade, status, desconto, acrescimo, valor_bruto, valor_liquido, aprovado, data_retorno, qtd_perdida, obs_perda)
       select id, 0, 'Perda', 0, 0, 0, 0, false, current_date, qtd_falta, 'NÃO REGISTRADO (BAIXA DE HISTÓRICO 03/12/2026)'
       from falta where qtd_falta > 0
       returning id, lote_id, qtd_perdida)
insert into public.perdas (data, etapa, corte_id, lote_id, grupo_id, modelo, colecao, responsavel, qtd, motivo, destino, obs, origem)
select current_date, 'Facção', l.corte_id, l.id, n.id, l.modelo, l.colecao, l.faccao, n.qtd_perdida,
       'Não registrado', 'Não registrado', 'Baixa de histórico: lote concluído com peças faltando', 'histórico'
from novos n join public.lotes_faccao l on l.id = n.lote_id;

-- 4) Cortes que mandaram menos peças para a facção do que foram cortadas -> "Não registrado"
with f as (select corte_id, sum(qtd_enviada) env, count(*) filter (where qtd_enviada is null) aguard
           from public.lotes_faccao where lote_origem_id is null group by corte_id)
insert into public.perdas (data, etapa, corte_id, modelo, colecao, responsavel, qtd, motivo, destino, obs, origem)
select coalesce(c.data_retorno_corte, c.data_corte, current_date), 'Corte', c.id, c.modelo, c.colecao, c.cortador,
       c.qtd_cortada - f.env, 'Não registrado', 'Não registrado', 'Baixa de histórico: cortado ' || c.qtd_cortada || ', enviado ' || f.env, 'histórico'
from public.cortes c join f on f.corte_id = c.id
where f.aguard = 0 and c.qtd_cortada > f.env
  and not exists (select 1 from public.perdas p where p.corte_id = c.id and p.etapa = 'Corte');
