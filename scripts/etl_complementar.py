import os
from datetime import datetime
import numpy as np
import pandas as pd
import basedosdados as bd
from db_config import (
    BILLING_PROJECT_ID,
    aplicar_schema,
    get_engine,
    substituir_tabela,
    upsert_dim_municipio,
)

# Configurações do ETL complementar (INEP, IDEB, IBGE e PNAD)
ANO_INICIO = 2019
ANO_FIM = int(os.getenv("ANO_FIM", max(2025, datetime.now().year + 1)))  # acompanha novos anos automaticamente
PROCESSED_DIR = "data/processed"

# Mapa das 20 CREDEs + SEFOR para os 184 municípios do Ceará
MAPA_CREDES_CEARA = {
    "2304400": (0, "SEFOR - Fortaleza", "Grande Fortaleza"),
    "2301000": (1, "CREDE 1 - Maracanaú", "Grande Fortaleza"),
    "2303501": (1, "CREDE 1 - Maracanaú", "Grande Fortaleza"),
    "2303709": (1, "CREDE 1 - Maracanaú", "Grande Fortaleza"),
    "2304285": (1, "CREDE 1 - Maracanaú", "Grande Fortaleza"),
    "2304954": (1, "CREDE 1 - Maracanaú", "Grande Fortaleza"),
    "2306256": (1, "CREDE 1 - Maracanaú", "Grande Fortaleza"),
    "2307650": (1, "CREDE 1 - Maracanaú", "Grande Fortaleza"),
    "2307700": (1, "CREDE 1 - Maracanaú", "Grande Fortaleza"),
    "2309706": (1, "CREDE 1 - Maracanaú", "Grande Fortaleza"),
    "2300754": (2, "CREDE 2 - Itapipoca", "Litoral Oeste / Vale do Curu"),
    "2301208": (2, "CREDE 2 - Itapipoca", "Litoral Oeste / Vale do Curu"),
    "2306306": (2, "CREDE 2 - Itapipoca", "Litoral Oeste / Vale do Curu"),
    "2306405": (2, "CREDE 2 - Itapipoca", "Litoral Oeste / Vale do Curu"),
    "2308203": (2, "CREDE 2 - Itapipoca", "Litoral Oeste / Vale do Curu"),
    "2309805": (2, "CREDE 2 - Itapipoca", "Litoral Oeste / Vale do Curu"),
    "2310209": (2, "CREDE 2 - Itapipoca", "Litoral Oeste / Vale do Curu"),
    "2310258": (2, "CREDE 2 - Itapipoca", "Litoral Oeste / Vale do Curu"),
    "2312403": (2, "CREDE 2 - Itapipoca", "Litoral Oeste / Vale do Curu"),
    "2312601": (2, "CREDE 2 - Itapipoca", "Litoral Oeste / Vale do Curu"),
    "2313351": (2, "CREDE 2 - Itapipoca", "Litoral Oeste / Vale do Curu"),
    "2313500": (2, "CREDE 2 - Itapipoca", "Litoral Oeste / Vale do Curu"),
    "2313559": (2, "CREDE 2 - Itapipoca", "Litoral Oeste / Vale do Curu"),
    "2313757": (2, "CREDE 2 - Itapipoca", "Litoral Oeste / Vale do Curu"),
    "2313955": (2, "CREDE 2 - Itapipoca", "Litoral Oeste / Vale do Curu"),
    "2300200": (3, "CREDE 3 - Acaraú", "Litoral Norte"),
    "2302008": (3, "CREDE 3 - Acaraú", "Litoral Norte"),
    "2304251": (3, "CREDE 3 - Acaraú", "Litoral Norte"),
    "2306553": (3, "CREDE 3 - Acaraú", "Litoral Norte"),
    "2307205": (3, "CREDE 3 - Acaraú", "Litoral Norte"),
    "2307809": (3, "CREDE 3 - Acaraú", "Litoral Norte"),
    "2308708": (3, "CREDE 3 - Acaraú", "Litoral Norte"),
    "2301950": (4, "CREDE 4 - Camocim", "Litoral Norte"),
    "2302057": (4, "CREDE 4 - Camocim", "Litoral Norte"),
    "2302602": (4, "CREDE 4 - Camocim", "Litoral Norte"),
    "2303907": (4, "CREDE 4 - Camocim", "Litoral Norte"),
    "2304707": (4, "CREDE 4 - Camocim", "Litoral Norte"),
    "2307908": (4, "CREDE 4 - Camocim", "Litoral Norte"),
    "2313906": (4, "CREDE 4 - Camocim", "Litoral Norte"),
    "2303105": (5, "CREDE 5 - Tianguá", "Serra da Ibiapaba"),
    "2304236": (5, "CREDE 5 - Tianguá", "Serra da Ibiapaba"),
    "2305001": (5, "CREDE 5 - Tianguá", "Serra da Ibiapaba"),
    "2305308": (5, "CREDE 5 - Tianguá", "Serra da Ibiapaba"),
    "2305357": (5, "CREDE 5 - Tianguá", "Serra da Ibiapaba"),
    "2305803": (5, "CREDE 5 - Tianguá", "Serra da Ibiapaba"),
    "2312304": (5, "CREDE 5 - Tianguá", "Serra da Ibiapaba"),
    "2313401": (5, "CREDE 5 - Tianguá", "Serra da Ibiapaba"),
    "2313609": (5, "CREDE 5 - Tianguá", "Serra da Ibiapaba"),
    "2314102": (5, "CREDE 5 - Tianguá", "Serra da Ibiapaba"),
    "2300507": (6, "CREDE 6 - Sobral", "Sertão de Sobral"),
    "2303204": (6, "CREDE 6 - Sobral", "Sertão de Sobral"),
    "2304004": (6, "CREDE 6 - Sobral", "Sertão de Sobral"),
    "2304350": (6, "CREDE 6 - Sobral", "Sertão de Sobral"),
    "2304509": (6, "CREDE 6 - Sobral", "Sertão de Sobral"),
    "2304657": (6, "CREDE 6 - Sobral", "Sertão de Sobral"),
    "2304905": (6, "CREDE 6 - Sobral", "Sertão de Sobral"),
    "2306108": (6, "CREDE 6 - Sobral", "Sertão de Sobral"),
    "2308005": (6, "CREDE 6 - Sobral", "Sertão de Sobral"),
    "2308351": (6, "CREDE 6 - Sobral", "Sertão de Sobral"),
    "2308807": (6, "CREDE 6 - Sobral", "Sertão de Sobral"),
    "2308906": (6, "CREDE 6 - Sobral", "Sertão de Sobral"),
    "2309003": (6, "CREDE 6 - Sobral", "Sertão de Sobral"),
    "2309458": (6, "CREDE 6 - Sobral", "Sertão de Sobral"),
    "2309904": (6, "CREDE 6 - Sobral", "Sertão de Sobral"),
    "2310951": (6, "CREDE 6 - Sobral", "Sertão de Sobral"),
    "2311702": (6, "CREDE 6 - Sobral", "Sertão de Sobral"),
    "2312106": (6, "CREDE 6 - Sobral", "Sertão de Sobral"),
    "2312809": (6, "CREDE 6 - Sobral", "Sertão de Sobral"),
    "2312908": (6, "CREDE 6 - Sobral", "Sertão de Sobral"),
    "2313807": (6, "CREDE 6 - Sobral", "Sertão de Sobral"),
    "2302800": (7, "CREDE 7 - Canindé", "Sertão de Canindé"),
    "2303006": (7, "CREDE 7 - Canindé", "Sertão de Canindé"),
    "2304608": (7, "CREDE 7 - Canindé", "Sertão de Canindé"),
    "2306603": (7, "CREDE 7 - Canindé", "Sertão de Canindé"),
    "2307635": (7, "CREDE 7 - Canindé", "Sertão de Canindé"),
    "2310100": (7, "CREDE 7 - Canindé", "Sertão de Canindé"),
    "2312007": (7, "CREDE 7 - Canindé", "Sertão de Canindé"),
    "2300150": (8, "CREDE 8 - Baturité", "Maciço de Baturité"),
    "2301257": (8, "CREDE 8 - Baturité", "Maciço de Baturité"),
    "2301406": (8, "CREDE 8 - Baturité", "Maciço de Baturité"),
    "2302107": (8, "CREDE 8 - Baturité", "Maciço de Baturité"),
    "2302909": (8, "CREDE 8 - Baturité", "Maciço de Baturité"),
    "2305100": (8, "CREDE 8 - Baturité", "Maciço de Baturité"),
    "2306504": (8, "CREDE 8 - Baturité", "Maciço de Baturité"),
    "2309102": (8, "CREDE 8 - Baturité", "Maciço de Baturité"),
    "2309607": (8, "CREDE 8 - Baturité", "Maciço de Baturité"),
    "2310001": (8, "CREDE 8 - Baturité", "Maciço de Baturité"),
    "2310159": (8, "CREDE 8 - Baturité", "Maciço de Baturité"),
    "2311603": (8, "CREDE 8 - Baturité", "Maciço de Baturité"),
    "2301109": (9, "CREDE 9 - Horizonte", "Litoral Leste / Grande Fortaleza"),
    "2302206": (9, "CREDE 9 - Horizonte", "Litoral Leste / Grande Fortaleza"),
    "2303956": (9, "CREDE 9 - Horizonte", "Litoral Leste / Grande Fortaleza"),
    "2305233": (9, "CREDE 9 - Horizonte", "Litoral Leste / Grande Fortaleza"),
    "2306207": (9, "CREDE 9 - Horizonte", "Litoral Leste / Grande Fortaleza"),
    "2310852": (9, "CREDE 9 - Horizonte", "Litoral Leste / Grande Fortaleza"),
    "2300705": (10, "CREDE 10 - Russas", "Vale do Jaguaribe"),
    "2305332": (10, "CREDE 10 - Russas", "Vale do Jaguaribe"),
    "2306702": (10, "CREDE 10 - Russas", "Vale do Jaguaribe"),
    "2306900": (10, "CREDE 10 - Russas", "Vale do Jaguaribe"),
    "2307007": (10, "CREDE 10 - Russas", "Vale do Jaguaribe"),
    "2307601": (10, "CREDE 10 - Russas", "Vale do Jaguaribe"),
    "2308401": (10, "CREDE 10 - Russas", "Vale do Jaguaribe"),
    "2311231": (10, "CREDE 10 - Russas", "Vale do Jaguaribe"),
    "2311801": (10, "CREDE 10 - Russas", "Vale do Jaguaribe"),
    "2312502": (10, "CREDE 10 - Russas", "Vale do Jaguaribe"),
    "2313104": (10, "CREDE 10 - Russas", "Vale do Jaguaribe"),
    "2304277": (11, "CREDE 11 - Jaguaribe", "Vale do Jaguaribe"),
    "2305704": (11, "CREDE 11 - Jaguaribe", "Vale do Jaguaribe"),
    "2306801": (11, "CREDE 11 - Jaguaribe", "Vale do Jaguaribe"),
    "2307106": (11, "CREDE 11 - Jaguaribe", "Vale do Jaguaribe"),
    "2310704": (11, "CREDE 11 - Jaguaribe", "Vale do Jaguaribe"),
    "2311207": (11, "CREDE 11 - Jaguaribe", "Vale do Jaguaribe"),
    "2312205": (11, "CREDE 11 - Jaguaribe", "Vale do Jaguaribe"),
    "2301851": (12, "CREDE 12 - Quixadá", "Sertão Central"),
    "2302404": (12, "CREDE 12 - Quixadá", "Sertão Central"),
    "2303659": (12, "CREDE 12 - Quixadá", "Sertão Central"),
    "2303931": (12, "CREDE 12 - Quixadá", "Sertão Central"),
    "2305266": (12, "CREDE 12 - Quixadá", "Sertão Central"),
    "2305506": (12, "CREDE 12 - Quixadá", "Sertão Central"),
    "2305654": (12, "CREDE 12 - Quixadá", "Sertão Central"),
    "2311306": (12, "CREDE 12 - Quixadá", "Sertão Central"),
    "2311405": (12, "CREDE 12 - Quixadá", "Sertão Central"),
    "2300903": (13, "CREDE 13 - Crateús", "Sertão dos Crateús"),
    "2302305": (13, "CREDE 13 - Crateús", "Sertão dos Crateús"),
    "2303600": (13, "CREDE 13 - Crateús", "Sertão dos Crateús"),
    "2304103": (13, "CREDE 13 - Crateús", "Sertão dos Crateús"),
    "2305605": (13, "CREDE 13 - Crateús", "Sertão dos Crateús"),
    "2305902": (13, "CREDE 13 - Crateús", "Sertão dos Crateús"),
    "2308609": (13, "CREDE 13 - Crateús", "Sertão dos Crateús"),
    "2309300": (13, "CREDE 13 - Crateús", "Sertão dos Crateús"),
    "2309409": (13, "CREDE 13 - Crateús", "Sertão dos Crateús"),
    "2311009": (13, "CREDE 13 - Crateús", "Sertão dos Crateús"),
    "2313203": (13, "CREDE 13 - Crateús", "Sertão dos Crateús"),
    "2304269": (14, "CREDE 14 - Senador Pompeu", "Sertão Central"),
    "2308377": (14, "CREDE 14 - Senador Pompeu", "Sertão Central"),
    "2308500": (14, "CREDE 14 - Senador Pompeu", "Sertão Central"),
    "2310506": (14, "CREDE 14 - Senador Pompeu", "Sertão Central"),
    "2310902": (14, "CREDE 14 - Senador Pompeu", "Sertão Central"),
    "2312700": (14, "CREDE 14 - Senador Pompeu", "Sertão Central"),
    "2313005": (14, "CREDE 14 - Senador Pompeu", "Sertão Central"),
    "2300309": (15, "CREDE 15 - Tauá", "Sertão dos Inhamuns"),
    "2301505": (15, "CREDE 15 - Tauá", "Sertão dos Inhamuns"),
    "2310308": (15, "CREDE 15 - Tauá", "Sertão dos Inhamuns"),
    "2311264": (15, "CREDE 15 - Tauá", "Sertão dos Inhamuns"),
    "2313302": (15, "CREDE 15 - Tauá", "Sertão dos Inhamuns"),
    "2300101": (16, "CREDE 16 - Iguatu", "Centro Sul"),
    "2303303": (16, "CREDE 16 - Iguatu", "Centro Sul"),
    "2303402": (16, "CREDE 16 - Iguatu", "Centro Sul"),
    "2305407": (16, "CREDE 16 - Iguatu", "Centro Sul"),
    "2307403": (16, "CREDE 16 - Iguatu", "Centro Sul"),
    "2309508": (16, "CREDE 16 - Iguatu", "Centro Sul"),
    "2311355": (16, "CREDE 16 - Iguatu", "Centro Sul"),
    "2311900": (16, "CREDE 16 - Iguatu", "Centro Sul"),
    "2301802": (17, "CREDE 17 - Icó", "Centro Sul"),
    "2303808": (17, "CREDE 17 - Icó", "Centro Sul"),
    "2305209": (17, "CREDE 17 - Icó", "Centro Sul"),
    "2306009": (17, "CREDE 17 - Icó", "Centro Sul"),
    "2307502": (17, "CREDE 17 - Icó", "Centro Sul"),
    "2313708": (17, "CREDE 17 - Icó", "Centro Sul"),
    "2314003": (17, "CREDE 17 - Icó", "Centro Sul"),
    "2300606": (18, "CREDE 18 - Crato", "Cariri"),
    "2300804": (18, "CREDE 18 - Crato", "Cariri"),
    "2301307": (18, "CREDE 18 - Crato", "Cariri"),
    "2301604": (18, "CREDE 18 - Crato", "Cariri"),
    "2304202": (18, "CREDE 18 - Crato", "Cariri"),
    "2309201": (18, "CREDE 18 - Crato", "Cariri"),
    "2311108": (18, "CREDE 18 - Crato", "Cariri"),
    "2311504": (18, "CREDE 18 - Crato", "Cariri"),
    "2311959": (18, "CREDE 18 - Crato", "Cariri"),
    "2313252": (18, "CREDE 18 - Crato", "Cariri"),
    "2301901": (19, "CREDE 19 - Juazeiro do Norte", "Cariri"),
    "2304301": (19, "CREDE 19 - Juazeiro do Norte", "Cariri"),
    "2304459": (19, "CREDE 19 - Juazeiro do Norte", "Cariri"),
    "2304806": (19, "CREDE 19 - Juazeiro do Norte", "Cariri"),
    "2307304": (19, "CREDE 19 - Juazeiro do Norte", "Cariri"),
    "2300408": (20, "CREDE 20 - Brejo Santo", "Cariri"),
    "2301703": (20, "CREDE 20 - Brejo Santo", "Cariri"),
    "2302503": (20, "CREDE 20 - Brejo Santo", "Cariri"),
    "2302701": (20, "CREDE 20 - Brejo Santo", "Cariri"),
    "2307254": (20, "CREDE 20 - Brejo Santo", "Cariri"),
    "2308104": (20, "CREDE 20 - Brejo Santo", "Cariri"),
    "2308302": (20, "CREDE 20 - Brejo Santo", "Cariri"),
    "2310407": (20, "CREDE 20 - Brejo Santo", "Cariri"),
    "2310605": (20, "CREDE 20 - Brejo Santo", "Cariri"),
    "2310803": (20, "CREDE 20 - Brejo Santo", "Cariri"),
}


