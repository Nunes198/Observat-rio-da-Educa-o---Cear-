-- Schema do módulo de educação (Observatório do Ceará - PostgreSQL)
-- Chave comum entre os módulos: id_municipio (código IBGE de 7 dígitos)

-- tabela de municípios compartilhada com saúde e economia
CREATE TABLE IF NOT EXISTS dim_municipio (
    id_municipio        VARCHAR(7) PRIMARY KEY, -- código IBGE 7 dígitos (ex: 2310506)
    nome_municipio      VARCHAR(120) NOT NULL,
    sigla_uf            CHAR(2) NOT NULL DEFAULT 'CE',
    crede_codigo        INTEGER,                -- 0 (SEFOR) ou 1 a 20
    crede_nome          VARCHAR(100),           -- ex: CREDE 14 - Senador Pompeu
    macrorregiao        VARCHAR(80),            -- ex: Sertão Central, Cariri
    populacao_censo2022 INTEGER,                -- Censo 2022
    populacao_0_a_17    INTEGER                 -- usado pra calcular cobertura escolar
);

-- cadastro de escolas
CREATE TABLE IF NOT EXISTS dim_escola (
    id_escola           VARCHAR(8) PRIMARY KEY, -- código INEP 8 dígitos
    id_municipio        VARCHAR(7) NOT NULL REFERENCES dim_municipio(id_municipio),
    nome_escola         VARCHAR(200) NOT NULL,
    dependencia_adm     VARCHAR(20) NOT NULL,   -- Municipal, Estadual, Federal ou Privada
    localizacao         VARCHAR(15) NOT NULL,   -- Urbana ou Rural
    situacao_func       INTEGER NOT NULL        -- 1 = ativa
);

-- dados do censo escolar por escola e ano
CREATE TABLE IF NOT EXISTS fato_censo_escola (
    ano                     INTEGER NOT NULL,
    id_escola               VARCHAR(8) NOT NULL REFERENCES dim_escola(id_escola),
    id_municipio            VARCHAR(7) NOT NULL REFERENCES dim_municipio(id_municipio),
    -- matrículas por etapa
    mat_total               INTEGER DEFAULT 0,
    mat_infantil            INTEGER DEFAULT 0,
    mat_fundamental         INTEGER DEFAULT 0,
    mat_medio               INTEGER DEFAULT 0,
    mat_profissional        INTEGER DEFAULT 0,  -- inclui EEEPs
    mat_eja                 INTEGER DEFAULT 0,
    mat_tempo_integral      INTEGER DEFAULT 0,
    qtd_docentes            INTEGER DEFAULT 0,
    -- infraestrutura (1 = sim, 0 = não, NULL = sem info)
    in_internet_banda_larga SMALLINT,
    in_agua_potavel         SMALLINT,
    in_esgoto_rede_publica  SMALLINT,
    in_laboratorio_info     SMALLINT,
    in_biblioteca           SMALLINT,
    PRIMARY KEY (ano, id_escola)
);

-- indicadores agregados por município e ano
CREATE TABLE IF NOT EXISTS fato_educacao_municipio (
    ano                         INTEGER NOT NULL,
    id_municipio                VARCHAR(7) NOT NULL REFERENCES dim_municipio(id_municipio),
    escolas_ativas              INTEGER DEFAULT 0,
    escolas_municipais          INTEGER DEFAULT 0,
    escolas_estaduais           INTEGER DEFAULT 0,
    escolas_privadas            INTEGER DEFAULT 0,
    mat_total                   INTEGER DEFAULT 0,
    mat_rede_municipal          INTEGER DEFAULT 0,
    mat_infantil                INTEGER DEFAULT 0,
    mat_fundamental             INTEGER DEFAULT 0,
    mat_medio                   INTEGER DEFAULT 0,
    mat_profissional            INTEGER DEFAULT 0,
    mat_eja                     INTEGER DEFAULT 0,
    pct_tempo_integral          DOUBLE PRECISION,
    pct_internet_banda_larga    DOUBLE PRECISION,
    pct_agua_potavel            DOUBLE PRECISION,
    pct_laboratorio_info        DOUBLE PRECISION,
    ideb_anos_iniciais          DOUBLE PRECISION,
    ideb_anos_finais            DOUBLE PRECISION,
    ideb_ensino_medio           DOUBLE PRECISION,
    ideb_publica_iniciais       DOUBLE PRECISION,
    ideb_publica_finais         DOUBLE PRECISION,
    ideb_privada_iniciais       DOUBLE PRECISION,
    ideb_privada_finais         DOUBLE PRECISION,
    taxa_abandono_ef            DOUBLE PRECISION,
    taxa_abandono_medio         DOUBLE PRECISION,
    taxa_distorcao_ef           DOUBLE PRECISION,
    taxa_distorcao_idade_serie  DOUBLE PRECISION,
    taxa_cobertura_0_a_17       DOUBLE PRECISION,
    PRIMARY KEY (ano, id_municipio)
);

-- série estadual da PNAD Contínua (analfabetismo 15+)
CREATE TABLE IF NOT EXISTS fato_ibge_pnad_ceara (
    ano                           INTEGER PRIMARY KEY,
    total_registros_amostra       INTEGER,
    taxa_analfabetismo_15_mais_ce DOUBLE PRECISION
);

-- índices pra ajudar nas consultas por município e ano
CREATE INDEX IF NOT EXISTS idx_censo_escola_mun_ano ON fato_censo_escola (id_municipio, ano);
CREATE INDEX IF NOT EXISTS idx_fato_mun_id ON fato_educacao_municipio (id_municipio);
CREATE INDEX IF NOT EXISTS idx_dim_escola_mun ON dim_escola (id_municipio);
