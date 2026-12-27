WITH a(item, amount) AS (VALUES ('A',10),('A',10),('B',10)),
     b(item, amount) AS (VALUES ('A',10),('B',10),('B',10)),
     changes AS (
       SELECT item, amount, 1 AS n FROM a
       UNION ALL
       SELECT item, amount, -1 FROM b
     )
SELECT item, amount, SUM(n) AS delta
FROM changes GROUP BY item, amount
HAVING SUM(n) <> 0 ORDER BY item, amount;
