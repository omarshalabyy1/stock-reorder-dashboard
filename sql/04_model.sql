-- The tables of the Power BI model: one view per table, with integer keys. Power BI reads these views and
-- nothing else (powerbi/01-power-query.md). The Date table is made inside the model.
--
--   fact_sales   one row per day, store and item: units sold            (transaction fact)
--   fact_stock   one row per day, store and item: the stock at closing and the judgment the rules
--                (03_rules.sql) gave it that day                        (periodic snapshot fact)
--   dim_item, dim_store, dim_status (Power BI joins dim_speed into it: one Status table, a star)
--
-- The keys are the source's own whole numbers (store, item); status and speed get a small key in the order
-- the report shows them. Every fact row has a parent in every dimension: the load stops a day without
-- sales and 01_tables.sql keeps an item out unless it is in the items file.

CREATE OR REPLACE VIEW dim_item AS
SELECT item AS item_key, item AS item_number, unit_cost, lead_days
FROM item;

CREATE OR REPLACE VIEW dim_store AS
SELECT DISTINCT store AS store_key, store AS store_number
FROM sales;

CREATE OR REPLACE VIEW dim_speed AS             -- how the owner reads cash: fast, slow, dead or an empty shelf
SELECT * FROM (VALUES (1, 'Fast'), (2, 'Slow'), (3, 'Dead'), (4, 'Empty')) AS t (speed_key, speed);

CREATE OR REPLACE VIEW dim_status AS            -- the five words of 03_rules.sql, most urgent first
SELECT * FROM (VALUES (1, 'Out of stock', 4), (2, 'Reorder', 1), (3, 'OK', 1), (4, 'Overstock', 2), (5, 'Dead', 3))
       AS t (status_key, status, speed_key);

CREATE OR REPLACE VIEW fact_sales AS
SELECT date, store AS store_key, item AS item_key, units_sold
FROM sales;

-- A stock-out is the first empty closing after a day with stock (stockout_start); it is flagged in time when
-- the shelf was on the reorder list 5 to 7 days before (flagged_in_time): early enough to order and receive.
CREATE OR REPLACE VIEW fact_stock AS
SELECT r.date, r.store AS store_key, r.item AS item_key, d.status_key,
       r.on_hand, r.on_order, r.safety_stock, r.reorder_point, r.days_of_cover, r.order_qty,
       (r.on_hand = 0 AND coalesce(lag(r.on_hand) OVER w, 1) > 0)::int AS stockout_start,
       (r.on_hand = 0 AND coalesce(lag(r.on_hand) OVER w, 1) > 0
        AND coalesce(bool_or(r.order_qty > 0) OVER (w ROWS BETWEEN 7 PRECEDING AND 5 PRECEDING), false))::int AS flagged_in_time
FROM stock_rule r
JOIN dim_status d ON d.status = r.status
WINDOW w AS (PARTITION BY r.store, r.item ORDER BY r.date);
