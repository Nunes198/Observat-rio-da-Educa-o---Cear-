import os
import pandas as pd
from sqlalchemy import create_engine, text

SCHEMA_PATH = "sql/schema_educacao.sql"


def _carregar_env(caminho: str = ".env") -> None:
    """Carrega variáveis simples de um arquivo .env local, se existir."""
    if not os.path.exists(caminho):
        return
    with open(caminho, "r", encoding="utf-8") as f:
        for linha in f:
            linha = linha.strip()
            if not linha or linha.startswith("#") or "=" not in linha:
                continue
            chave, valor = linha.split("=", 1)
            chave = chave.strip()
            valor = valor.strip().strip('"').strip("'")
            os.environ.setdefault(chave, valor)


_carregar_env()

DEFAULT_USER = os.getenv("USER", "postgres")
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    f"postgresql+psycopg2://{DEFAULT_USER}@localhost:5432/observatorio_ce",
)
BILLING_PROJECT_ID = os.getenv("BILLING_PROJECT_ID", "gen-lang-client-0785544446")


def get_engine():
    """Retorna uma engine SQLAlchemy conectada ao PostgreSQL."""
    return create_engine(DATABASE_URL)


def _executar_sql_arquivo(conn, caminho: str) -> None:
    with open(caminho, "r", encoding="utf-8") as f:
        linhas = [l for l in f if not l.strip().startswith("--")]
    conteudo = "".join(linhas)
    for stmt in conteudo.split(";"):
        stmt = stmt.strip()
        if stmt:
            conn.execute(text(stmt))


def aplicar_schema(engine, schema_path: str = SCHEMA_PATH, recriar: bool = False) -> None:
    """Cria as tabelas no PostgreSQL a partir do schema SQL oficial."""
    with engine.begin() as conn:
        if recriar:
            for tabela in [
                "fato_censo_escola",
                "fato_educacao_municipio",
                "dim_escola",
                "dim_municipio",
                "fato_ibge_pnad_ceara",
            ]:
                conn.execute(text(f"DROP TABLE IF EXISTS {tabela} CASCADE"))
        _executar_sql_arquivo(conn, schema_path)


def _tipos_colunas_tabela(conn, nome_tabela: str) -> dict:
    res = conn.execute(
        text(
            """
            SELECT column_name, data_type
            FROM information_schema.columns
            WHERE table_schema = 'public' AND table_name = :tabela
            ORDER BY ordinal_position
            """
        ),
        {"tabela": nome_tabela},
    )
    return {row[0]: row[1] for row in res}


def _preparar_dataframe(df: pd.DataFrame, tipos_pg: dict, nome_tabela: str) -> pd.DataFrame:
    cols_extras = [c for c in df.columns if c not in tipos_pg]
    if cols_extras:
        print(f"[aviso] {nome_tabela}: colunas fora do schema ignoradas: {cols_extras}")

    cols_validas = [c for c in df.columns if c in tipos_pg]
    df_carga = df[cols_validas].copy()

    # garante tipo inteiro anulável em colunas inteiras do Postgres (evita enviar 1.0 pra SMALLINT/INTEGER)
    for col in cols_validas:
        if tipos_pg[col] in ("smallint", "integer", "bigint"):
            df_carga[col] = pd.to_numeric(df_carga[col], errors="coerce").round().astype("Int64")

    return df_carga


def substituir_tabela(engine, df: pd.DataFrame, nome_tabela: str, limpar: bool = True) -> int:
    """Limpa e recarrega uma tabela mantendo PKs, FKs e índices intactos."""
    with engine.begin() as conn:
        tipos_pg = _tipos_colunas_tabela(conn, nome_tabela)
        df_carga = _preparar_dataframe(df, tipos_pg, nome_tabela)

        if limpar:
            conn.execute(text(f"DELETE FROM {nome_tabela}"))
        df_carga.to_sql(
            nome_tabela,
            conn,
            if_exists="append",
            index=False,
            chunksize=1000,
            method="multi",
        )
        return len(df_carga)


def upsert_dim_municipio(engine, df: pd.DataFrame) -> int:
    """Atualiza dim_municipio via UPSERT sem quebrar FKs de outras tabelas."""
    with engine.begin() as conn:
        tipos_pg = _tipos_colunas_tabela(conn, "dim_municipio")
        df_carga = _preparar_dataframe(df, tipos_pg, "dim_municipio")
        cols_validas = list(df_carga.columns)

        # converte NA/NaN pra None e tipos numpy pra tipos nativos do Python
        registros = [
            {
                k: (None if pd.isna(v) else (v.item() if hasattr(v, "item") else v))
                for k, v in row.items()
            }
            for row in df_carga.to_dict(orient="records")
        ]
        if not registros:
            return 0

        cols_sql = ", ".join(cols_validas)
        params_sql = ", ".join(f":{c}" for c in cols_validas)
        updates_sql = ", ".join(
            f"{c} = EXCLUDED.{c}" for c in cols_validas if c != "id_municipio"
        )
        sql = text(
            f"""
            INSERT INTO dim_municipio ({cols_sql})
            VALUES ({params_sql})
            ON CONFLICT (id_municipio) DO UPDATE SET {updates_sql}
            """
        )
        conn.execute(sql, registros)
        return len(registros)
