import os
import pandas as pd
from db_config import SCHEMA_PATH, aplicar_schema, get_engine, substituir_tabela

PROCESSED_DIR = "data/processed"

ORDEM_CARGA = [
    ("dim_municipio", "dim_municipio.csv"),
    ("dim_escola", "dim_escola.csv"),
    ("fato_educacao_municipio", "fato_educacao_municipio.csv"),
    ("fato_censo_escola", "fato_censo_escola.csv"),
    ("fato_ibge_pnad_ceara", "fato_ibge_pnad_ceara.csv"),
]


def carregar_csvs_para_postgres():
    """Recria o schema no PostgreSQL e carrega todas as tabelas a partir dos CSVs."""
    engine = get_engine()
    aplicar_schema(engine, schema_path=SCHEMA_PATH, recriar=True)

    for tabela, arquivo in ORDEM_CARGA:
        caminho = os.path.join(PROCESSED_DIR, arquivo)
        if not os.path.exists(caminho):
            print(f"[aviso] {caminho} não encontrado, pulando {tabela}.")
            continue

        df = pd.read_csv(caminho, dtype={"id_municipio": str, "id_escola": str})
        if "id_municipio" in df.columns:
            df["id_municipio"] = df["id_municipio"].astype(str).str.strip().str.zfill(7)
        if "id_escola" in df.columns:
            df["id_escola"] = df["id_escola"].astype(str).str.strip().str.zfill(8)

        qtd = substituir_tabela(engine, df, tabela)
        print(f"[OK] {tabela}: {qtd} registros carregados no PostgreSQL.")

    print("\nCarga concluída no PostgreSQL!")


if __name__ == "__main__":
    carregar_csvs_para_postgres()
