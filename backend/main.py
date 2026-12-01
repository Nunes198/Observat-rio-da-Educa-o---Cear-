import json
import math
import os
import subprocess
import sys
import threading
import time
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BACKEND_DIR)
SCRIPTS_DIR = os.path.join(PROJECT_ROOT, "scripts")
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

from db_config import DATABASE_URL

SQLITE_PATH = os.path.join(PROJECT_ROOT, "data", "processed", "observatorio_educacao.db")
REPORT_PATH = os.path.join(PROJECT_ROOT, "data", "processed", "relatorio_qualidade_dados.txt")

_atualizacao_lock = threading.Lock()

app = FastAPI(
    title="Observatório da Educação do Ceará - API",
    description="API de indicadores educacionais dos 184 municípios do Ceará (2019 a 2025+).",
    version="1.0.0",
)

cors_origins_env = os.getenv(
    "CORS_ORIGINS",
    "http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173",
)
cors_origins = [o.strip() for o in cors_origins_env.split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _limpar_valor(val: Any) -> Any:
    """Converte tipos numpy e NaN/inf em valores nativos seguros para JSON."""
    if val is None:
        return None
    if hasattr(val, "item"):
        val = val.item()
    if isinstance(val, float):
        if math.isnan(val) or math.isinf(val):
            return None
        return round(float(val), 2)
    return val


def _df_para_lista(df: pd.DataFrame) -> List[Dict[str, Any]]:
    registros = []
    for row in df.to_dict(orient="records"):
        registros.append({k: _limpar_valor(v) for k, v in row.items()})
    return registros


def _obter_engine() -> Tuple[Engine, str]:
    """Conecta no PostgreSQL configurado; se indisponível, usa o SQLite local."""
    try:
        engine = create_engine(DATABASE_URL, connect_args={"connect_timeout": 3})
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return engine, "postgresql"
    except Exception:
        pass

    if os.path.exists(SQLITE_PATH):
        engine = create_engine(f"sqlite:///{SQLITE_PATH}")
        return engine, "sqlite"

    raise HTTPException(
        status_code=503,
        detail="Nenhum banco de dados disponível (PostgreSQL offline e SQLite não encontrado).",
    )


def _ultimo_ano_disponivel(conn) -> int:
    ano = conn.execute(text("SELECT MAX(ano) FROM fato_educacao_municipio")).scalar()
    if ano is None:
        raise HTTPException(status_code=404, detail="Nenhum dado encontrado em fato_educacao_municipio.")
    return int(ano)


def _filtro_escopo_sql(
    crede_codigo: Optional[int], id_municipio: Optional[str]
) -> Tuple[str, Dict[str, Any]]:
    clausulas = []
    params: Dict[str, Any] = {}
    if id_municipio:
        clausulas.append("f.id_municipio = :id_municipio")
        params["id_municipio"] = str(id_municipio).strip().zfill(7)
    elif crede_codigo is not None:
        clausulas.append("m.crede_codigo = :crede_codigo")
        params["crede_codigo"] = int(crede_codigo)
    where = " AND ".join(clausulas) if clausulas else "1=1"
    return where, params


@app.get("/api/health")
def health():
    engine, banco = _obter_engine()
    engine.dispose()
    return {"status": "ok", "banco_ativo": banco}


@app.get("/api/filtros")
def get_filtros():
    engine, banco = _obter_engine()
    try:
        with engine.connect() as conn:
            anos_rows = conn.execute(
                text("SELECT DISTINCT ano FROM fato_educacao_municipio ORDER BY ano DESC")
            ).fetchall()
            anos = [int(r[0]) for r in anos_rows]

            df_credes = pd.read_sql(
                text(
                    """
                    SELECT
                        crede_codigo,
                        crede_nome,
                        MIN(macrorregiao) AS macrorregiao,
                        COUNT(*) AS qtd_municipios
                    FROM dim_municipio
                    WHERE crede_codigo IS NOT NULL
                    GROUP BY crede_codigo, crede_nome
                    ORDER BY crede_codigo
                    """
                ),
                conn,
            )

            df_muns = pd.read_sql(
                text(
                    """
                    SELECT
                        id_municipio,
                        nome_municipio,
                        crede_codigo,
                        crede_nome,
                        macrorregiao,
                        populacao_censo2022,
                        populacao_0_a_17
                    FROM dim_municipio
                    ORDER BY nome_municipio
                    """
                ),
                conn,
            )
    finally:
        engine.dispose()

    return {
        "banco_ativo": banco,
        "anos": anos,
        "ultimo_ano": anos[0] if anos else None,
        "credes": _df_para_lista(df_credes),
        "municipios": _df_para_lista(df_muns),
    }


@app.get("/api/kpis")
def get_kpis(
    ano: Optional[int] = Query(default=None),
    crede_codigo: Optional[int] = Query(default=None),
    id_municipio: Optional[str] = Query(default=None),
):
    engine, banco = _obter_engine()
    try:
        with engine.connect() as conn:
            ano_ref = ano if ano is not None else _ultimo_ano_disponivel(conn)
            where_escopo, params = _filtro_escopo_sql(crede_codigo, id_municipio)
            params_ano = {**params, "ano": ano_ref}

            query_kpi = text(
                f"""
                SELECT
                    COUNT(DISTINCT f.id_municipio) AS total_municipios,
                    SUM(COALESCE(f.escolas_ativas, 0)) AS escolas_ativas,
                    SUM(COALESCE(f.escolas_municipais, 0)) AS escolas_municipais,
                    SUM(COALESCE(f.escolas_estaduais, 0)) AS escolas_estaduais,
                    SUM(COALESCE(f.escolas_privadas, 0)) AS escolas_privadas,
                    SUM(COALESCE(f.mat_total, 0)) AS mat_total,
                    SUM(COALESCE(f.mat_rede_municipal, 0)) AS mat_rede_municipal,
                    SUM(COALESCE(f.mat_infantil, 0)) AS mat_infantil,
                    SUM(COALESCE(f.mat_fundamental, 0)) AS mat_fundamental,
                    SUM(COALESCE(f.mat_medio, 0)) AS mat_medio,
                    SUM(COALESCE(f.mat_profissional, 0)) AS mat_profissional,
                    SUM(COALESCE(f.mat_eja, 0)) AS mat_eja,
                    AVG(f.pct_tempo_integral) AS pct_tempo_integral,
                    AVG(f.pct_internet_banda_larga) AS pct_internet_banda_larga,
                    AVG(f.pct_agua_potavel) AS pct_agua_potavel,
                    AVG(f.pct_laboratorio_info) AS pct_laboratorio_info,
                    AVG(f.ideb_anos_iniciais) AS ideb_anos_iniciais,
                    AVG(f.ideb_anos_finais) AS ideb_anos_finais,
                    AVG(f.ideb_ensino_medio) AS ideb_ensino_medio,
                    AVG(f.taxa_abandono_ef) AS taxa_abandono_ef,
                    AVG(f.taxa_abandono_medio) AS taxa_abandono_medio,
                    AVG(f.taxa_distorcao_ef) AS taxa_distorcao_ef,
                    AVG(f.taxa_distorcao_idade_serie) AS taxa_distorcao_idade_serie,
                    SUM(COALESCE(m.populacao_censo2022, 0)) AS populacao_censo2022,
                    SUM(COALESCE(m.populacao_0_a_17, 0)) AS populacao_0_a_17
                FROM fato_educacao_municipio f
                JOIN dim_municipio m ON m.id_municipio = f.id_municipio
                WHERE f.ano = :ano AND {where_escopo}
                """
            )
            df = pd.read_sql(query_kpi, conn, params=params_ano)
            if df.empty or df["total_municipios"].iloc[0] == 0:
                raise HTTPException(status_code=404, detail="Nenhum registro encontrado para esse recorte.")
            dados = _df_para_lista(df)[0]

            # recalcula percentuais exatos direto das escolas do recorte (evita média não ponderada entre municípios)
            df_esc_kpi = pd.read_sql(
                text(
                    f"""
                    SELECT
                        CASE
                            WHEN SUM(COALESCE(f.mat_total, 0)) > 0
                            THEN (SUM(COALESCE(f.mat_tempo_integral, 0)) * 100.0) / SUM(COALESCE(f.mat_total, 0))
                            ELSE NULL
                        END AS pct_tempo_integral,
                        AVG(CAST(f.in_internet_banda_larga AS FLOAT)) * 100.0 AS pct_internet_banda_larga,
                        AVG(CAST(f.in_agua_potavel AS FLOAT)) * 100.0 AS pct_agua_potavel,
                        AVG(CAST(f.in_laboratorio_info AS FLOAT)) * 100.0 AS pct_laboratorio_info
                    FROM fato_censo_escola f
                    JOIN dim_municipio m ON m.id_municipio = f.id_municipio
                    WHERE f.ano = :ano AND {where_escopo}
                    """
                ),
                conn,
                params=params_ano,
            )
            if not df_esc_kpi.empty:
                esc_vals = _df_para_lista(df_esc_kpi)[0]
                for k_esc in [
                    "pct_tempo_integral",
                    "pct_internet_banda_larga",
                    "pct_agua_potavel",
                    "pct_laboratorio_info",
                ]:
                    if esc_vals.get(k_esc) is not None:
                        dados[k_esc] = esc_vals[k_esc]

            # calcula cobertura consolidada do recorte
            pop_0_17 = dados.get("populacao_0_a_17") or 0
            mat_total = dados.get("mat_total") or 0
            dados["taxa_cobertura_0_a_17"] = (
                round((mat_total / pop_0_17) * 100.0, 2) if pop_0_17 > 0 else None
            )

            # variação anual de matrículas (ano vs ano - 1)
            mat_ant = conn.execute(
                text(
                    f"""
                    SELECT SUM(COALESCE(f.mat_total, 0))
                    FROM fato_educacao_municipio f
                    JOIN dim_municipio m ON m.id_municipio = f.id_municipio
                    WHERE f.ano = :ano_ant AND {where_escopo}
                    """
                ),
                {**params, "ano_ant": ano_ref - 1},
            ).scalar()
            if mat_ant and mat_ant > 0:
                dados["variacao_mat_pct"] = round(((mat_total - mat_ant) / mat_ant) * 100.0, 2)
            else:
                dados["variacao_mat_pct"] = None

            # se o ano for par (sem IDEB), busca a última edição bienal <= ano_ref como referência
            ano_ideb_ref = ano_ref
            if (
                dados.get("ideb_anos_iniciais") is None
                and dados.get("ideb_anos_finais") is None
                and dados.get("ideb_ensino_medio") is None
            ):
                ideb_fallback = pd.read_sql(
                    text(
                        f"""
                        SELECT
                            f.ano,
                            AVG(f.ideb_anos_iniciais) AS ideb_anos_iniciais,
                            AVG(f.ideb_anos_finais) AS ideb_anos_finais,
                            AVG(f.ideb_ensino_medio) AS ideb_ensino_medio
                        FROM fato_educacao_municipio f
                        JOIN dim_municipio m ON m.id_municipio = f.id_municipio
                        WHERE f.ano <= :ano
                          AND (
                              f.ideb_anos_iniciais IS NOT NULL
                              OR f.ideb_anos_finais IS NOT NULL
                              OR f.ideb_ensino_medio IS NOT NULL
                          )
                          AND {where_escopo}
                        GROUP BY f.ano
                        ORDER BY f.ano DESC
                        LIMIT 1
                        """
                    ),
                    conn,
                    params=params_ano,
                )
                if not ideb_fallback.empty:
                    fb = _df_para_lista(ideb_fallback)[0]
                    ano_ideb_ref = fb["ano"]
                    dados["ideb_anos_iniciais"] = fb["ideb_anos_iniciais"]
                    dados["ideb_anos_finais"] = fb["ideb_anos_finais"]
                    dados["ideb_ensino_medio"] = fb["ideb_ensino_medio"]

            # referência INEP (abandono / distorção) quando o ano selecionado está vazio
            ano_inep_ref = ano_ref
            if dados.get("taxa_abandono_medio") is None and dados.get("taxa_distorcao_idade_serie") is None:
                inep_fb = pd.read_sql(
                    text(
                        f"""
                        SELECT
                            f.ano,
                            AVG(f.taxa_abandono_ef) AS taxa_abandono_ef,
                            AVG(f.taxa_abandono_medio) AS taxa_abandono_medio,
                            AVG(f.taxa_distorcao_ef) AS taxa_distorcao_ef,
                            AVG(f.taxa_distorcao_idade_serie) AS taxa_distorcao_idade_serie
                        FROM fato_educacao_municipio f
                        JOIN dim_municipio m ON m.id_municipio = f.id_municipio
                        WHERE f.ano <= :ano
                          AND (
                              f.taxa_abandono_medio IS NOT NULL
                              OR f.taxa_distorcao_idade_serie IS NOT NULL
                          )
                          AND {where_escopo}
                        GROUP BY f.ano
                        ORDER BY f.ano DESC
                        LIMIT 1
                        """
                    ),
                    conn,
                    params=params_ano,
                )
                if not inep_fb.empty:
                    fb = _df_para_lista(inep_fb)[0]
                    ano_inep_ref = fb["ano"]
                    dados["taxa_abandono_ef"] = fb["taxa_abandono_ef"]
                    dados["taxa_abandono_medio"] = fb["taxa_abandono_medio"]
                    dados["taxa_distorcao_ef"] = fb["taxa_distorcao_ef"]
                    dados["taxa_distorcao_idade_serie"] = fb["taxa_distorcao_idade_serie"]

            # taxa estadual de analfabetismo (PNAD Contínua)
            pnad_val = conn.execute(
                text(
                    "SELECT taxa_analfabetismo_15_mais_ce FROM fato_ibge_pnad_ceara WHERE ano = :ano"
                ),
                {"ano": ano_ref},
            ).scalar()
            dados["pnad_analfabetismo_15_mais"] = _limpar_valor(pnad_val)

            # rótulo amigável do escopo atual
            if id_municipio:
                row_m = conn.execute(
                    text("SELECT nome_municipio, crede_nome FROM dim_municipio WHERE id_municipio = :id"),
                    {"id": str(id_municipio).strip().zfill(7)},
                ).fetchone()
                escopo = f"{row_m[0]} ({row_m[1]})" if row_m else str(id_municipio)
            elif crede_codigo is not None:
                row_c = conn.execute(
                    text("SELECT crede_nome FROM dim_municipio WHERE crede_codigo = :c LIMIT 1"),
                    {"c": int(crede_codigo)},
                ).fetchone()
                escopo = row_c[0] if row_c else f"CREDE {crede_codigo}"
            else:
                escopo = f"Ceará ({dados['total_municipios']} municípios)"

            dados["ano"] = ano_ref
            dados["ano_ideb_referencia"] = ano_ideb_ref
            dados["ano_inep_referencia"] = ano_inep_ref
            dados["escopo"] = escopo
            dados["banco_ativo"] = banco
            return dados
    finally:
        engine.dispose()


@app.get("/api/evolucao")
def get_evolucao(
    crede_codigo: Optional[int] = Query(default=None),
    id_municipio: Optional[str] = Query(default=None),
):
    engine, banco = _obter_engine()
    try:
        with engine.connect() as conn:
            where_escopo, params = _filtro_escopo_sql(crede_codigo, id_municipio)

            df_serie = pd.read_sql(
                text(
                    f"""
                    SELECT
                        f.ano,
                        SUM(COALESCE(f.escolas_ativas, 0)) AS escolas_ativas,
                        SUM(COALESCE(f.mat_total, 0)) AS mat_total,
                        SUM(COALESCE(f.mat_rede_municipal, 0)) AS mat_rede_municipal,
                        SUM(COALESCE(f.mat_infantil, 0)) AS mat_infantil,
                        SUM(COALESCE(f.mat_fundamental, 0)) AS mat_fundamental,
                        SUM(COALESCE(f.mat_medio, 0)) AS mat_medio,
                        SUM(COALESCE(f.mat_profissional, 0)) AS mat_profissional,
                        SUM(COALESCE(f.mat_eja, 0)) AS mat_eja,
                        AVG(f.pct_tempo_integral) AS pct_tempo_integral,
                        AVG(f.pct_internet_banda_larga) AS pct_internet_banda_larga,
                        AVG(f.pct_agua_potavel) AS pct_agua_potavel,
                        AVG(f.pct_laboratorio_info) AS pct_laboratorio_info,
                        AVG(f.ideb_anos_iniciais) AS ideb_anos_iniciais,
                        AVG(f.ideb_anos_finais) AS ideb_anos_finais,
                        AVG(f.ideb_ensino_medio) AS ideb_ensino_medio,
                        AVG(f.ideb_publica_iniciais) AS ideb_publica_iniciais,
                        AVG(f.ideb_privada_iniciais) AS ideb_privada_iniciais,
                        AVG(f.taxa_abandono_ef) AS taxa_abandono_ef,
                        AVG(f.taxa_abandono_medio) AS taxa_abandono_medio,
                        AVG(f.taxa_distorcao_ef) AS taxa_distorcao_ef,
                        AVG(f.taxa_distorcao_idade_serie) AS taxa_distorcao_idade_serie,
                        CASE
                            WHEN SUM(COALESCE(m.populacao_0_a_17, 0)) > 0
                            THEN (SUM(COALESCE(f.mat_total, 0)) * 100.0) / SUM(COALESCE(m.populacao_0_a_17, 0))
                            ELSE NULL
                        END AS taxa_cobertura_0_a_17
                    FROM fato_educacao_municipio f
                    JOIN dim_municipio m ON m.id_municipio = f.id_municipio
                    WHERE {where_escopo}
                    GROUP BY f.ano
                    ORDER BY f.ano ASC
                    """
                ),
                conn,
                params=params,
            )

            df_esc_serie = pd.read_sql(
                text(
                    f"""
                    SELECT
                        f.ano,
                        CASE
                            WHEN SUM(COALESCE(f.mat_total, 0)) > 0
                            THEN (SUM(COALESCE(f.mat_tempo_integral, 0)) * 100.0) / SUM(COALESCE(f.mat_total, 0))
                            ELSE NULL
                        END AS pct_tempo_integral,
                        AVG(CAST(f.in_internet_banda_larga AS FLOAT)) * 100.0 AS pct_internet_banda_larga,
                        AVG(CAST(f.in_agua_potavel AS FLOAT)) * 100.0 AS pct_agua_potavel,
                        AVG(CAST(f.in_laboratorio_info AS FLOAT)) * 100.0 AS pct_laboratorio_info
                    FROM fato_censo_escola f
                    JOIN dim_municipio m ON m.id_municipio = f.id_municipio
                    WHERE {where_escopo}
                    GROUP BY f.ano
                    """
                ),
                conn,
                params=params,
            )
            if not df_esc_serie.empty:
                df_serie = df_serie.drop(
                    columns=[
                        "pct_tempo_integral",
                        "pct_internet_banda_larga",
                        "pct_agua_potavel",
                        "pct_laboratorio_info",
                    ]
                ).merge(df_esc_serie, on="ano", how="left")

            df_pnad = pd.read_sql(
                text("SELECT ano, taxa_analfabetismo_15_mais_ce AS pnad_analfabetismo_15_mais FROM fato_ibge_pnad_ceara"),
                conn,
            )
            if not df_pnad.empty:
                df_serie = df_serie.merge(df_pnad, on="ano", how="left")
            else:
                df_serie["pnad_analfabetismo_15_mais"] = None

            return {
                "banco_ativo": banco,
                "serie": _df_para_lista(df_serie),
            }
    finally:
        engine.dispose()


@app.get("/api/comparar")
def get_comparar(
    modo: str = Query(default="municipio", pattern="^(municipio|crede)$"),
    ids: Optional[str] = Query(default=None, description="IDs separados por vírgula"),
    ano: Optional[int] = Query(default=None),
):
    engine, banco = _obter_engine()
    try:
        with engine.connect() as conn:
            ano_ref = ano if ano is not None else _ultimo_ano_disponivel(conn)

            # determina o último ano válido de IDEB e de INEP até ano_ref (para anos pares ou sem INEP)
            ano_ideb_ref = conn.execute(
                text(
                    """
                    SELECT MAX(ano) FROM fato_educacao_municipio
                    WHERE ano <= :ano
                      AND (ideb_anos_iniciais IS NOT NULL OR ideb_anos_finais IS NOT NULL OR ideb_ensino_medio IS NOT NULL)
                    """
                ),
                {"ano": ano_ref},
            ).scalar()
            ano_ideb_ref = int(ano_ideb_ref) if ano_ideb_ref is not None else ano_ref

            ano_inep_ref = conn.execute(
                text(
                    """
                    SELECT MAX(ano) FROM fato_educacao_municipio
                    WHERE ano <= :ano
                      AND (taxa_abandono_medio IS NOT NULL OR taxa_distorcao_idade_serie IS NOT NULL)
                    """
                ),
                {"ano": ano_ref},
            ).scalar()
            ano_inep_ref = int(ano_inep_ref) if ano_inep_ref is not None else ano_ref

            if modo == "municipio":
                df_base = pd.read_sql(
                    text(
                        """
                        SELECT
                            m.id_municipio AS id,
                            m.nome_municipio AS nome,
                            m.crede_codigo,
                            m.crede_nome,
                            m.macrorregiao,
                            m.populacao_censo2022,
                            m.populacao_0_a_17,
                            f.escolas_ativas,
                            f.escolas_municipais,
                            f.escolas_estaduais,
                            f.escolas_privadas,
                            f.mat_total,
                            f.mat_rede_municipal,
                            f.mat_infantil,
                            f.mat_fundamental,
                            f.mat_medio,
                            f.mat_profissional,
                            f.mat_eja,
                            f.pct_tempo_integral,
                            f.pct_internet_banda_larga,
                            f.pct_agua_potavel,
                            f.pct_laboratorio_info,
                            f.taxa_cobertura_0_a_17,
                            COALESCE(f.ideb_anos_iniciais, fi.ideb_anos_iniciais) AS ideb_anos_iniciais,
                            COALESCE(f.ideb_anos_finais, fi.ideb_anos_finais) AS ideb_anos_finais,
                            COALESCE(f.ideb_ensino_medio, fi.ideb_ensino_medio) AS ideb_ensino_medio,
                            COALESCE(f.ideb_publica_iniciais, fi.ideb_publica_iniciais) AS ideb_publica_iniciais,
                            COALESCE(f.ideb_privada_iniciais, fi.ideb_privada_iniciais) AS ideb_privada_iniciais,
                            COALESCE(f.taxa_abandono_ef, fn.taxa_abandono_ef) AS taxa_abandono_ef,
                            COALESCE(f.taxa_abandono_medio, fn.taxa_abandono_medio) AS taxa_abandono_medio,
                            COALESCE(f.taxa_distorcao_ef, fn.taxa_distorcao_ef) AS taxa_distorcao_ef,
                            COALESCE(f.taxa_distorcao_idade_serie, fn.taxa_distorcao_idade_serie) AS taxa_distorcao_idade_serie
                        FROM fato_educacao_municipio f
                        JOIN dim_municipio m ON m.id_municipio = f.id_municipio
                        LEFT JOIN fato_educacao_municipio fi
                            ON fi.id_municipio = f.id_municipio AND fi.ano = :ano_ideb
                        LEFT JOIN fato_educacao_municipio fn
                            ON fn.id_municipio = f.id_municipio AND fn.ano = :ano_inep
                        WHERE f.ano = :ano
                        ORDER BY COALESCE(f.ideb_anos_iniciais, fi.ideb_anos_iniciais) DESC, m.nome_municipio ASC
                        """
                    ),
                    conn,
                    params={"ano": ano_ref, "ano_ideb": ano_ideb_ref, "ano_inep": ano_inep_ref},
                )
                df_esc_crede = pd.read_sql(
                    text(
                        """
                        SELECT
                            CAST(m.crede_codigo AS VARCHAR(10)) AS id,
                            CASE
                                WHEN SUM(COALESCE(f.mat_total, 0)) > 0
                                THEN (SUM(COALESCE(f.mat_tempo_integral, 0)) * 100.0) / SUM(COALESCE(f.mat_total, 0))
                                ELSE NULL
                            END AS pct_tempo_integral,
                            AVG(CAST(f.in_internet_banda_larga AS FLOAT)) * 100.0 AS pct_internet_banda_larga,
                            AVG(CAST(f.in_agua_potavel AS FLOAT)) * 100.0 AS pct_agua_potavel,
                            AVG(CAST(f.in_laboratorio_info AS FLOAT)) * 100.0 AS pct_laboratorio_info
                        FROM fato_censo_escola f
                        JOIN dim_municipio m ON m.id_municipio = f.id_municipio
                        WHERE f.ano = :ano AND m.crede_codigo IS NOT NULL
                        GROUP BY m.crede_codigo
                        """
                    ),
                    conn,
                    params={"ano": ano_ref},
                )
                if not df_esc_crede.empty:
                    df_base["id"] = df_base["id"].astype(str).str.strip()
                    df_esc_crede["id"] = df_esc_crede["id"].astype(str).str.strip()
                    df_base = df_base.drop(
                        columns=[
                            "pct_tempo_integral",
                            "pct_internet_banda_larga",
                            "pct_agua_potavel",
                            "pct_laboratorio_info",
                        ]
                    ).merge(df_esc_crede, on="id", how="left")
                lista_ids = (
                    [x.strip().zfill(7) for x in ids.split(",") if x.strip()]
                    if ids
                    else ["2304400", "2312908", "2307304", "2310506"]
                )
            else:
                df_base = pd.read_sql(
                    text(
                        """
                        SELECT
                            CAST(m.crede_codigo AS VARCHAR(10)) AS id,
                            m.crede_nome AS nome,
                            m.crede_codigo,
                            m.crede_nome,
                            MIN(m.macrorregiao) AS macrorregiao,
                            COUNT(DISTINCT m.id_municipio) AS qtd_municipios,
                            SUM(COALESCE(m.populacao_censo2022, 0)) AS populacao_censo2022,
                            SUM(COALESCE(m.populacao_0_a_17, 0)) AS populacao_0_a_17,
                            SUM(COALESCE(f.escolas_ativas, 0)) AS escolas_ativas,
                            SUM(COALESCE(f.escolas_municipais, 0)) AS escolas_municipais,
                            SUM(COALESCE(f.escolas_estaduais, 0)) AS escolas_estaduais,
                            SUM(COALESCE(f.escolas_privadas, 0)) AS escolas_privadas,
                            SUM(COALESCE(f.mat_total, 0)) AS mat_total,
                            SUM(COALESCE(f.mat_rede_municipal, 0)) AS mat_rede_municipal,
                            SUM(COALESCE(f.mat_infantil, 0)) AS mat_infantil,
                            SUM(COALESCE(f.mat_fundamental, 0)) AS mat_fundamental,
                            SUM(COALESCE(f.mat_medio, 0)) AS mat_medio,
                            SUM(COALESCE(f.mat_profissional, 0)) AS mat_profissional,
                            SUM(COALESCE(f.mat_eja, 0)) AS mat_eja,
                            AVG(f.pct_tempo_integral) AS pct_tempo_integral,
                            AVG(f.pct_internet_banda_larga) AS pct_internet_banda_larga,
                            AVG(f.pct_agua_potavel) AS pct_agua_potavel,
                            AVG(f.pct_laboratorio_info) AS pct_laboratorio_info,
                            CASE
                                WHEN SUM(COALESCE(m.populacao_0_a_17, 0)) > 0
                                THEN (SUM(COALESCE(f.mat_total, 0)) * 100.0) / SUM(COALESCE(m.populacao_0_a_17, 0))
                                ELSE NULL
                            END AS taxa_cobertura_0_a_17,
                            AVG(COALESCE(f.ideb_anos_iniciais, fi.ideb_anos_iniciais)) AS ideb_anos_iniciais,
                            AVG(COALESCE(f.ideb_anos_finais, fi.ideb_anos_finais)) AS ideb_anos_finais,
                            AVG(COALESCE(f.ideb_ensino_medio, fi.ideb_ensino_medio)) AS ideb_ensino_medio,
                            AVG(COALESCE(f.ideb_publica_iniciais, fi.ideb_publica_iniciais)) AS ideb_publica_iniciais,
                            AVG(COALESCE(f.ideb_privada_iniciais, fi.ideb_privada_iniciais)) AS ideb_privada_iniciais,
                            AVG(COALESCE(f.taxa_abandono_ef, fn.taxa_abandono_ef)) AS taxa_abandono_ef,
                            AVG(COALESCE(f.taxa_abandono_medio, fn.taxa_abandono_medio)) AS taxa_abandono_medio,
                            AVG(COALESCE(f.taxa_distorcao_ef, fn.taxa_distorcao_ef)) AS taxa_distorcao_ef,
                            AVG(COALESCE(f.taxa_distorcao_idade_serie, fn.taxa_distorcao_idade_serie)) AS taxa_distorcao_idade_serie
                        FROM fato_educacao_municipio f
                        JOIN dim_municipio m ON m.id_municipio = f.id_municipio
                        LEFT JOIN fato_educacao_municipio fi
                            ON fi.id_municipio = f.id_municipio AND fi.ano = :ano_ideb
                        LEFT JOIN fato_educacao_municipio fn
                            ON fn.id_municipio = f.id_municipio AND fn.ano = :ano_inep
                        WHERE f.ano = :ano AND m.crede_codigo IS NOT NULL
                        GROUP BY m.crede_codigo, m.crede_nome
                        ORDER BY AVG(COALESCE(f.ideb_anos_iniciais, fi.ideb_anos_iniciais)) DESC, m.crede_codigo ASC
                        """
                    ),
                    conn,
                    params={"ano": ano_ref, "ano_ideb": ano_ideb_ref, "ano_inep": ano_inep_ref},
                )
                df_esc_crede = pd.read_sql(
                    text(
                        """
                        SELECT
                            CAST(m.crede_codigo AS VARCHAR(10)) AS id,
                            CASE
                                WHEN SUM(COALESCE(f.mat_total, 0)) > 0
                                THEN (SUM(COALESCE(f.mat_tempo_integral, 0)) * 100.0) / SUM(COALESCE(f.mat_total, 0))
                                ELSE NULL
                            END AS pct_tempo_integral,
                            AVG(CAST(f.in_internet_banda_larga AS FLOAT)) * 100.0 AS pct_internet_banda_larga,
                            AVG(CAST(f.in_agua_potavel AS FLOAT)) * 100.0 AS pct_agua_potavel,
                            AVG(CAST(f.in_laboratorio_info AS FLOAT)) * 100.0 AS pct_laboratorio_info
                        FROM fato_censo_escola f
                        JOIN dim_municipio m ON m.id_municipio = f.id_municipio
                        WHERE f.ano = :ano AND m.crede_codigo IS NOT NULL
                        GROUP BY m.crede_codigo
                        """
                    ),
                    conn,
                    params={"ano": ano_ref},
                )
                if not df_esc_crede.empty:
                    df_base["id"] = df_base["id"].astype(str).str.strip()
                    df_esc_crede["id"] = df_esc_crede["id"].astype(str).str.strip()
                    df_base = df_base.drop(
                        columns=[
                            "pct_tempo_integral",
                            "pct_internet_banda_larga",
                            "pct_agua_potavel",
                            "pct_laboratorio_info",
                        ]
                    ).merge(df_esc_crede, on="id", how="left")
                lista_ids = (
                    [x.strip() for x in ids.split(",") if x.strip()]
                    if ids
                    else ["0", "6", "14", "19"]
                )

            df_base["id"] = df_base["id"].astype(str).str.strip()
            ranking = _df_para_lista(df_base)
            # preserva a ordem dos IDs selecionados pelo usuário
            mapa_por_id = {item["id"]: item for item in ranking}
            selecionados = [mapa_por_id[i] for i in lista_ids if i in mapa_por_id][:5]

            return {
                "banco_ativo": banco,
                "ano": ano_ref,
                "modo": modo,
                "ano_ideb_referencia": ano_ideb_ref,
                "ano_inep_referencia": ano_inep_ref,
                "itens": selecionados,
                "ranking": ranking,
            }
    finally:
        engine.dispose()


@app.get("/api/escolas")
def get_escolas(
    id_municipio: str = Query(..., description="Código IBGE 7 dígitos do município"),
    ano: Optional[int] = Query(default=None),
    rede: Optional[str] = Query(default=None),
    localizacao: Optional[str] = Query(default=None),
    busca: Optional[str] = Query(default=None),
):
    engine, banco = _obter_engine()
    cod_mun = str(id_municipio).strip().zfill(7)
    try:
        with engine.connect() as conn:
            ano_ref = ano if ano is not None else _ultimo_ano_disponivel(conn)
            row_m = conn.execute(
                text("SELECT nome_municipio, crede_nome FROM dim_municipio WHERE id_municipio = :id"),
                {"id": cod_mun},
            ).fetchone()
            if not row_m:
                raise HTTPException(status_code=404, detail=f"Município {cod_mun} não encontrado.")

            df = pd.read_sql(
                text(
                    """
                    SELECT
                        e.id_escola,
                        e.nome_escola,
                        e.dependencia_adm,
                        e.localizacao,
                        f.ano,
                        f.mat_total,
                        f.mat_infantil,
                        f.mat_fundamental,
                        f.mat_medio,
                        f.mat_profissional,
                        f.mat_eja,
                        f.mat_tempo_integral,
                        f.qtd_docentes,
                        f.in_internet_banda_larga,
                        f.in_agua_potavel,
                        f.in_esgoto_rede_publica,
                        f.in_laboratorio_info,
                        f.in_biblioteca
                    FROM fato_censo_escola f
                    JOIN dim_escola e ON e.id_escola = f.id_escola
                    WHERE f.id_municipio = :id_municipio AND f.ano = :ano
                    ORDER BY f.mat_total DESC, e.nome_escola ASC
                    """
                ),
                conn,
                params={"id_municipio": cod_mun, "ano": ano_ref},
            )
    finally:
        engine.dispose()

    redes_disponiveis = sorted(df["dependencia_adm"].dropna().unique().tolist()) if not df.empty else []
    localizacoes_disponiveis = sorted(df["localizacao"].dropna().unique().tolist()) if not df.empty else []

    df_filtrado = df.copy()
    if rede:
        df_filtrado = df_filtrado[df_filtrado["dependencia_adm"].str.lower() == rede.strip().lower()]
    if localizacao:
        df_filtrado = df_filtrado[df_filtrado["localizacao"].str.lower() == localizacao.strip().lower()]
    if busca:
        termo = busca.strip().lower()
        df_filtrado = df_filtrado[
            df_filtrado["nome_escola"].str.lower().str.contains(termo, na=False)
            | df_filtrado["id_escola"].astype(str).str.contains(termo, na=False)
        ]

    escolas = _df_para_lista(df_filtrado)
    resumo = {
        "total_escolas": len(df_filtrado),
        "total_matriculas": int(df_filtrado["mat_total"].fillna(0).sum()) if not df_filtrado.empty else 0,
        "total_docentes": int(df_filtrado["qtd_docentes"].fillna(0).sum()) if not df_filtrado.empty else 0,
        "pct_internet": _limpar_valor(df_filtrado["in_internet_banda_larga"].mean() * 100)
        if not df_filtrado.empty
        else None,
        "pct_lab_info": _limpar_valor(df_filtrado["in_laboratorio_info"].mean() * 100)
        if not df_filtrado.empty
        else None,
        "pct_biblioteca": _limpar_valor(df_filtrado["in_biblioteca"].mean() * 100)
        if not df_filtrado.empty
        else None,
    }

    return {
        "banco_ativo": banco,
        "ano": ano_ref,
        "id_municipio": cod_mun,
        "nome_municipio": row_m[0],
        "crede_nome": row_m[1],
        "redes_disponiveis": redes_disponiveis,
        "localizacoes_disponiveis": localizacoes_disponiveis,
        "resumo": resumo,
        "escolas": escolas,
    }


@app.get("/api/verificar-novos-dados")
def verificar_novos_dados():
    script_path = os.path.join(SCRIPTS_DIR, "verificar_dados_novos.py")
    if not os.path.exists(script_path):
        raise HTTPException(status_code=500, detail="Script verificar_dados_novos.py não encontrado.")

    try:
        proc = subprocess.run(
            [sys.executable, script_path],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            timeout=90,
        )
        saida = (proc.stdout or "").strip()
        if not saida:
            return {
                "status": "erro_execucao",
                "tem_novidades": False,
                "mensagem": "Não houve retorno do verificador de dados.",
                "detalhe_erro": (proc.stderr or "")[-800:],
            }
        # extrai o bloco JSON mesmo se houver algum texto antes
        inicio_json = saida.find("{")
        if inicio_json != -1:
            saida = saida[inicio_json:]
        return json.loads(saida)
    except subprocess.TimeoutExpired:
        return {
            "status": "timeout",
            "tem_novidades": False,
            "mensagem": "A consulta ao BigQuery excedeu o tempo limite. Tente novamente mais tarde.",
        }
    except Exception as exc:
        return {
            "status": "erro_execucao",
            "tem_novidades": False,
            "mensagem": f"Falha ao executar a verificação: {exc}",
        }


@app.post("/api/atualizar-dados")
def atualizar_dados():
    if not _atualizacao_lock.acquire(blocking=False):
        raise HTTPException(
            status_code=409,
            detail="Já existe uma atualização do pipeline ETL em andamento. Aguarde a conclusão.",
        )

    pipeline = [
        ("ETL Principal (Censo Escolar + IDEB)", "scripts/etl_educacao.py"),
        ("ETL Complementar (CREDEs + IBGE + INEP + PNAD)", "scripts/etl_complementar.py"),
        ("Auditoria de Qualidade", "scripts/auditoria_qualidade.py"),
        ("Sincronização PostgreSQL", "scripts/migrar_para_postgres.py"),
    ]

    etapas = []
    inicio_total = time.time()
    sucesso_geral = True

    try:
        for titulo, caminho_rel in pipeline:
            caminho_abs = os.path.join(PROJECT_ROOT, caminho_rel)
            t0 = time.time()
            try:
                proc = subprocess.run(
                    [sys.executable, caminho_abs],
                    cwd=PROJECT_ROOT,
                    capture_output=True,
                    text=True,
                    timeout=600,
                )
                duracao = round(time.time() - t0, 2)
                ok = proc.returncode == 0
                etapas.append(
                    {
                        "etapa": titulo,
                        "script": caminho_rel,
                        "ok": ok,
                        "returncode": proc.returncode,
                        "duracao_s": duracao,
                        "stdout": (proc.stdout or "")[-2000:],
                        "stderr": (proc.stderr or "")[-1000:] if not ok else "",
                    }
                )
                if not ok:
                    sucesso_geral = False
                    break
            except subprocess.TimeoutExpired:
                sucesso_geral = False
                etapas.append(
                    {
                        "etapa": titulo,
                        "script": caminho_rel,
                        "ok": False,
                        "returncode": -1,
                        "duracao_s": round(time.time() - t0, 2),
                        "stdout": "",
                        "stderr": "Tempo limite excedido (10 minutos).",
                    }
                )
                break

        relatorio = ""
        if os.path.exists(REPORT_PATH):
            with open(REPORT_PATH, "r", encoding="utf-8") as f:
                relatorio = f.read()

        return {
            "status": "ok" if sucesso_geral else "erro",
            "sucesso": sucesso_geral,
            "duracao_total_s": round(time.time() - inicio_total, 2),
            "finalizado_em": datetime.now().isoformat(timespec="seconds"),
            "etapas": etapas,
            "relatorio_qualidade": relatorio,
            "mensagem": (
                "Base atualizada e auditada com sucesso."
                if sucesso_geral
                else "A atualização foi interrompida em uma das etapas. Confira o log abaixo."
            ),
        }
    finally:
        _atualizacao_lock.release()


@app.get("/api/relatorio-qualidade")
def get_relatorio_qualidade():
    if not os.path.exists(REPORT_PATH):
        raise HTTPException(status_code=404, detail="Relatório de qualidade ainda não gerado.")
    with open(REPORT_PATH, "r", encoding="utf-8") as f:
        conteudo = f.read()
    mtime = datetime.fromtimestamp(os.path.getmtime(REPORT_PATH)).isoformat(timespec="seconds")
    return {"atualizado_em": mtime, "relatorio": conteudo}
