SELECT code, year, COUNT(*) AS occurrences
FROM {{ ref('stg_economics') }}
GROUP BY code, year
HAVING COUNT(*) > 1