def extrair_indicadores_inep_total(billing_id: str, ano_inicio: int, ano_fim: int) -> pd.DataFrame:
    """Puxa taxa de abandono e distorção idade-série do INEP com checagem de integridade por ano."""
    print("[1/5] Extraindo Taxas de Abandono e Distorção Idade-Série (Pública + Privada - INEP)...")
    query = f"""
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
      AND ano BETWEEN {ano_inicio} AND {ano_fim}
      AND LOWER(localizacao) = 'total'
      AND LOWER(rede) IN ('total', 'municipal', 'estadual')
    """
    df_raw = bd.read_sql(query, billing_project_id=billing_id)
    cols_saida = [
        "ano",
        "id_municipio",
        "taxa_abandono_ef",
        "taxa_abandono_medio",
        "taxa_distorcao_ef",
        "taxa_distorcao_idade_serie",
    ]
    if df_raw.empty:
        return pd.DataFrame(columns=cols_saida)

    df_raw["id_municipio"] = df_raw["id_municipio"].str.strip().str.zfill(7)

    # descarta anos em que as colunas da Base dos Dados vieram deslocadas
    # (em anos válidos, aprovação + reprovação + abandono fecha em ~100%)
    anos_invalidos = []
    for ano, grp in df_raw[df_raw["rede"] == "total"].groupby("ano"):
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
        df_raw = df_raw[~df_raw["ano"].isin(anos_invalidos)].copy()

    if df_raw.empty:
        return pd.DataFrame(columns=cols_saida)

    # no fundamental usa rede 'total'; se não tiver, cai pra 'municipal'
    ef = (
        df_raw[df_raw["rede"].isin(["total", "municipal"])]
        .assign(prio=lambda d: np.where(d["rede"] == "total", 1, 2))
        .sort_values(["ano", "id_municipio", "prio"])
        .dropna(subset=["taxa_abandono_ef", "tdi_ef"], how="all")
        .drop_duplicates(subset=["ano", "id_municipio"])[["ano", "id_municipio", "taxa_abandono_ef", "tdi_ef"]]
        .rename(columns={"tdi_ef": "taxa_distorcao_ef"})
    )

    # no ensino médio usa rede 'total'; se não tiver, cai pra 'estadual'
    em = (
        df_raw[df_raw["rede"].isin(["total", "estadual"])]
        .assign(prio=lambda d: np.where(d["rede"] == "total", 1, 2))
        .sort_values(["ano", "id_municipio", "prio"])
        .dropna(subset=["taxa_abandono_em", "tdi_em"], how="all")
        .drop_duplicates(subset=["ano", "id_municipio"])[["ano", "id_municipio", "taxa_abandono_em", "tdi_em"]]
        .rename(columns={"taxa_abandono_em": "taxa_abandono_medio", "tdi_em": "taxa_distorcao_idade_serie"})
    )

    # descarta taxas fora de 0 a 100 caso venha algum erro de escala
    for col in ["taxa_abandono_ef", "taxa_distorcao_ef"]:
        ef[col] = ef[col].where((ef[col] >= 0) & (ef[col] <= 100), np.nan)
    for col in ["taxa_abandono_medio", "taxa_distorcao_idade_serie"]:
        em[col] = em[col].where((em[col] >= 0) & (em[col] <= 100), np.nan)

    return ef.merge(em, on=["ano", "id_municipio"], how="outer")


