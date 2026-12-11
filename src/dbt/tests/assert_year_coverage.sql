SELECT COUNT(DISTINCT year) AS years
FROM {{ ref('stg_economics') }}
HAVING COUNT(DISTINCT year) <> 24
