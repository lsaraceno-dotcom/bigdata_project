#!/bin/bash
set -e

mkdir -p data

curl -fL 'https://api.worldbank.org/v2/country/all/indicator/NY.GDP.PCAP.PP.KD?date=2000:2023&format=json&per_page=20000' -o data/gdp.json

curl -fL 'https://api.worldbank.org/v2/country/all/indicator/EN.GHG.CO2.PC.CE.AR5?date=2000:2023&format=json&per_page=20000' -o data/co2.json

curl -fL 'https://api.worldbank.org/v2/country?format=json&per_page=400' -o data/countries.json