def extrair_ideb_publica_e_privada(billing_id: str, ano_inicio: int, ano_fim: int) -> pd.DataFrame:
    """Puxa o IDEB municipal geral e separado por rede pública e privada."""
    print("[2/5] Extraindo IDEB Municipal (Pública, Privada e Consolidado)...")
    query = f"""
    SELECT
        CAST(ano AS INT64) AS ano,
        CAST(id_municipio AS STRING) AS id_municipio,
        LOWER(rede) AS rede,
        ensino,
        anos_escolares,
        AVG(SAFE_CAST(ideb AS FLOAT64)) AS ideb_val
    FROM `basedosdados.br_inep_ideb.municipio`
    WHERE STARTS_WITH(CAST(id_municipio AS STRING), '23')
      AND ano BETWEEN {ano_inicio} AND {ano_fim}
    GROUP BY ano, id_municipio, rede, ensino, anos_escolares
    """
    df = bd.read_sql(query, billing_project_id=billing_id)
    if df.empty:
        return pd.DataFrame(columns=["ano", "id_municipio"])

    df["id_municipio"] = df["id_municipio"].str.strip().str.zfill(7)

    df_total = df[df["rede"] == "total"] if "total" in df["rede"].unique() else df
    iniciais_tot = df_total[df_total["anos_escolares"] == "iniciais (1-5)"].groupby(["ano", "id_municipio"], as_index=False)["ideb_val"].mean().rename(columns={"ideb_val": "ideb_anos_iniciais"})
    finais_tot = df_total[df_total["anos_escolares"] == "finais (6-9)"].groupby(["ano", "id_municipio"], as_index=False)["ideb_val"].mean().rename(columns={"ideb_val": "ideb_anos_finais"})
    medio_tot = df_total[df_total["ensino"] == "medio"].groupby(["ano", "id_municipio"], as_index=False)["ideb_val"].mean().rename(columns={"ideb_val": "ideb_ensino_medio"})

    df_pub = df[df["rede"] == "publica"]
    pub_ini = df_pub[df_pub["anos_escolares"] == "iniciais (1-5)"][["ano", "id_municipio", "ideb_val"]].rename(columns={"ideb_val": "ideb_publica_iniciais"})
    pub_fin = df_pub[df_pub["anos_escolares"] == "finais (6-9)"][["ano", "id_municipio", "ideb_val"]].rename(columns={"ideb_val": "ideb_publica_finais"})

    df_priv = df[df["rede"] == "privada"]
    priv_ini = df_priv[df_priv["anos_escolares"] == "iniciais (1-5)"][["ano", "id_municipio", "ideb_val"]].rename(columns={"ideb_val": "ideb_privada_iniciais"})
    priv_fin = df_priv[df_priv["anos_escolares"] == "finais (6-9)"][["ano", "id_municipio", "ideb_val"]].rename(columns={"ideb_val": "ideb_privada_finais"})

    res = (
        iniciais_tot.merge(finais_tot, on=["ano", "id_municipio"], how="outer")
        .merge(medio_tot, on=["ano", "id_municipio"], how="outer")
        .merge(pub_ini, on=["ano", "id_municipio"], how="outer")
        .merge(pub_fin, on=["ano", "id_municipio"], how="outer")
        .merge(priv_ini, on=["ano", "id_municipio"], how="outer")
        .merge(priv_fin, on=["ano", "id_municipio"], how="outer")
    )
    for col in ["ideb_anos_iniciais", "ideb_anos_finais", "ideb_ensino_medio"]:
        res[col] = res[col].round(2)
    return res


