import os
from datetime import datetime
import numpy as np
import pandas as pd
import basedosdados as bd
from db_config import BILLING_PROJECT_ID, SCHEMA_PATH, aplicar_schema, get_engine, substituir_tabela

# Configurações do ETL de educação (CE)
ANO_INICIO = 2019
ANO_FIM = int(os.getenv("ANO_FIM", max(2025, datetime.now().year + 1)))  # acompanha novos anos automaticamente
RAW_DIR = "data/raw"
PROCESSED_DIR = "data/processed"

os.makedirs(RAW_DIR, exist_ok=True)
os.makedirs(PROCESSED_DIR, exist_ok=True)

MAPA_REDE = {
    "1": "Federal",
    "2": "Estadual",
    "3": "Municipal",
    "4": "Privada",
    "federal": "Federal",
    "estadual": "Estadual",
    "municipal": "Municipal",
    "privada": "Privada",
}

MAPA_LOCALIZACAO = {
    "1": "Urbana",
    "2": "Rural",
    "urbana": "Urbana",
    "rural": "Rural",
}


def extrair_municipios_ceara(billing_id: str) -> pd.DataFrame:
    """Puxa os 184 municípios do Ceará com código IBGE de 7 dígitos."""
    print("[1/5] Extraindo dimensão dos 184 municípios do Ceará...")
    query = """
    SELECT
        CAST(id_municipio AS STRING) AS id_municipio,
        nome AS nome_municipio,
        sigla_uf
    FROM `basedosdados.br_bd_diretorios_brasil.municipio`
    WHERE sigla_uf = 'CE'
    ORDER BY nome
    """
    df = bd.read_sql(query, billing_project_id=billing_id)
    df["id_municipio"] = df["id_municipio"].str.strip().str.zfill(7)
    df["nome_municipio"] = df["nome_municipio"].str.strip()
    return df


def extrair_censo_escolas_ceara(billing_id: str, ano_inicio: int, ano_fim: int) -> pd.DataFrame:
    """Busca as escolas ativas do Censo Escolar no CE no período definido."""
    print(f"[2/5] Extraindo Censo Escolar ({ano_inicio} a {ano_fim}) para sigla_uf = 'CE'...")
    query = f"""
    SELECT
        CAST(e.ano AS INT64) AS ano,
        CAST(e.id_escola AS STRING) AS id_escola,
        CAST(e.id_municipio AS STRING) AS id_municipio,
        COALESCE(d.nome, CONCAT('Escola INEP ', CAST(e.id_escola AS STRING))) AS nome_escola,
        CAST(e.rede AS STRING) AS rede,
        CAST(e.tipo_localizacao AS STRING) AS tipo_localizacao,
        SAFE_CAST(e.tipo_situacao_funcionamento AS INT64) AS situacao_funcionamento,
        COALESCE(e.quantidade_matricula_educacao_basica, 0) AS mat_total,
        COALESCE(e.quantidade_matricula_infantil, 0) AS mat_infantil,
        COALESCE(e.quantidade_matricula_fundamental, 0) AS mat_fundamental,
        COALESCE(e.quantidade_matricula_medio, 0) AS mat_medio,
        COALESCE(e.quantidade_matricula_profissional, 0) AS mat_profissional,
        COALESCE(e.quantidade_matricula_eja, 0) AS mat_eja,
        (
            COALESCE(e.quantidade_matricula_infantil_integral, 0) +
            COALESCE(e.quantidade_matricula_fundamental_integral, 0) +
            COALESCE(e.quantidade_matricula_medio_integral, 0)
        ) AS mat_tempo_integral,
        COALESCE(e.quantidade_docente_educacao_basica, 0) AS qtd_docentes,
        e.internet,
        e.agua_potavel,
        e.esgoto_rede_publica,
        e.laboratorio_informatica,
        e.biblioteca
    FROM `basedosdados.br_inep_censo_escolar.escola` AS e
    LEFT JOIN `basedosdados.br_bd_diretorios_brasil.escola` AS d
        ON CAST(e.id_escola AS STRING) = CAST(d.id_escola AS STRING)
    WHERE e.sigla_uf = 'CE'
      AND e.ano BETWEEN {ano_inicio} AND {ano_fim}
      AND SAFE_CAST(e.tipo_situacao_funcionamento AS INT64) = 1
    """
    return bd.read_sql(query, billing_project_id=billing_id)


