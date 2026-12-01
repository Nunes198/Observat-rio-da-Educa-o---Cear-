import os
import numpy as np
import pandas as pd
import basedosdados as bd
from db_config import BILLING_PROJECT_ID, get_engine, substituir_tabela, upsert_dim_municipio

PROCESSED_DIR = "data/processed"

# os 9 municípios que ficaram sem CREDE na primeira carga
CREDES_FALTANTES = {
    "2302057": (4, "CREDE 4 - Camocim", "Litoral Norte"),              # Barroquinha
    "2303931": (12, "CREDE 12 - Quixadá", "Sertão Central"),          # Choró
    "2304285": (1, "CREDE 1 - Maracanaú", "Grande Fortaleza"),        # Eusébio
    "2304301": (19, "CREDE 19 - Juazeiro do Norte", "Cariri"),        # Farias Brito
    "2305803": (5, "CREDE 5 - Tianguá", "Serra da Ibiapaba"),         # Ipu
    "2307635": (7, "CREDE 7 - Canindé", "Sertão de Canindé"),         # Madalena
    "2309003": (6, "CREDE 6 - Sobral", "Sertão de Sobral"),           # Mucambo
    "2310605": (20, "CREDE 20 - Brejo Santo", "Cariri"),              # Penaforte
    "2311900": (16, "CREDE 16 - Iguatu", "Centro Sul"),               # Saboeiro
}