def extrair_populacao_ibge_2022(billing_id: str) -> pd.DataFrame:
    """Puxa população total e faixa de 0 a 17 anos do Censo 2022."""
    print("[3/5] Extraindo População Censo 2022 e faixa etária 0 a 17 anos (IBGE)...")
    query = """
    SELECT
        CAST(id_municipio AS STRING) AS id_municipio,
        SUM(SAFE_CAST(populacao AS INT64)) AS populacao_censo2022,
        SUM(
            CASE
                WHEN SAFE_CAST(REGEXP_EXTRACT(idade, r'^(\\d+)') AS INT64) BETWEEN 0 AND 17
                THEN SAFE_CAST(populacao AS INT64)
                ELSE 0
            END
        ) AS populacao_0_a_17
    FROM `basedosdados.br_ibge_censo_2022.populacao_idade_sexo`
    WHERE STARTS_WITH(CAST(id_municipio AS STRING), '23')
    GROUP BY id_municipio
    """
    df = bd.read_sql(query, billing_project_id=billing_id)
    df["id_municipio"] = df["id_municipio"].str.strip().str.zfill(7)
    return df


def extrair_pnad_continua_ceara(billing_id: str) -> pd.DataFrame:
    """Puxa a taxa de analfabetismo (15+) do Ceará pela PNAD Contínua."""
    print("[4/5] Extraindo contexto estadual da PNAD Contínua Educação (IBGE - Ceará)...")
    query = """
    SELECT
        CAST(ano AS INT64) AS ano,
        COUNT(*) AS total_registros_amostra,
        ROUND(
            100.0 * SUM(CASE WHEN SAFE_CAST(V3001 AS INT64) = 2 AND SAFE_CAST(V2009 AS INT64) >= 15 THEN SAFE_CAST(V1028 AS FLOAT64) ELSE 0 END) /
            NULLIF(SUM(CASE WHEN SAFE_CAST(V2009 AS INT64) >= 15 THEN SAFE_CAST(V1028 AS FLOAT64) ELSE 0 END), 0),
            2
        ) AS taxa_analfabetismo_15_mais_ce
    FROM `basedosdados.br_ibge_pnadc.microdados`
    WHERE sigla_uf = 'CE'
      AND trimestre = 2
      AND ano >= 2019
    GROUP BY ano
    ORDER BY ano
    """
    return bd.read_sql(query, billing_project_id=billing_id)


