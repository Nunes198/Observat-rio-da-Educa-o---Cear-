# Observatório do Ceará - Módulo de Educação

Sistema de ETL, API e painel web para consultar dados educacionais dos 184 municípios do Ceará (2019 a 2025+) usando as bases públicas da Base dos Dados (BigQuery).

Os dados ficam salvos no PostgreSQL (`observatorio_ce`), com fallback automático para o SQLite local (`data/processed/observatorio_educacao.db`) e backup em CSV na pasta `data/processed/`. A chave de integração entre módulos é o `id_municipio` (código IBGE de 7 dígitos).

## O que tem no projeto

- `sql/schema_educacao.sql`: estrutura das 5 tabelas (`dim_municipio`, `dim_escola`, `fato_censo_escola`, `fato_educacao_municipio` e `fato_ibge_pnad_ceara`).
- `scripts/db_config.py`: configuração de conexão com PostgreSQL (via `.env` ou padrão local) e helpers de carga.
- `scripts/etl_educacao.py`: extrai municípios, Censo Escolar (escolas ativas) e IDEB inicial do BigQuery.
- `scripts/etl_complementar.py`: adiciona CREDEs/SEFOR, população do Censo 2022, IDEB por rede, taxas de abandono/distorção do INEP e analfabetismo da PNAD.
- `scripts/auditoria_qualidade.py`: valida duplicatas, chaves estrangeiras, completude e gera `data/processed/relatorio_qualidade_dados.txt`.
- `scripts/migrar_para_postgres.py`: recarrega o PostgreSQL a partir dos CSVs de `data/processed/`.
- `scripts/verificar_dados_novos.py`: consulta rápida ao BigQuery para checar se saiu algum ano novo no INEP ou IBGE.
- `backend/main.py`: API FastAPI servindo filtros, KPIs, série histórica, comparador, escolas e atualização.
- `frontend/`: painel em React + Vite + TypeScript + Tailwind + Recharts (com modo escuro/claro).
- `start.sh`: script para subir backend e frontend juntos localmente.

## Como rodar

### 1. Instalar dependências (primeira vez)

```bash
.venv/bin/pip install -r requirements.txt
npm --prefix frontend install
```

Se quiser configurar outro banco ou projeto GCP, copie `.env.example` para `.env` e ajuste `DATABASE_URL` e `BILLING_PROJECT_ID`.

### 2. Iniciar o sistema

```bash
./start.sh
```

- Dashboard: http://localhost:5173
- Documentação da API: http://localhost:8000/docs

## Rodando só o ETL pelo terminal

```bash
.venv/bin/python scripts/etl_educacao.py
.venv/bin/python scripts/etl_complementar.py
.venv/bin/python scripts/auditoria_qualidade.py
.venv/bin/python scripts/migrar_para_postgres.py
```

Para checar se há anos novos no BigQuery:

```bash
.venv/bin/python scripts/verificar_dados_novos.py
```

## Endpoints da API

- `GET /api/health` - status e banco ativo (`postgresql` ou `sqlite`)
- `GET /api/filtros` - anos, CREDEs/SEFOR e 184 municípios
- `GET /api/kpis` - indicadores do recorte (`ano`, `crede_codigo`, `id_municipio`)
- `GET /api/evolucao` - série histórica de 2019 até o último ano no banco
- `GET /api/comparar` - comparativo de 2 a 5 municípios ou CREDEs + ranking estadual
- `GET /api/escolas` - escolas do município (`id_municipio`, `ano`, `rede`, `localizacao`, `busca`)
- `GET /api/verificar-novos-dados` - roda `scripts/verificar_dados_novos.py`
- `POST /api/atualizar-dados` - roda o pipeline completo e retorna o relatório de qualidade

## Observações sobre os dados

- **IDEB bienal:** só existe em anos ímpares (2019, 2021, 2023, 2025). Nos anos pares o painel mostra a última edição como referência.
- **INEP (abandono e distorção):** 2020 não teve divulgação das taxas de rendimento por conta da pandemia, e as partições de 2023 e 2024 na Base dos Dados têm colunas desalinhadas na origem (soma diferente de 100%), então o ETL descarta esses anos automaticamente até a base ser corrigida.
