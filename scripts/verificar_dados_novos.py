import contextlib
import io
import json
import os
import socket
import sqlite3
import sys
import warnings
from datetime import datetime
from typing import Any, Dict, Optional, Tuple

from sqlalchemy import create_engine, text

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from db_config import BILLING_PROJECT_ID, DATABASE_URL

SQLITE_FALLBACK_PATH = os.path.join(PROJECT_ROOT, "data", "processed", "observatorio_educacao.db")


def _obter_max_anos_locais() -> Tuple[str, Dict[str, Optional[int]]]:
    """Lê o último ano disponível localmente no PostgreSQL (ou SQLite como fallback)."""
    queries = {
        "censo_escolar": "SELECT MAX(ano) FROM fato_educacao_municipio",
        "ideb": (
            "SELECT MAX(ano) FROM fato_educacao_municipio "
            "WHERE ideb_anos_iniciais IS NOT NULL "
            "   OR ideb_anos_finais IS NOT NULL "
            "   OR ideb_ensino_medio IS NOT NULL"
        ),
        "pnad": "SELECT MAX(ano) FROM fato_ibge_pnad_ceara",
    }

    # tenta PostgreSQL primeiro
    try:
        engine = create_engine(DATABASE_URL, connect_args={"connect_timeout": 3})
        with engine.connect() as conn:
            anos = {}
            for chave, sql in queries.items():
                val = conn.execute(text(sql)).scalar()
                anos[chave] = int(val) if val is not None else None
        engine.dispose()
        return "postgresql", anos
    except Exception:
        pass

    # fallback automático para SQLite
    if not os.path.exists(SQLITE_FALLBACK_PATH):
        return "indisponivel", {k: None for k in queries}

    conn = sqlite3.connect(SQLITE_FALLBACK_PATH)
    try:
        anos = {}
        for chave, sql in queries.items():
            row = conn.execute(sql).fetchone()
            anos[chave] = int(row[0]) if row and row[0] is not None else None
        return "sqlite", anos
    finally:
        conn.close()


def _tem_acesso_rede(host: str = "bigquery.googleapis.com", porta: int = 443, timeout: float = 3.0) -> bool:
    try:
        with socket.create_connection((host, porta), timeout=timeout):
            return True
    except OSError:
        return False


def _tem_credenciais_google() -> bool:
    """Verifica se há credenciais locais configuradas para evitar travar pedindo login no navegador."""
    caminhos = [
        os.environ.get("GOOGLE_APPLICATION_CREDENTIALS", ""),
        os.path.expanduser("~/.config/gcloud/application_default_credentials.json"),
        os.path.expanduser("~/.basedosdados/credentials"),
        os.path.expanduser("~/.config/pydata/pydata_google_credentials.json"),
    ]
    for caminho in caminhos:
        if caminho and os.path.exists(caminho):
            return True
    return False


def _consultar_max_anos_remotos(billing_id: str) -> Dict[str, Optional[int]]:
    """Consulta apenas o maior ano de cada tabela oficial no BigQuery."""
    import basedosdados as bd

    queries_bq = {
        "censo_escolar": (
            "SELECT MAX(CAST(ano AS INT64)) AS max_ano "
            "FROM `basedosdados.br_inep_censo_escolar.escola` "
            "WHERE sigla_uf = 'CE'"
        ),
        "ideb": (
            "SELECT MAX(CAST(ano AS INT64)) AS max_ano "
            "FROM `basedosdados.br_inep_ideb.municipio` "
            "WHERE sigla_uf = 'CE'"
        ),
        "pnad": (
            "SELECT MAX(CAST(ano AS INT64)) AS max_ano "
            "FROM `basedosdados.br_ibge_pnadc.microdados` "
            "WHERE sigla_uf = 'CE' AND trimestre = 2"
        ),
    }

    resultados: Dict[str, Optional[int]] = {}
    # silencia barras de progresso e avisos da basedosdados para manter o stdout limpo em JSON
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for chave, sql in queries_bq.items():
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
                df = bd.read_sql(sql, billing_project_id=billing_id)
            if df is not None and not df.empty and df["max_ano"].iloc[0] is not None:
                resultados[chave] = int(df["max_ano"].iloc[0])
            else:
                resultados[chave] = None
    return resultados


