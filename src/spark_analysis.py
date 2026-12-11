from pyspark.sql import SparkSession

spark = (
    SparkSession.builder
    .appName("WorldEconomics")
    .config("spark.sql.shuffle.partitions", "4")
    .getOrCreate()
)

spark.sparkContext.setLogLevel("WARN")

df = spark.read.parquet("data/silver.parquet")
df.createOrReplaceTempView("economics")

# Country-level economic and environmental evolution
decoupling = spark.sql("""
WITH baseline AS (
    SELECT * FROM economics WHERE year = 2000
),
latest AS (
    SELECT * FROM economics WHERE year = 2023
),
changes AS (
    SELECT
        b.code,
        b.country,
        b.region,
        100 * (l.gdp_ppp - b.gdp_ppp)
            / b.gdp_ppp AS gdp_growth_pct,
        100 * (l.co2_per_capita - b.co2_per_capita)
            / b.co2_per_capita AS co2_change_pct
    FROM baseline b
    JOIN latest l ON b.code = l.code
    WHERE b.gdp_ppp > 0
      AND b.co2_per_capita > 0
)
SELECT *,
    CASE
        WHEN gdp_growth_pct > 0
             AND co2_change_pct < 0
            THEN 'Absolute decoupling'
        WHEN gdp_growth_pct > 0
             AND co2_change_pct < gdp_growth_pct
            THEN 'Relative decoupling'
        ELSE 'No decoupling'
    END AS classification
FROM changes
""")

decoupling.createOrReplaceTempView("decoupling")

print("Country classification:")
decoupling.groupBy("classification").count().show()

print("Countries reducing emissions while growing:")
decoupling.filter(
    "classification = 'Absolute decoupling'"
).orderBy("co2_change_pct").show(20, truncate=False)

# Regional evolution using SQL window functions
regional = spark.sql("""
WITH yearly AS (
    SELECT
        region,
        year,
        COUNT(*) AS countries,
        AVG(gdp_ppp) AS avg_gdp,
        AVG(co2_per_capita) AS avg_co2,
        CORR(gdp_ppp, co2_per_capita) AS correlation
    FROM economics
    GROUP BY region, year
)
SELECT *,
    avg_gdp - LAG(avg_gdp) OVER (
        PARTITION BY region ORDER BY year
    ) AS gdp_annual_change,
    avg_co2 - LAG(avg_co2) OVER (
        PARTITION BY region ORDER BY year
    ) AS co2_annual_change
FROM yearly
""")

print("Regional results:")
regional.filter("year = 2023").show(truncate=False)

decoupling.write.mode("overwrite").parquet(
    "data/spark_gold/decoupling"
)

regional.write.mode("overwrite").parquet(
    "data/spark_gold/regional"
)

spark.stop()
