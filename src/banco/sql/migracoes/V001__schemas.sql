-- Camadas do lakehouse (spec §4) e o schema de controle das migrations (docs/AMBIENTES.md §2).
create schema if not exists bronze;
create schema if not exists silver;
create schema if not exists gold;
create schema if not exists meta;