def corrigir_base():
    engine = get_engine()

    print("[1/3] Conferindo as 9 CREDEs em dim_municipio...")
    dim_mun = pd.read_sql("SELECT * FROM dim_municipio", engine)
    fato_mun = pd.read_sql("SELECT * FROM fato_educacao_municipio", engine)

    dim_mun["id_municipio"] = dim_mun["id_municipio"].astype(str).str.strip().str.zfill(7)
    fato_mun["id_municipio"] = fato_mun["id_municipio"].astype(str).str.strip().str.zfill(7)

    for idx, row in dim_mun.iterrows():
        cod = row["id_municipio"]
        if cod in CREDES_FALTANTES:
            dim_mun.at[idx, "crede_codigo"] = CREDES_FALTANTES[cod][0]
            dim_mun.at[idx, "crede_nome"] = CREDES_FALTANTES[cod][1]
            dim_mun.at[idx, "macrorregiao"] = CREDES_FALTANTES[cod][2]

    dim_mun["crede_codigo"] = dim_mun["crede_codigo"].astype(int)

    print("[2/3] Corrigindo séries de Abandono e Distorção Idade-Série (INEP)...")
    query = """
    SELECT
        CAST(ano AS INT64) AS ano,
        CAST(id_municipio AS STRING) AS id_municipio,
        LOWER(rede) AS rede,
        SAFE_CAST(taxa_aprovacao_ef AS FLOAT64) AS taxa_aprovacao_ef,
        SAFE_CAST(taxa_reprovacao_ef AS FLOAT64) AS taxa_reprovacao_ef,
        SAFE_CAST(taxa_abandono_ef AS FLOAT64) AS taxa_abandono_ef,
        SAFE_CAST(taxa_aprovacao_em AS FLOAT64) AS taxa_aprovacao_em,
        SAFE_CAST(taxa_reprovacao_em AS FLOAT64) AS taxa_reprovacao_em,
        SAFE_CAST(taxa_abandono_em AS FLOAT64) AS taxa_abandono_em,
        SAFE_CAST(tdi_ef AS FLOAT64) AS tdi_ef,
        SAFE_CAST(tdi_em AS FLOAT64) AS tdi_em
    FROM `basedosdados.br_inep_indicadores_educacionais.municipio`
    WHERE STARTS_WITH(CAST(id_municipio AS STRING), '23')
      AND ano >= 2019
      AND LOWER(localizacao) = 'total'
    """
    df_inep = bd.read_sql(query, billing_project_id=BILLING_PROJECT_ID)
    df_inep["id_municipio"] = df_inep["id_municipio"].str.strip().str.zfill(7)

    # descarta anos com colunas desalinhadas na base de origem (soma rendimento != 100%)
    anos_invalidos = []
    for ano, grp in df_inep[df_inep["rede"] == "total"].groupby("ano"):
        soma_ef = (grp["taxa_aprovacao_ef"] + grp["taxa_reprovacao_ef"] + grp["taxa_abandono_ef"]).dropna()
        soma_em = (grp["taxa_aprovacao_em"] + grp["taxa_reprovacao_em"] + grp["taxa_abandono_em"]).dropna()
        ef_ruim = not soma_ef.empty and not (98.0 <= soma_ef.median() <= 102.0)
        em_ruim = not soma_em.empty and not (98.0 <= soma_em.median() <= 102.0)
        if ef_ruim or em_ruim:
            anos_invalidos.append(int(ano))

    if anos_invalidos:
        print(
            f"[aviso] Anos {anos_invalidos} descartados em br_inep_indicadores_educacionais "
            "por desalinhamento de colunas na base de origem (soma rendimento != 100%)."
        )
        df_inep = df_inep[~df_inep["ano"].isin(anos_invalidos)].copy()

    # no fundamental usa rede 'total'; se não tiver, cai pra 'municipal'
    ef = (
        df_inep[df_inep["rede"].isin(["total", "municipal"])]
        .assign(prio=lambda d: np.where(d["rede"] == "total", 1, 2))
        .sort_values(["ano", "id_municipio", "prio"])
        .dropna(subset=["taxa_abandono_ef", "tdi_ef"], how="all")
        .drop_duplicates(subset=["ano", "id_municipio"])[["ano", "id_municipio", "taxa_abandono_ef", "tdi_ef"]]
        .rename(columns={"tdi_ef": "taxa_distorcao_ef"})
    )

    # no ensino médio usa rede 'total'; se não tiver, cai pra 'estadual'
    em = (
        df_inep[df_inep["rede"].isin(["total", "estadual"])]
        .assign(prio=lambda d: np.where(d["rede"] == "total", 1, 2))
        .sort_values(["ano", "id_municipio", "prio"])
        .dropna(subset=["taxa_abandono_em", "tdi_em"], how="all")
        .drop_duplicates(subset=["ano", "id_municipio"])[["ano", "id_municipio", "taxa_abandono_em", "tdi_em"]]
        .rename(columns={"taxa_abandono_em": "taxa_abandono_medio", "tdi_em": "taxa_distorcao_idade_serie"})
    )

    # descarta taxas fora de 0 a 100 caso venha algum erro de escala da base
    for col in ["taxa_abandono_ef", "taxa_distorcao_ef"]:
        ef[col] = ef[col].where((ef[col] >= 0) & (ef[col] <= 100), np.nan)
    for col in ["taxa_abandono_medio", "taxa_distorcao_idade_serie"]:
        em[col] = em[col].where((em[col] >= 0) & (em[col] <= 100), np.nan)

    cols_drop = ["taxa_abandono_ef", "taxa_abandono_medio", "taxa_distorcao_ef", "taxa_distorcao_idade_serie"]
    fato_mun = (
        fato_mun.drop(columns=cols_drop, errors="ignore")
        .merge(ef, on=["ano", "id_municipio"], how="left")
        .merge(em, on=["ano", "id_municipio"], how="left")
    )

    print("[3/3] Salvando CSVs e atualizando PostgreSQL...")
    dim_mun.to_csv(os.path.join(PROCESSED_DIR, "dim_municipio.csv"), index=False)
    fato_mun.to_csv(os.path.join(PROCESSED_DIR, "fato_educacao_municipio.csv"), index=False)

    upsert_dim_municipio(engine, dim_mun)
    substituir_tabela(engine, fato_mun, "fato_educacao_municipio")
    print("Correção aplicada com sucesso! Rode 'python scripts/auditoria_qualidade.py' para validar.")


if __name__ == "__main__":
    corrigir_base()