def extrair_ideb_municipio_ceara(billing_id: str, ano_inicio: int, ano_fim: int) -> pd.DataFrame:
    """Busca as notas do IDEB por município no Ceará."""
    print(f"[3/5] Extraindo série histórica do IDEB municipal do Ceará ({ano_inicio} a {ano_fim})...")
    query = f"""
    SELECT
        CAST(ano AS INT64) AS ano,
        CAST(id_municipio AS STRING) AS id_municipio,
        ensino,
        anos_escolares,
        AVG(SAFE_CAST(ideb AS FLOAT64)) AS ideb_medio
    FROM `basedosdados.br_inep_ideb.municipio`
    WHERE sigla_uf = 'CE'
      AND rede = 'publica'
      AND ano BETWEEN {ano_inicio} AND {ano_fim}
    GROUP BY ano, id_municipio, ensino, anos_escolares
    """
    df = bd.read_sql(query, billing_project_id=billing_id)
    if df.empty:
        return pd.DataFrame(columns=["ano", "id_municipio", "ideb_anos_iniciais", "ideb_anos_finais", "ideb_ensino_medio"])

    df["id_municipio"] = df["id_municipio"].str.strip().str.zfill(7)

    iniciais = df[df["anos_escolares"] == "iniciais (1-5)"][["ano", "id_municipio", "ideb_medio"]].rename(
        columns={"ideb_medio": "ideb_anos_iniciais"}
    )
    finais = df[df["anos_escolares"] == "finais (6-9)"][["ano", "id_municipio", "ideb_medio"]].rename(
        columns={"ideb_medio": "ideb_anos_finais"}
    )
    medio = df[df["ensino"] == "medio"][["ano", "id_municipio", "ideb_medio"]].rename(
        columns={"ideb_medio": "ideb_ensino_medio"}
    )

    ideb_mun = (
        iniciais.merge(finais, on=["ano", "id_municipio"], how="outer")
        .merge(medio, on=["ano", "id_municipio"], how="outer")
    )
    return ideb_mun


def limpar_e_transformar(df_mun: pd.DataFrame, df_raw: pd.DataFrame, df_ideb: pd.DataFrame):
    """Limpa os dados brutos e monta as tabelas por escola e por município."""
    print("[4/5] Higienizando série histórica e calculando agregados municipais por ano...")

    df = df_raw.copy()
    df["ano"] = pd.to_numeric(df["ano"], errors="coerce").astype(int)
    df["id_escola"] = df["id_escola"].str.strip().str.zfill(8)
    df["id_municipio"] = df["id_municipio"].str.strip().str.zfill(7)
    df["nome_escola"] = df["nome_escola"].str.strip().str.replace(r"\s+", " ", regex=True)

    df["dependencia_adm"] = df["rede"].str.strip().str.lower().map(MAPA_REDE).fillna("Outros")
    df["localizacao"] = df["tipo_localizacao"].str.strip().str.lower().map(MAPA_LOCALIZACAO).fillna("Não informado")

    cols_infra = [
        "internet",
        "agua_potavel",
        "esgoto_rede_publica",
        "laboratorio_informatica",
        "biblioteca",
    ]
    for col in cols_infra:
        df[col] = pd.to_numeric(df[col], errors="coerce")
        df[col] = df[col].where(df[col].isin([0, 1]), np.nan)

    # mantém só o registro mais recente de cada escola no cadastro
    dim_escola = (
        df.sort_values("ano", ascending=False)[
            ["id_escola", "id_municipio", "nome_escola", "dependencia_adm", "localizacao", "situacao_funcionamento"]
        ]
        .drop_duplicates(subset=["id_escola"])
        .rename(columns={"situacao_funcionamento": "situacao_func"})
        .sort_values(["id_municipio", "nome_escola"])
    )

    # dados por escola e ano
    fato_escola = df[
        [
            "ano",
            "id_escola",
            "id_municipio",
            "mat_total",
            "mat_infantil",
            "mat_fundamental",
            "mat_medio",
            "mat_profissional",
            "mat_eja",
            "mat_tempo_integral",
            "qtd_docentes",
            "internet",
            "agua_potavel",
            "esgoto_rede_publica",
            "laboratorio_informatica",
            "biblioteca",
        ]
    ].rename(
        columns={
            "internet": "in_internet_banda_larga",
            "agua_potavel": "in_agua_potavel",
            "esgoto_rede_publica": "in_esgoto_rede_publica",
            "laboratorio_informatica": "in_laboratorio_info",
            "biblioteca": "in_biblioteca",
        }
    )

    # agrupa os dados por ano e município
    agg_mun = (
        df.groupby(["ano", "id_municipio"], as_index=False)
        .agg(
            escolas_ativas=("id_escola", "nunique"),
            escolas_municipais=("dependencia_adm", lambda s: (s == "Municipal").sum()),
            escolas_estaduais=("dependencia_adm", lambda s: (s == "Estadual").sum()),
            escolas_privadas=("dependencia_adm", lambda s: (s == "Privada").sum()),
            mat_total=("mat_total", "sum"),
            mat_infantil=("mat_infantil", "sum"),
            mat_fundamental=("mat_fundamental", "sum"),
            mat_medio=("mat_medio", "sum"),
            mat_profissional=("mat_profissional", "sum"),
            mat_eja=("mat_eja", "sum"),
            mat_tempo_integral=("mat_tempo_integral", "sum"),
            pct_internet_banda_larga=("internet", lambda s: round(s.mean() * 100, 2)),
            pct_agua_potavel=("agua_potavel", lambda s: round(s.mean() * 100, 2)),
            pct_laboratorio_info=("laboratorio_informatica", lambda s: round(s.mean() * 100, 2)),
        )
    )
    agg_mun["pct_tempo_integral"] = np.where(
        agg_mun["mat_total"] > 0,
        np.round((agg_mun["mat_tempo_integral"] / agg_mun["mat_total"]) * 100, 2),
        0.0,
    )
    agg_mun = agg_mun.drop(columns=["mat_tempo_integral"])

    # total de matrículas só da rede municipal
    mat_mun_rede = (
        df[df["dependencia_adm"] == "Municipal"]
        .groupby(["ano", "id_municipio"], as_index=False)["mat_total"]
        .sum()
        .rename(columns={"mat_total": "mat_rede_municipal"})
    )

    # garante todas as combinações de ano x município mesmo quando falta dado
    anos_disponiveis = sorted(df["ano"].unique().tolist())
    grade_base = pd.MultiIndex.from_product(
        [anos_disponiveis, df_mun["id_municipio"].tolist()],
        names=["ano", "id_municipio"],
    ).to_frame(index=False)

    fato_municipio = (
        grade_base.merge(agg_mun, on=["ano", "id_municipio"], how="left")
        .merge(mat_mun_rede, on=["ano", "id_municipio"], how="left")
        .merge(df_ideb, on=["ano", "id_municipio"], how="left")
        .sort_values(["id_municipio", "ano"])
    )
    fato_municipio["mat_rede_municipal"] = fato_municipio["mat_rede_municipal"].fillna(0).astype(int)

    return dim_escola, fato_escola, fato_municipio, anos_disponiveis


