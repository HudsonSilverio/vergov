-- Migracao 007: Schema isolado para Secretaria de Cultura e Turismo de Tiradentes.
--
-- Regra 5 do CLAUDE.md: "Isolamento garantido pelo banco: um usuario de banco
-- por secretaria, acesso so as views sec_<secretaria>."
--
-- Cria o schema e o papel de leitura. As views NAO ficam aqui: elas dependem
-- das tabelas que o dbt cria e sao recriadas depois de cada dbt build, a partir
-- de vergov/banco/views/ (decisao 012).

CREATE SCHEMA IF NOT EXISTS sec_cultura_turismo;

-- Role de leitura para a secretaria
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'sec_cultura_turismo_ro') THEN
        CREATE ROLE sec_cultura_turismo_ro NOLOGIN;
    END IF;
END
$$;

-- Permissoes: SELECT apenas no schema da secretaria
GRANT USAGE ON SCHEMA sec_cultura_turismo TO sec_cultura_turismo_ro;
GRANT SELECT ON ALL TABLES IN SCHEMA sec_cultura_turismo TO sec_cultura_turismo_ro;

-- Revoga acesso a outros schemas (garantia extra)
REVOKE ALL ON SCHEMA bruta FROM sec_cultura_turismo_ro;
REVOKE ALL ON SCHEMA tratada FROM sec_cultura_turismo_ro;
REVOKE ALL ON SCHEMA pronta FROM sec_cultura_turismo_ro;
REVOKE ALL ON SCHEMA operacao FROM sec_cultura_turismo_ro;
REVOKE ALL ON SCHEMA auditoria FROM sec_cultura_turismo_ro;
