BEGIN;
CREATE TEMP TABLE demo_1c_plan(id integer PRIMARY KEY);
INSERT INTO demo_1c_plan SELECT generate_series(1, 100);
ANALYZE demo_1c_plan;
EXPLAIN (ANALYZE, BUFFERS)
SELECT id FROM demo_1c_plan WHERE id <= 95;
EXPLAIN (ANALYZE, BUFFERS)
SELECT id FROM demo_1c_plan WHERE id = 7;
ROLLBACK;
