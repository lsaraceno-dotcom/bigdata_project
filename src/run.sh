#!/bin/bash
set -e

cd "$(dirname "$0")/.."

S3="s3://$KUBERNETES_NAMESPACE/world-economics"

mkdir -p data/input

if [ "${1:-}" != "--resume" ]; then
    bash src/download.sh
    for f in gdp co2 countries; do
        aws s3 cp "data/$f.json" "$S3/bronze/$f.json"
    done
fi

aws s3 cp "$S3/bronze/" data/input/ --recursive

uv run --no-project --with duckdb python src/pipeline.py

python src/verify.py
PROJECT_ROOT="$(pwd)" uv run --no-project --with dbt-duckdb dbt build --project-dir src/dbt --profiles-dir src/dbt

aws s3 cp data/silver.parquet "$S3/silver/silver.parquet"
aws s3 cp data/gold.parquet "$S3/gold/gold.parquet"
aws s3 cp data/gold.csv "$S3/gold/gold.csv"

spark-submit --master local[2] --driver-memory 2g src/spark_analysis.py

aws s3 sync data/spark_gold/ "$S3/gold/spark/" --delete --exclude "*.crc"

env -u SPARK_HOME -u PYTHONPATH -u PYSPARK_SUBMIT_ARGS \
uv run --no-project --with 'pyspark==4.1.1' \
python src/iceberg_analysis.py
