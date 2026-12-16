-- Usuário do dashboard: lê somente a gold.
-- A senha não fica no repositório. Depois de aplicar este arquivo, defina-a no SQL Editor do Supabase:
--   alter role radar_leitura password '<senha forte>';
do $$
begin
    if not exists (select 1 from pg_roles where rolname = 'radar_leitura') then
        create role radar_leitura login;
    end if;
end;
$$;

alter role radar_leitura set default_transaction_read_only = on;

grant usage on schema gold to radar_leitura;
grant select on all tables in schema gold to radar_leitura;
alter default privileges in schema gold grant select on tables to radar_leitura;