def atualizar_banco_e_csvs(
    df_ind_inep: pd.DataFrame,
    df_ideb: pd.DataFrame,
    df_ibge_pop: pd.DataFrame,
    df_pnad_ce: pd.DataFrame,
):
    """Junta as novas bases nos CSVs e atualiza as tabelas no PostgreSQL."""
    print("[5/5] Consolidando recorte Pública + Privada no PostgreSQL e CSVs (184 municípios)...")

    engine = get_engine()
    aplicar_schema(engine, recriar=False)

    dim_mun = pd.read_sql("SELECT * FROM dim_municipio", engine)
    fato_mun = pd.read_sql("SELECT * FROM fato_educacao_municipio", engine)

    dim_mun["id_municipio"] = dim_mun["id_municipio"].astype(str).str.strip().str.zfill(7)
    fato_mun["id_municipio"] = fato_mun["id_municipio"].astype(str).str.strip().str.zfill(7)

    # adiciona CREDE, macrorregião e população na dim_municipio
    dim_mun["crede_codigo"] = dim_mun["id_municipio"].map(lambda x: MAPA_CREDES_CEARA.get(x, (None, None, None))[0])
    dim_mun["crede_nome"] = dim_mun["id_municipio"].map(lambda x: MAPA_CREDES_CEARA.get(x, (None, None, None))[1])
    dim_mun["macrorregiao"] = dim_mun["id_municipio"].map(lambda x: MAPA_CREDES_CEARA.get(x, (None, None, None))[2])

    dim_mun = dim_mun.drop(columns=["populacao_censo2022", "populacao_0_a_17"], errors="ignore")
    dim_mun = dim_mun.merge(df_ibge_pop, on="id_municipio", how="left")

    # substitui os indicadores antigos na fato_educacao_municipio pelos atualizados
    cols_drop = [
        "ideb_anos_iniciais",
        "ideb_anos_finais",
        "ideb_ensino_medio",
        "ideb_publica_iniciais",
        "ideb_publica_finais",
        "ideb_privada_iniciais",
        "ideb_privada_finais",
        "taxa_abandono_ef",
        "taxa_abandono_medio",
        "taxa_distorcao_ef",
        "taxa_distorcao_idade_serie",
        "taxa_cobertura_0_a_17",
    ]
    fato_mun = fato_mun.drop(columns=cols_drop, errors="ignore")
    fato_mun = fato_mun.merge(df_ideb, on=["ano", "id_municipio"], how="left")
    fato_mun = fato_mun.merge(df_ind_inep, on=["ano", "id_municipio"], how="left")

    fato_mun = fato_mun.merge(dim_mun[["id_municipio", "populacao_0_a_17"]], on="id_municipio", how="left")
    fato_mun["taxa_cobertura_0_a_17"] = np.where(
        fato_mun["populacao_0_a_17"] > 0,
        np.round((fato_mun["mat_total"] / fato_mun["populacao_0_a_17"]) * 100, 2),
        np.nan,
    )
    fato_mun = fato_mun.drop(columns=["populacao_0_a_17"])

    # atualiza os CSVs de backup
    dim_mun.to_csv(os.path.join(PROCESSED_DIR, "dim_municipio.csv"), index=False)
    fato_mun.to_csv(os.path.join(PROCESSED_DIR, "fato_educacao_municipio.csv"), index=False)
    if not df_pnad_ce.empty:
        df_pnad_ce.to_csv(os.path.join(PROCESSED_DIR, "fato_ibge_pnad_ceara.csv"), index=False)

    # atualiza as tabelas no PostgreSQL respeitando PKs e FKs
    upsert_dim_municipio(engine, dim_mun)
    substituir_tabela(engine, fato_mun, "fato_educacao_municipio")
    if not df_pnad_ce.empty:
        substituir_tabela(engine, df_pnad_ce, "fato_ibge_pnad_ceara")

    # resumo estadual por ano pra conferir se os números bateram
    ano_min = int(fato_mun["ano"].min())
    ano_max = int(fato_mun["ano"].max())
    print(f"\n--- RESUMO ESTADUAL CONSOLIDADO: CEARÁ (184 MUNICÍPIOS | {ano_min} a {ano_max}) ---")
    resumo_estado = (
        fato_mun.groupby("ano", as_index=False)
        .agg(
            municipios=("id_municipio", "nunique"),
            escolas_ativas=("escolas_ativas", "sum"),
            escolas_privadas=("escolas_privadas", "sum"),
            mat_total=("mat_total", "sum"),
            media_tempo_integral=("pct_tempo_integral", "mean"),
            media_internet=("pct_internet_banda_larga", "mean"),
            media_ideb_iniciais=("ideb_anos_iniciais", "mean"),
            media_ideb_finais=("ideb_anos_finais", "mean"),
            media_ideb_medio=("ideb_ensino_medio", "mean"),
        )
        .round(2)
    )
    print(resumo_estado.to_string(index=False))

    anos_com_ideb = fato_mun.dropna(subset=["ideb_anos_iniciais"])["ano"]
    ano_top = int(anos_com_ideb.max()) if not anos_com_ideb.empty else ano_max
    print(f"\n--- TOP 10 MUNICÍPIOS DO CEARÁ POR IDEB ANOS INICIAIS ({ano_top}) ---")
    top_10_ce = (
        fato_mun[fato_mun["ano"] == ano_top]
        .merge(dim_mun[["id_municipio", "nome_municipio", "crede_nome"]], on="id_municipio")
        .sort_values("ideb_anos_iniciais", ascending=False)
        .head(10)[["nome_municipio", "crede_nome", "mat_total", "ideb_anos_iniciais", "ideb_anos_finais", "ideb_ensino_medio"]]
    )
    print(top_10_ce.to_string(index=False))


if __name__ == "__main__":
    df_inep = extrair_indicadores_inep_total(BILLING_PROJECT_ID, ANO_INICIO, ANO_FIM)
    df_ideb = extrair_ideb_publica_e_privada(BILLING_PROJECT_ID, ANO_INICIO, ANO_FIM)
    df_ibge = extrair_populacao_ibge_2022(BILLING_PROJECT_ID)
    df_pnad = extrair_pnad_continua_ceara(BILLING_PROJECT_ID)
    atualizar_banco_e_csvs(df_inep, df_ideb, df_ibge, df_pnad)
