import csv
import json
import time
import duckdb

start = time.perf_counter()

def load(name):
    with open(f"data/input/{name}.json") as f:
        return json.load(f)[1]

# Normalize the World Bank API responses
with open("data/indicators.csv", "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["code", "year", "indicator", "value"])

    for name in ["gdp", "co2"]:
        for row in load(name):
            writer.writerow([
                row["countryiso3code"],
                row["date"],
                name,
                row["value"]
            ])

with open("data/metadata.csv", "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["code", "country", "region"])

    for row in load("countries"):
        writer.writerow([
            row["id"],
            row["name"],
            row["region"]["value"]
        ])

con = duckdb.connect()

con.execute("""
CREATE TABLE raw AS
SELECT * FROM read_csv_auto('data/indicators.csv')
""")

con.execute("""
CREATE TABLE countries AS
SELECT * FROM read_csv_auto('data/metadata.csv')
""")

print("Raw observations:", con.sql(
    "SELECT COUNT(*) FROM raw"
).fetchall()[0][0])

print("Missing values by indicator:")
con.sql("""
SELECT indicator, COUNT(*) AS missing
FROM raw
WHERE value IS NULL
GROUP BY indicator
""").show()

print("Examples of missing observations:")
con.sql("""
SELECT * FROM raw
WHERE value IS NULL
LIMIT 5
""").show()

# Silver: join indicators and remove aggregates/missing values
con.execute("""
CREATE TABLE silver AS
SELECT
    r.code,
    c.country,
    c.region,
    r.year,
    MAX(r.value) FILTER (
        WHERE indicator = 'gdp'
    ) AS gdp_ppp,
    MAX(r.value) FILTER (
        WHERE indicator = 'co2'
    ) AS co2_per_capita
FROM raw r
JOIN countries c ON r.code = c.code
WHERE c.region <> 'Aggregates'
GROUP BY r.code, c.country, c.region, r.year
HAVING gdp_ppp IS NOT NULL
   AND co2_per_capita IS NOT NULL
""")

print("Silver rows:", con.sql(
    "SELECT COUNT(*) FROM silver"
).fetchall()[0][0])

# Gold: yearly economic development / emissions analysis
con.execute("""
CREATE TABLE gold AS
SELECT
    year,
    COUNT(*) AS countries,
    AVG(gdp_ppp) AS mean_gdp_ppp,
    AVG(co2_per_capita) AS mean_co2,
    CORR(gdp_ppp, co2_per_capita) AS pearson_r
FROM silver
GROUP BY year
ORDER BY year
""")

print("Gold results:")
con.sql("SELECT * FROM gold").show(max_rows=30)

print(f"Processing time: {time.perf_counter()-start:.4f}s")

con.execute("""
COPY silver TO 'data/silver.parquet' (FORMAT PARQUET)
""")

con.execute("""
COPY gold TO 'data/gold.parquet' (FORMAT PARQUET)
""")

con.execute("""
COPY gold TO 'data/gold.csv' (FORMAT CSV, HEADER)
""")
