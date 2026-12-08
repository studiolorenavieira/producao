-- Lançamentos: um registro por modelo + coleção (reposição vira linha nova)
alter table public.lanc_modelos drop constraint lanc_modelos_modelo_key;
alter table public.lanc_modelos add constraint lanc_modelos_modelo_colecao_key unique (modelo, colecao_original);
