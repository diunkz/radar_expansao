-- Usuário do app: só lê a gold (spec §12, D-10).
--
-- O papel nasce SEM senha, e sem senha ninguém entra com ele. Defina uma vez em cada projeto,
-- no SQL Editor do Supabase, e guarde no gerenciador de senhas (docs/AMBIENTES.md §3, passo 4):
--   alter role app_leitura with password '<senha forte>';

do $$
begin
  if not exists (select 1 from pg_roles where rolname = 'app_leitura') then
    create role app_leitura login;
  end if;
end
$$;

grant usage on schema gold to app_leitura;
grant select on all tables in schema gold to app_leitura;
alter default privileges in schema gold grant select on tables to app_leitura;
