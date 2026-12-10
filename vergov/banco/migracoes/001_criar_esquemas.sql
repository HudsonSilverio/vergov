-- Migracao 001: Cria os esquemas (camadas) do banco de dados.
--
-- bruta    = Bronze: dado cru, como chegou do arquivo
-- tratada  = Silver: dado limpo, tipado, validado
-- pronta   = Gold:   fatos, dimensoes, indicadores prontos pra consumo
-- operacao = monitoramento: status de envios, conciliacoes, testes dbt

CREATE SCHEMA IF NOT EXISTS bruta;
CREATE SCHEMA IF NOT EXISTS tratada;
CREATE SCHEMA IF NOT EXISTS pronta;
CREATE SCHEMA IF NOT EXISTS operacao;
