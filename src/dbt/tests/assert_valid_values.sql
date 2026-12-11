SELECT *
FROM {{ ref('stg_economics') }}
WHERE gdp_ppp <= 0
   OR co2_per_capita < 0
   OR year NOT BETWEEN 2000 AND 2023
   OR region = 'Aggregates'
