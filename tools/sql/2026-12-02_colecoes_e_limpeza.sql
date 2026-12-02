-- Rodar SÓ depois que o index.html novo estiver no ar.
-- 1) Cópia de segurança e exclusão dos Lançamentos de MAIO, JUNHO e JULHO / 2026 (só a aba Lançamentos)
create table if not exists public.bkp_20261202_lanc_modelos as
  select * from public.lanc_modelos where upper(coalesce(colecao_atual,colecao_original)) ~ '^(MAIO|JUNHO|JULHO)\s*/?\s*(20)?26$';
create table if not exists public.bkp_20261202_lanc_eventos as
  select e.* from public.lanc_eventos e where e.modelo_id in (select id from public.bkp_20261202_lanc_modelos);
alter table public.bkp_20261202_lanc_modelos enable row level security;
alter table public.bkp_20261202_lanc_eventos enable row level security;
delete from public.lanc_eventos where modelo_id in (select id from public.bkp_20261202_lanc_modelos);
delete from public.lanc_modelos where id in (select id from public.bkp_20261202_lanc_modelos);

-- 2) Nome das coleções no padrão "MÊS / AAAA" no sistema de produção
create or replace function pg_temp.pad_col(s text) returns text language sql immutable as $$
  select case when m.i is null or m.y is null then s
    else (array['JANEIRO','FEVEREIRO','MARÇO','ABRIL','MAIO','JUNHO','JULHO','AGOSTO','SETEMBRO','OUTUBRO','NOVEMBRO','DEZEMBRO'])[m.i]
         || ' / ' || case when length(m.y)=2 then '20'||m.y else m.y end end
  from (select array_position(array['JAN','FEV','MAR','ABR','MAI','JUN','JUL','AGO','SET','OUT','NOV','DEZ'],
                 left(substring(upper(trim(s)) from '^[A-ZÇ]+'),3)) i,
               substring(trim(s) from '(\d{4}|\d{2})\s*$') y) m $$;
update public.cortes        set colecao = pg_temp.pad_col(colecao) where colecao is distinct from pg_temp.pad_col(colecao);
update public.lotes_faccao  set colecao = pg_temp.pad_col(colecao) where colecao is distinct from pg_temp.pad_col(colecao);
update public.acabamentos   set colecao = pg_temp.pad_col(colecao) where colecao is distinct from pg_temp.pad_col(colecao);
update public.pilotos       set colecao = pg_temp.pad_col(colecao) where colecao is distinct from pg_temp.pad_col(colecao);
update public.lanc_modelos  set colecao_atual = pg_temp.pad_col(colecao_atual), colecao_original = pg_temp.pad_col(colecao_original);