def salvar_resultados(
    df_mun: pd.DataFrame,
    dim_escola: pd.DataFrame,
    fato_escola: pd.DataFrame,
    fato_municipio: pd.DataFrame,
    anos_disponiveis: list,
):
    """Salva os CSVs de backup e carrega as tabelas direto no PostgreSQL."""
    print("[5/5] Salvando arquivos CSV e carregando no PostgreSQL...")

    df_mun.to_csv(os.path.join(PROCESSED_DIR, "dim_municipio.csv"), index=False)
    dim_escola.to_csv(os.path.join(PROCESSED_DIR, "dim_escola.csv"), index=False)
    fato_escola.to_csv(os.path.join(PROCESSED_DIR, "fato_censo_escola.csv"), index=False)
    fato_municipio.to_csv(os.path.join(PROCESSED_DIR, "fato_educacao_municipio.csv"), index=False)

    engine = get_engine()
    aplicar_schema(engine, schema_path=SCHEMA_PATH, recriar=True)

    substituir_tabela(engine, df_mun, "dim_municipio")
    substituir_tabela(engine, dim_escola, "dim_escola")
    substituir_tabela(engine, fato_escola, "fato_censo_escola")
    substituir_tabela(engine, fato_municipio, "fato_educacao_municipio")

    pb = fato_municipio[fato_municipio["id_municipio"] == "2310506"][
        [
            "ano",
            "escolas_ativas",
            "escolas_municipais",
            "escolas_estaduais",
            "mat_total",
            "mat_rede_municipal",
            "pct_tempo_integral",
            "pct_internet_banda_larga",
            "ideb_anos_iniciais",
            "ideb_anos_finais",
            "ideb_ensino_medio",
        ]
    ]
    print("\n--- SÉRIE HISTÓRICA: PEDRA BRANCA - CE (2310506) ---")
    print(pb.to_string(index=False))
    print(f"\nAnos extraídos do Censo Escolar: {anos_disponiveis}")
    print(f"Total de linhas em fato_educacao_municipio: {len(fato_municipio)} ({len(anos_disponiveis)} anos x 184 municípios)")
    print(f"Total de escolas únicas no Ceará (dim_escola): {len(dim_escola)}")


if __name__ == "__main__":
    df_municipios = extrair_municipios_ceara(BILLING_PROJECT_ID)
    df_censo_raw = extrair_censo_escolas_ceara(BILLING_PROJECT_ID, ANO_INICIO, ANO_FIM)
    df_ideb_ce = extrair_ideb_municipio_ceara(BILLING_PROJECT_ID, ANO_INICIO, ANO_FIM)

    dim_esc, fato_esc, fato_mun, anos = limpar_e_transformar(df_municipios, df_censo_raw, df_ideb_ce)
    salvar_resultados(df_municipios, dim_esc, fato_esc, fato_mun, anos)
