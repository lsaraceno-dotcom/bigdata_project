import csv
import json
import math
import statistics
import time

start = time.perf_counter()

def load(name):
    with open(f"data/input/{name}.json") as f:
        return json.load(f)[1]

countries = {
    r["id"]: r["name"]
    for r in load("countries")
    if r["region"]["value"] != "Aggregates"
}

def indicator(name):
    return {
        (r["countryiso3code"], int(r["date"])): r["value"]
        for r in load(name)
        if r["countryiso3code"] in countries
        and r["value"] is not None
    }

gdp = indicator("gdp")
co2 = indicator("co2")
keys = gdp.keys() & co2.keys()

results = {}

for year in range(2000, 2024):
    selected = [k for k in keys if k[1] == year]
    x = [gdp[k] for k in selected]
    y = [co2[k] for k in selected]

    results[year] = [
        len(selected),
        statistics.mean(x),
        statistics.mean(y),
        statistics.correlation(x, y)
    ]

elapsed = time.perf_counter() - start

with open("data/gold.csv") as f:
    gold = list(csv.DictReader(f))

assert len(gold) == 24

for row in gold:
    year = int(row["year"])
    expected = results[year]

    for i, column in enumerate([
        "countries", "mean_gdp_ppp", "mean_co2", "pearson_r"
    ]):
        assert math.isclose(
            float(row[column]), expected[i], rel_tol=1e-9
        ), f"Mismatch: {year}, {column}"

print("Independent Python verification: PASSED")
print("Verified all 24 years and 96 numerical results")
print("Verified country-year records:", len(keys))
print("Correlation 2000:", results[2000][3])
print("Correlation 2023:", results[2023][3])
print(f"Python processing time: {elapsed:.4f}s")
