# Economic development and CO₂ emissions (2000–2023)

**Authors:** SARACENO Lorenzo; POTTIER Matthieu

## Prerequisites

Onyxia VSCode PySpark environment, Java, Python, `uv`, `curl`, AWS CLI with valid S3 credentials, Git, and internet access. DuckDB, dbt-duckdb, PySpark 4.1.1 and the Iceberg runtime are resolved by the pipeline scripts; the regional analysis uses the environment's Spark installation.

## Dataset

World Bank World Development Indicators: [GDP per capita, PPP (constant 2021 international $)](https://data.worldbank.org/indicator/NY.GDP.PCAP.PP.KD), [CO₂ emissions excluding LULUCF per capita](https://data.worldbank.org/indicator/EN.GHG.CO2.PC.CE.AR5), and [country metadata](https://api.worldbank.org/v2/country?format=json&per_page=400). Downloaded via the World Bank API on 11 December 2026; CC BY 4.0; 3,463,783 bytes (three raw JSON files). Indicator observations cover 2000–2023.

## Problem statement

How has the relationship between economic development and per-capita CO₂ emissions changed over time? We measure annual Pearson correlations and identify economies that increased GDP per capita while reducing emissions per capita between 2000 and 2023.

## S3 paths

Bucket: `s3://user-l-saraceno-ece/`. Project prefix: `world-economics/`.

| Layer | Relative S3 path |
|---|---|
| Bronze | `bronze/{gdp,co2,countries}.json` |
| Silver | `silver/silver.parquet` |
| Gold | `gold/gold.parquet`, `gold/gold.csv` |
| Spark Gold | `gold/spark/{decoupling,regional}/` |
| Iceberg | `iceberg/silver/indicators/` |

## Reproduction

Clone the repository, open its root in Onyxia and check S3 access:

```bash
aws s3 ls "s3://$KUBERNETES_NAMESPACE/"
bash src/run.sh
```

The script downloads the sources, uploads Bronze, processes Silver/Gold with DuckDB, verifies results independently in Python, runs dbt tests, runs Spark SQL analytics and creates the Iceberg table with two snapshots (2000–2022, then 2023). Outputs are stored under the current Onyxia namespace.

To rerun using the existing Bronze snapshot, run `bash src/run.sh --resume`. Existing Iceberg data is reused without appending 2023 twice. Use a fresh project namespace/prefix for a new source extract if the API data has changed. Numbered execution screenshots are in `evidence/`.

### Kubernetes verification

With `kubectl` configured for the Onyxia namespace, run:

```bash
bash k8s/run-job.sh
```

The Job retrieves Bronze and Gold data from S3 and independently verifies all 96 numerical results. It uses a ConfigMap for the script and a Kubernetes Secret for S3 credentials.
