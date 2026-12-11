SELECT *
FROM read_parquet(
    '{{ env_var("PROJECT_ROOT") }}/data/silver.parquet'
)
