# 1. Power Query

The report reads the local warehouse: PostgreSQL on port 5447, database `stock`, after
`docker compose up -d` and one run of the `stock_reorder` DAG (steps 1 to 4 of
`08-build-checklist.md`). Nothing is read from files.

Why `127.0.0.1` and not `localhost`: Docker binds the warehouse to `127.0.0.1` only, and on
Windows `localhost` can resolve to the IPv6 address first, where nothing listens.

Both queries are already in the model (`stock-reorder.SemanticModel/definition/tables/`). To read or change
one: **Home > Transform data**, then **Advanced editor**.

| Query | Source | Columns | Load |
|---|---|---|---|
| `StockRule` | the `stock_rule` view in the warehouse | 14 from the view + 2 stock-out flags | yes |
| `Item` | the `item` table in the warehouse | 1 | yes |

Why a SQL query in each source: `stock_rule` is a materialized view, and Power BI's PostgreSQL
navigator lists tables and plain views only. The query names every column, so the column order and
set never change when the warehouse does.

The SQL keeps the warehouse names (`on_hand`, `order_qty`, ...), so a number can be checked against
`sql/03_rules.sql` word for word. The model renames the columns to business names (`On Hand`,
`Order Qty`, ...) and keeps `sourceColumn` on the warehouse name, so nothing breaks.

The three small tables (`Date`, `Store`, `Status`) are DAX tables made in the model (`02-model.md`).

## The first connection

Power BI asks three things the first time a query runs:

1. **Credentials:** choose **Database**, user name = `warehouse.user` in `config/client.yaml` (`stock` in the
   default setup), password = `DB_PASSWORD` in `.env`, level `127.0.0.1:5447;stock`, **Connect**.
2. **Encryption:** the local warehouse has no SSL certificate. If Power BI says it could not connect
   with an encrypted connection, choose **OK** to connect without encryption.
3. **Native database query:** "Permission is required to run this native database query" > **Run**.

## StockRule (loads)

The fact table: one row per day, store and item, with that day's closing stock judged by the rules.
913,000 rows.

```m
let
    Source = PostgreSQL.Database(
        "127.0.0.1:5447",
        "stock",
        [Query = "SELECT date, store, item, units_sold, units_received, on_hand, on_order, stock_value,
                         daily_demand, safety_stock, reorder_point, days_of_cover, status, order_qty,
                         (on_hand = 0 AND coalesce(lag(on_hand) OVER w, 1) > 0)::int AS stockout_start,
                         (on_hand = 0 AND coalesce(lag(on_hand) OVER w, 1) > 0
                          AND coalesce(bool_or(order_qty > 0) OVER (w ROWS BETWEEN 7 PRECEDING AND 5 PRECEDING), false))::int
                             AS flagged_in_time
                  FROM stock_rule
                  WINDOW w AS (PARTITION BY store, item ORDER BY date)"]
    ),
    ChangedTypes = Table.TransformColumnTypes(Source, { ...every column, see the TMDL file... })
in
    ChangedTypes
```

(In the TMDL file the query is on one line.) The two last columns are the stock-out backtest of the
project: a **stock-out** is the first empty closing after a day with stock (`stockout_start` = 1); it is
**flagged in time** when the shelf was on the reorder list 5 to 7 days before (`flagged_in_time` = 1),
early enough to order and receive the stock. The same logic is in `06-checks.md`.

| Column (warehouse name > model name) | Type in Power BI | Meaning |
|---|---|---|
| `date` | Date | the day; stock is counted at closing |
| `store`, `item` | Whole number | store 1 to 10, item 1 to 50 |
| `units_sold` > Daily Units Sold, `units_received` > Daily Units Received | Whole number | units sold / delivered that day |
| `on_hand` > On Hand, `on_order` > On Order | Whole number | units on the shelf at closing / ordered, not delivered yet |
| `stock_value` > Stock Value Amount | Fixed decimal number | `on_hand` × the item's unit cost |
| `daily_demand` > Daily Demand, `safety_stock` > Safety Stock, `reorder_point` > Reorder Point | Decimal number | the rule's inputs and the order trigger |
| `days_of_cover` > Days of Cover | Decimal number | `on_hand` ÷ daily demand; blank when nothing sells |
| `status` | Text | Out of stock, Dead, Reorder, Overstock or OK |
| `order_qty` > Order Qty | Whole number | units to order; 0 when the shelf is not on the reorder list |
| `stockout_start` > Stockout Start, `flagged_in_time` > Flagged in Time Flag | Whole number | 0 or 1, see above |

`Currency.Type` is Power BI's fixed decimal number, so stock values add up exactly to the cent.

## Item (loads)

One row per item. 50 rows. The unit cost is not loaded: it is already inside `stock_value`.

```m
let
    Source = PostgreSQL.Database("127.0.0.1:5447", "stock", [Query = "SELECT item FROM item"]),
    ChangedTypes = Table.TransformColumnTypes(Source, {{"item", Int64.Type}})
in
    ChangedTypes
```

## After a new day of data

Run the DAG again (or `python pipeline.py`), then **Home > Refresh** in Power BI.
