-- Migracao 009: (sem efeito desde a decisao 012)
--
-- Esta migracao criava as views do schema sec_cultura_turismo. As views
-- dependem das tabelas que o dbt cria, entao num banco novo ela falhava
-- (dependencia circular) e, num banco existente, as views caiam a cada
-- dbt build. Agora as views ficam em vergov/banco/views/sec_cultura_turismo.sql
-- e sao recriadas depois de cada dbt build (vergov.banco.views).
--
-- O arquivo continua aqui porque migracoes ja aplicadas nao podem sumir
-- da sequencia numerada.

SELECT 1;
