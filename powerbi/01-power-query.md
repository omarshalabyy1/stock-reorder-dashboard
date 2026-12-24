# 1. Power Query

The report reads the local warehouse: PostgreSQL on port 5447, database `stock`, after
`docker compose up -d` and one run of the `stock_reorder` DAG (steps 1 to 4 of
`08-build-checklist.md`). Nothing is read from files.

Why `127.0.0.1` and not `localhost`: Docker binds the warehouse to `127.0.0.1` only, and on
Windows `localhost` can resolve to the IPv6 address first, where nothing listens.

Six queries load, one per table. Each one selects from a **view of `sql/04_model.sql`** (`rules` step of the daily run), so a
table's columns are written once, in SQL, and the keys are already whole numbers. The queries are already in the model
(`stock-reorder.SemanticModel/definition/tables/`). To read or change one: **Home > Transform data**, then **Advanced editor**.
The seventh table, `Date`, is a DAX table (`02-model.md`).

| Query (table) | Warehouse view | Columns | Rows |
|---|---|---|---|
| `Sales` | `fact_sales` | date, store_key, item_key, units_sold | 913,000 |
| `Stock Snapshot` | `fact_stock` | date, store_key, item_key, status_key, on_hand, on_order, safety_stock, reorder_point, days_of_cover, order_qty, stockout_start, flagged_in_time | 913,000 |
| `Item` | `dim_item` | item_key, item_number, unit_cost, lead_days | 50 |
| `Store` | `dim_store` | store_key, store_number | 10 |
| `Status` | `dim_status` | status_key, status, speed_key | 5 |
| `Speed` | `dim_speed` | speed_key, speed | 4 |

Why a SQL query in each source (`[Query = "SELECT ... FROM fact_sales"]`): the query names every column, so the column order and
set never change when the warehouse does, and `fact_stock` reads the materialized view `stock_rule`, which Power BI's PostgreSQL
navigator does not list. Each table's last step sets the column types. The model renames the columns to business names (`On Hand`,
`Order Qty`, ...) and keeps `sourceColumn` on the warehouse name, so nothing breaks.

The warehouse names keep the rules' words (`on_hand`, `order_qty`, ...), so a number can be checked against `sql/03_rules.sql`
word for word.

## The first connection

Power BI asks three things the first time a query runs:

1. **Credentials:** choose **Database**, user name = `warehouse.user` in `config/client.yaml` (`stock` in the
   default setup), password = `DB_PASSWORD` in `.env`, level `127.0.0.1:5447;stock`, **Connect**.
2. **Encryption:** the local warehouse has no SSL certificate. If Power BI says it could not connect
   with an encrypted connection, choose **OK** to connect without encryption.
3. **Native database query:** "Permission is required to run this native database query" > **Run**, once per query.

## The two facts

`Sales` is the sales file as it is. `Stock Snapshot` is one row per day, store and item: the stock at closing and the verdict of
`sql/03_rules.sql` (status, reorder point, safety stock, days of cover, order quantity), plus two stock-out flags computed in
`fact_stock`: a **stock-out** is the first empty closing after a day with stock (`stockout_start` = 1); it is **flagged in time**
when the shelf was on the reorder list 5 to 7 days before (`flagged_in_time` = 1), early enough to order and receive the stock.
The same logic is in `06-checks.md`.

| Column (warehouse name > model name) | Type in Power BI | Meaning |
|---|---|---|
| `date` > Date | Date | the day; stock is counted at closing |
| `store_key`, `item_key` > Store Key, Item Key | Whole number | store 1 to 10, item 1 to 50 |
| `units_sold` > Units Sold (`Sales`) | Whole number | units sold that day |
| `on_hand` > On Hand, `on_order` > On Order | Whole number | units on the shelf at closing / ordered, not delivered yet |
| `status_key` > Status Key | Whole number | 1 Out of stock, 2 Reorder, 3 OK, 4 Overstock, 5 Dead |
| `safety_stock` > Safety Stock Qty, `reorder_point` > Reorder Point Qty | Decimal number | the buffer and the order trigger |
| `days_of_cover` > Days of Cover | Decimal number | `on_hand` / daily demand; blank when nothing sells |
| `order_qty` > Order Qty | Whole number | units to order; 0 when the shelf is not on the reorder list |
| `stockout_start` > Stockout Start, `flagged_in_time` > Flagged in Time Flag | Whole number | 0 or 1, see above |

Not loaded, because nothing in the report uses them or they can be computed: daily demand (`stock_rule.daily_demand`), units
received, and the stock value, which the `Stock Value` measure works out as `On Hand` x `Item[Unit Cost]`. `Unit Cost` is a
`Currency.Type` (fixed decimal), so the value adds up exactly to the cent.

## After a new day of data

Run the DAG again (or `python pipeline.py`), then **Home > Refresh** in Power BI. The `rules` step rebuilds the views.
