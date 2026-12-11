import os
import json
import subprocess
from pyspark.sql import SparkSession

credentials = json.loads(subprocess.check_output(
    ["aws", "configure", "export-credentials", "--format", "process"]
))

os.environ["AWS_ACCESS_KEY_ID"] = credentials["AccessKeyId"]
os.environ["AWS_SECRET_ACCESS_KEY"] = credentials["SecretAccessKey"]

if credentials.get("SessionToken"):
    os.environ["AWS_SESSION_TOKEN"] = credentials["SessionToken"]

endpoint = (
    os.getenv("AWS_ENDPOINT_URL_S3")
    or os.getenv("AWS_ENDPOINT_URL")
    or os.getenv("AWS_S3_ENDPOINT")
    or subprocess.run(
        ["aws", "configure", "get", "endpoint_url"],
        capture_output=True, text=True
    ).stdout.strip()
)

if endpoint and not endpoint.startswith(("http://", "https://")):
    endpoint = "https://" + endpoint

bucket = os.environ["KUBERNETES_NAMESPACE"]

spark = (
    SparkSession.builder
    .master("local[2]")
    .appName("WorldEconomicsIceberg")
    .config("spark.driver.memory", "2g")
    .config("spark.sql.shuffle.partitions", "4")
    .config("spark.jars.packages",
        "org.apache.iceberg:iceberg-spark-runtime-4.1_2.13:1.12.0,"
        "org.apache.hadoop:hadoop-aws:3.4.2")
    .config("spark.sql.extensions",
        "org.apache.iceberg.spark.extensions.IcebergSparkSessionExtensions")
    .config("spark.sql.catalog.project",
        "org.apache.iceberg.spark.SparkCatalog")
    .config("spark.sql.catalog.project.type", "hadoop")
    .config("spark.sql.catalog.project.warehouse",
        f"s3a://{bucket}/world-economics/iceberg")
    .config("spark.hadoop.fs.s3a.endpoint", endpoint)
    .config("spark.hadoop.fs.s3a.endpoint.region", "us-east-1")
    .config("spark.hadoop.fs.s3a.path.style.access", "true")
    .config("spark.hadoop.fs.s3a.aws.credentials.provider",
        "software.amazon.awssdk.auth.credentials.EnvironmentVariableCredentialsProvider")
    .getOrCreate()
)

spark.sparkContext.setLogLevel("WARN")

print("Spark version:", spark.version)

spark.read.parquet("data/silver.parquet").createOrReplaceTempView("source")

spark.sql("CREATE NAMESPACE IF NOT EXISTS project.silver")

spark.sql("""
CREATE TABLE IF NOT EXISTS project.silver.indicators
USING iceberg AS
SELECT * FROM source WHERE year < 2023
""")

print("Initial table:")
spark.sql("""
SELECT COUNT(*) AS rows, MAX(year) AS latest_year
FROM project.silver.indicators
""").show()

existing = spark.sql("""
SELECT COUNT(*) FROM project.silver.indicators WHERE year = 2023
""").first()[0]

if existing == 0:
    spark.sql("""
    INSERT INTO project.silver.indicators
    SELECT * FROM source WHERE year = 2023
    """)

print("Snapshot history:")
snapshots = spark.sql("""
SELECT snapshot_id, committed_at, operation
FROM project.silver.indicators.snapshots
ORDER BY committed_at
""")

snapshots.show(truncate=False)

first_snapshot = snapshots.first()["snapshot_id"]

print("Historical snapshot:")
spark.sql(f"""
SELECT COUNT(*) AS rows, MAX(year) AS latest_year
FROM project.silver.indicators VERSION AS OF {first_snapshot}
""").show()

print("Current snapshot:")
spark.sql("""
SELECT COUNT(*) AS rows, MAX(year) AS latest_year
FROM project.silver.indicators
""").show()

spark.stop()
