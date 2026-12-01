import pandas as pd
from sqlalchemy import text
from db_config import get_engine

REPORT_PATH = "data/processed/relatorio_qualidade_dados.txt"


def executar_auditoria():
    engine = get_engine()
    linhas_relatorio = []

    def log(texto=""):
        print(texto)
        linhas_relatorio.append(texto)

    log("=" * 75)
    log("RELATÓRIO DE AUDITORIA E QUALIDADE DE DADOS - OBSERVATÓRIO EDUCAÇÃO CE")
    log("BANCO: PostgreSQL")
    log("=" * 75)

    with engine.connect() as conn:
        # conta quantos registros cada tabela tem no schema public
        tabelas = [
            r[0]
            for r in conn.execute(
                text(
                    """
                    SELECT tablename
                    FROM pg_tables
                    WHERE schemaname = 'public'
                    ORDER BY tablename
                    """
                )
            )
        ]

        log("\n[1] VOLUMETRIA DAS TABELAS NO POSTGRESQL")
        for tab in tabelas:
            qtd = conn.execute(text(f"SELECT COUNT(*) FROM {tab}")).scalar()
            log(f"  - {tab:<28}: {qtd:>8,} registros")

        # checa duplicatas nas chaves e registros órfãos
        log("\n[2] INTEGRIDADE DE CHAVES PRIMÁRIAS E REFERENCIAIS")
        dim_mun = pd.read_sql("SELECT * FROM dim_municipio", conn)
        dim_esc = pd.read_sql("SELECT * FROM dim_escola", conn)
        fato_mun = pd.read_sql("SELECT * FROM fato_educacao_municipio", conn)
        fato_esc = pd.read_sql("SELECT * FROM fato_censo_escola", conn)

    dup_mun = dim_mun["id_municipio"].duplicated().sum()
    dup_esc = dim_esc["id_escola"].duplicated().sum()
    dup_fato_mun = fato_mun.duplicated(subset=["ano", "id_municipio"]).sum()
    dup_fato_esc = fato_esc.duplicated(subset=["ano", "id_escola"]).sum()

    orfaos_fato_mun = (~fato_mun["id_municipio"].isin(dim_mun["id_municipio"])).sum()
    orfaos_dim_esc = (~dim_esc["id_municipio"].isin(dim_mun["id_municipio"])).sum()
    orfaos_fato_esc = (~fato_esc["id_escola"].isin(dim_esc["id_escola"])).sum()

    log(f"  - Duplicatas em dim_municipio (id_municipio)         : {dup_mun}")
    log(f"  - Duplicatas em dim_escola (id_escola)               : {dup_esc}")
    log(f"  - Duplicatas em fato_educacao_municipio (ano, mun)   : {dup_fato_mun}")
    log(f"  - Duplicatas em fato_censo_escola (ano, escola)      : {dup_fato_esc}")
    log(f"  - Órfãos fato_educacao_municipio -> dim_municipio    : {orfaos_fato_mun}")
    log(f"  - Órfãos dim_escola -> dim_municipio                 : {orfaos_dim_esc}")
    log(f"  - Órfãos fato_censo_escola -> dim_escola             : {orfaos_fato_esc}")

    # confere se todos os 184 municípios têm CREDE e população
    log("\n[3] COBERTURA TERRITORIAL (184 MUNICÍPIOS DO CEARÁ)")
    sem_crede = dim_mun[dim_mun["crede_codigo"].isna()]
    sem_pop = dim_mun[dim_mun["populacao_censo2022"].isna()]
    log(f"  - Total de municípios únicos                         : {len(dim_mun)}")
    log(f"  - Municípios sem CREDE atribuída                     : {len(sem_crede)}")
    log(f"  - Municípios sem População IBGE 2022                 : {len(sem_pop)}")
    if not sem_crede.empty:
        log("    > Municípios sem CREDE:")
        for _, r in sem_crede.iterrows():
            log(f"      * {r['id_municipio']} - {r['nome_municipio']}")

    # percentual de preenchimento de cada coluna por ano
    log("\n[4] COMPLETUDE DE INDICADORES POR ANO (% PREENCHIDO NOS 184 MUNICÍPIOS)")
    cols_check = [
        "mat_total",
        "pct_tempo_integral",
        "pct_internet_banda_larga",
        "taxa_cobertura_0_a_17",
        "ideb_anos_iniciais",
        "ideb_anos_finais",
        "ideb_ensino_medio",
        "taxa_abandono_ef",
        "taxa_abandono_medio",
        "taxa_distorcao_ef",
        "taxa_distorcao_idade_serie",
    ]
    completude = (
        fato_mun.groupby("ano")[cols_check]
        .apply(lambda g: (g.notna().mean() * 100).round(1))
    )
    log(completude.to_string())

    # checagens básicas dos intervalos e consistência dos números
    log("\n[5] VALIDAÇÃO DE DOMÍNIO E REGRAS DE NEGÓCIO")
    mat_negativa = (fato_mun["mat_total"] < 0).sum()
    soma_etapas = (
        fato_mun["mat_infantil"]
        + fato_mun["mat_fundamental"]
        + fato_mun["mat_medio"]
        + fato_mun["mat_profissional"]
        + fato_mun["mat_eja"]
    )
    # educação especial exclusiva às vezes deixa a soma das etapas diferente do total
    divergencia_etapas = (soma_etapas > fato_mun["mat_total"] * 1.15).sum()
    pct_fora_intervalo = (
        (fato_mun["pct_internet_banda_larga"] < 0)
        | (fato_mun["pct_internet_banda_larga"] > 100)
    ).sum()
    ideb_fora_intervalo = (
        (fato_mun["ideb_anos_iniciais"] < 0)
        | (fato_mun["ideb_anos_iniciais"] > 10)
    ).sum()
    abandono_fora = (
        (fato_mun["taxa_abandono_medio"] < 0)
        | (fato_mun["taxa_abandono_medio"] > 100)
    ).sum()

    log(f"  - Registros com matrícula negativa                   : {mat_negativa}")
    log(f"  - Soma de etapas > 115% da matrícula total           : {divergencia_etapas}")
    log(f"  - Percentual de internet fora de [0, 100]            : {pct_fora_intervalo}")
    log(f"  - Nota IDEB fora da escala [0, 10]                   : {ideb_fora_intervalo}")
    log(f"  - Taxa de abandono EM fora de [0, 100]               : {abandono_fora}")

    # médias anuais no estado
    log("\n[6] ESTATÍSTICAS DESCRITIVAS - MÉDIA DOS 184 MUNICÍPIOS POR ANO")
    resumo_anual = (
        fato_mun.groupby("ano")
        .agg(
            total_matriculas_ce=("mat_total", "sum"),
            media_tempo_integral_pct=("pct_tempo_integral", "mean"),
            media_internet_pct=("pct_internet_banda_larga", "mean"),
            media_ideb_ai=("ideb_anos_iniciais", "mean"),
            media_ideb_af=("ideb_anos_finais", "mean"),
            media_ideb_em=("ideb_ensino_medio", "mean"),
            media_abandono_em=("taxa_abandono_medio", "mean"),
        )
        .round(2)
    )
    log(resumo_anual.to_string())

    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        f.write("\n".join(linhas_relatorio))

    print(f"\nRelatório salvo com sucesso em: {REPORT_PATH}")


if __name__ == "__main__":
    executar_auditoria()
