-- Migracao 006: Tabela de usuarios para login no painel.
--
-- Cada usuario pertence a uma secretaria de um municipio.
-- A senha e guardada como hash bcrypt (nunca em texto puro).
-- A tabela fica no schema 'operacao' (monitoramento/operacional).
--
-- O login registra tentativa em auditoria.acessos (regra 8).

CREATE TABLE operacao.usuarios (
    usuario_id          SERIAL PRIMARY KEY,
    email               TEXT NOT NULL UNIQUE,
    nome                TEXT NOT NULL,
    senha_hash          TEXT NOT NULL,           -- hash bcrypt
    secretaria          TEXT NOT NULL,            -- ex: 'cultura_turismo'
    municipio_cod_ibge  TEXT NOT NULL,            -- ex: '3168804'
    ativo               BOOLEAN NOT NULL DEFAULT true,
    criado_em           TIMESTAMPTZ NOT NULL DEFAULT now(),
    ultimo_acesso       TIMESTAMPTZ
);

CREATE INDEX idx_usuarios_email ON operacao.usuarios (email);
CREATE INDEX idx_usuarios_secretaria ON operacao.usuarios (secretaria, municipio_cod_ibge);

-- Usuario seed para teste (senha: 'teste123')
-- Hash gerado com: bcrypt.hashpw(b'teste123', bcrypt.gensalt())
INSERT INTO operacao.usuarios (email, nome, senha_hash, secretaria, municipio_cod_ibge)
VALUES (
    'cultura@tiradentes.gov.br',
    'Usuario Teste - Cultura',
    '$2b$12$9kCEGMirvbSwDB6dsxCpGuxv6n2QrAyRf998aI/VY.q4uUi6AegTu',
    'cultura_turismo',
    '3168804'
);