def verificar_dados_novos(billing_id: str = BILLING_PROJECT_ID) -> Dict[str, Any]:
    """Compara o último ano local com as tabelas oficiais do INEP e IBGE no BigQuery."""
    banco_local, anos_locais = _obter_max_anos_locais()
    nomes_fontes = {
        "censo_escolar": "Censo Escolar (INEP)",
        "ideb": "IDEB Municipal (INEP)",
        "pnad": "PNAD Contínua (IBGE)",
    }

    ultimo_local_geral = max((a for a in anos_locais.values() if a is not None), default=None)
    agora = datetime.now().isoformat(timespec="seconds")

    if not _tem_acesso_rede():
        return {
            "status": "offline",
            "banco_local": banco_local,
            "tem_novidades": False,
            "ultimo_ano_local": ultimo_local_geral,
            "ultimo_ano_remoto": None,
            "fontes": {
                k: {
                    "nome": nomes_fontes[k],
                    "ultimo_ano_local": anos_locais.get(k),
                    "ultimo_ano_remoto": None,
                    "tem_novidades": False,
                }
                for k in nomes_fontes
            },
            "verificado_em": agora,
            "mensagem": (
                "Não foi possível conectar ao BigQuery (ambiente offline ou sem acesso externo). "
                f"A base local ({banco_local}) segue disponível até {ultimo_local_geral}."
            ),
        }

    if not _tem_credenciais_google():
        return {
            "status": "sem_autenticacao",
            "banco_local": banco_local,
            "tem_novidades": False,
            "ultimo_ano_local": ultimo_local_geral,
            "ultimo_ano_remoto": None,
            "fontes": {
                k: {
                    "nome": nomes_fontes[k],
                    "ultimo_ano_local": anos_locais.get(k),
                    "ultimo_ano_remoto": None,
                    "tem_novidades": False,
                }
                for k in nomes_fontes
            },
            "verificado_em": agora,
            "mensagem": (
                "Nenhuma sessão Google/gcloud ativa encontrada neste ambiente. "
                "Autentique sua conta Google (gcloud auth application-default login) para consultar o BigQuery."
            ),
        }

    try:
        anos_remotos = _consultar_max_anos_remotos(billing_id)
    except Exception as exc:
        return {
            "status": "erro_consulta",
            "banco_local": banco_local,
            "tem_novidades": False,
            "ultimo_ano_local": ultimo_local_geral,
            "ultimo_ano_remoto": None,
            "fontes": {
                k: {
                    "nome": nomes_fontes[k],
                    "ultimo_ano_local": anos_locais.get(k),
                    "ultimo_ano_remoto": None,
                    "tem_novidades": False,
                }
                for k in nomes_fontes
            },
            "verificado_em": agora,
            "detalhe_erro": str(exc),
            "mensagem": (
                "Não foi possível consultar as fontes oficiais no BigQuery agora "
                "(verifique sua sessão gcloud ou o BILLING_PROJECT_ID)."
            ),
        }

    fontes_detalhe = {}
    fontes_com_novidade = []
    for chave, nome in nomes_fontes.items():
        local_ano = anos_locais.get(chave)
        remoto_ano = anos_remotos.get(chave)
        novidade = remoto_ano is not None and (local_ano is None or remoto_ano > local_ano)
        if novidade:
            fontes_com_novidade.append(f"{nome} ({remoto_ano})")
        fontes_detalhe[chave] = {
            "nome": nome,
            "ultimo_ano_local": local_ano,
            "ultimo_ano_remoto": remoto_ano,
            "tem_novidades": novidade,
        }

    ultimo_remoto_geral = max((a for a in anos_remotos.values() if a is not None), default=None)
    tem_novidades = len(fontes_com_novidade) > 0

    if tem_novidades:
        mensagem = (
            "Há dados novos disponíveis nas fontes oficiais: "
            + ", ".join(fontes_com_novidade)
            + ". Clique em 'Atualizar Dados' para sincronizar a base local."
        )
    else:
        mensagem = (
            f"A base local ({banco_local}) já está na última versão oficial disponível "
            f"(até {ultimo_local_geral}) para Censo Escolar, IDEB e PNAD Contínua."
        )

    return {
        "status": "ok",
        "banco_local": banco_local,
        "tem_novidades": tem_novidades,
        "ultimo_ano_local": ultimo_local_geral,
        "ultimo_ano_remoto": ultimo_remoto_geral,
        "fontes": fontes_detalhe,
        "verificado_em": agora,
        "mensagem": mensagem,
    }


if __name__ == "__main__":
    diagnostico = verificar_dados_novos()
    print(json.dumps(diagnostico, ensure_ascii=False, indent=2))
