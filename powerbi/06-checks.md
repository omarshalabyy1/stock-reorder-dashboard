# 6. Checks: the numbers the report must show

Every number below comes from the notebook (`analysis/analysis.ipynb`, sections 1 to 7) and is
checked again by the SQL query under it, run against the warehouse:

```bash
docker exec -it stock-reorder-warehouse-1 psql -U stock -d stock
```

The numbers added with the report (flagged in time, top slow items, the one-shelf view) were
reproduced by running the same SQL on the same files in DuckDB (an in-memory port of `sql/02_forecast.sql` and
`sql/03_rules.sql`), not in PostgreSQL or in Power BI: run the SQL under them against the warehouse to confirm.

No store is picked unless a row says so. If a card differs, the build is wrong somewhere: check the
relationships, the measure's filter and the slicer's pick first. `08-build-checklist.md` says when to check them.

## Before and after the redesign (the model must not change a number)

`powerbi/baseline.json` was captured **before any change** from the input files (`python analysis/baseline.py --capture`: the old
`sql/02_forecast.sql` and `sql/03_rules.sql` replayed on `data/input/*.csv` in DuckDB, not in PostgreSQL). After the redesign,
`python analysis/baseline.py` runs the new views of `sql/04_model.sql` on the same files, joins the two facts and the dimensions back
together the way the model does (stock value = `On Hand` x `Item[Unit Cost]`) and compares every figure of `baseline.json`,
including a hash of all 913,000 rows with every column the model keeps. Result: **identical** (the script exits 0).

These are the figures (before = after):

| Figure | Value |
|---|---|
| Rows (shelf-days) | 913,000 |
| Units sold, all days | 47,514,528 |
| Empty shelf days, all days / 2017 | 4,434 / 567 |
| Stock-outs / flagged in the 7 days before / flagged in time | 4,052 / 4,052 / 1,643 |
| Shelves to reorder, 31 Dec 2017 / 16 Jul 2017 | 0 / 111 |
| Shelves with status Reorder (below the reorder point), 31 Dec 2017 / 16 Jul 2017 | 0 / 111 |
| Units to order, 31 Dec 2017 / 16 Jul 2017 | 0 / 98,020 |
| Empty shelves, 31 Dec 2017 / 16 Jul 2017 | 0 / 0 |
| Stock value, 31 Dec 2017 / 16 Jul 2017 | $7,707,022.48 / $5,826,826.26 |
| Slow stock value, 31 Dec 2017 | $2,842,561.84 |
| Slow stock share, 31 Dec 2017 / 16 Jul 2017 | 36.88% / 12.55% |
| Stock value by speed, 31 Dec 2017 | Fast $4,864,460.64, Slow $2,842,561.84 |
| Shelves by status, 31 Dec 2017 | OK 343, Overstock 157 |
| Shelves by status, 16 Jul 2017 | OK 342, Overstock 47, Reorder 111 |
| On hand by store, 31 Dec 2017 (stores 1 to 10) | 39,785, 56,392, 49,928, 45,975, 33,477, 33,314, 30,480, 53,769, 46,308, 49,461 |
| Units sold by store, all days (stores 1 to 10) | 4,297,786, 6,097,297, 5,413,468, 4,992,651, 3,615,541, 3,613,040, 3,306,605, 5,833,171, 5,005,658, 5,339,311 |
| Stock-outs by store (stores 1 to 10) | 393, 392, 429, 396, 407, 400, 411, 418, 419, 387 |
| Units sold, items 1 / 15 / 17 / 49 | 401,384, 1,565,512, 602,486, 535,663 |
| Top 3 slow items, 31 Dec 2017 (item: $) | 1: 300,056.40, 17: 289,428.60, 49: 270,662.40 |
| One shelf (store 1, item 15, 1 Jun to 31 Aug 2017): empty days / units sold / stock-outs / flagged in time | 11 / 9,494 / 10 / 6 |

The headline figures were also re-derived with a separate pandas script, without the repo's SQL (rolling 28-day mean and swing, the rule, the stock-out flags): units sold, empty shelf days, stock-outs, flagged in time, shelves and units to reorder on 16 Jul 2017, stock value on both days and slow stock value on 31 Dec 2017 all equal `baseline.json`.

Checked on 2026-12-25 with the real files: `pipeline.py` (load, forecast, rules) ran in PostgreSQL 17 and gave the same figures: 913,000
shelf-days, 47,514,528 units sold, 4,052 stock-outs, 1,643 flagged in time, 111 shelves and 98,020 units to order on 16 Jul 2017, and the
stock value of both days to the cent. The report was then refreshed in Power BI Desktop on a CSV export of the same views: no table or
measure error, and the cards of the three pages show the numbers above. Not covered: the database sign-in in Desktop, and the checks
below that need another slicer choice.

## The warehouse, before Power BI

After the DAG run (`08-build-checklist.md`, steps 2 to 4).

| Number | Must show |
|---|---|
| Rows in `stock_rule` | 913,000 |
| Stock-outs in the history | 4,052 |
| ...with a reorder flag in the 7 days before | 4,052 |
| ...flagged in time to order (5 or more days before) | 1,643 (41%) |

```sql
SELECT count(*) FROM stock_rule;

WITH r AS (
  SELECT on_hand,
         lag(on_hand) OVER w AS prev_on_hand,
         bool_or(order_qty > 0) OVER (w ROWS BETWEEN 7 PRECEDING AND 1 PRECEDING) AS flagged,
         bool_or(order_qty > 0) OVER (w ROWS BETWEEN 7 PRECEDING AND 5 PRECEDING) AS in_time
  FROM stock_rule
  WINDOW w AS (PARTITION BY store, item ORDER BY date)
)
SELECT count(*) AS stockouts,
       count(*) FILTER (WHERE flagged) AS flagged,
       count(*) FILTER (WHERE in_time) AS flagged_in_time
FROM r
WHERE on_hand = 0 AND coalesce(prev_on_hand, 1) > 0;
```

The backtest numbers are on the first page ("Flagged in time": 1,643 of 4,052) and on page 2 (stock-outs and flagged in time of one
shelf). The measures `Stock-outs` and `Stock-outs Flagged in Time` add up the `stockout_start` and `flagged_in_time` columns of
`01-power-query.md`; share flagged in time is 40.5% (shown as 41% in the notebook).

## Table rows (Table view, bottom left)

Also in [`numbers.json`](numbers.json) (`python analysis/baseline.py --counts`).

| Table | Rows |
|---|---|
| Sales | 913,000 |
| Stock Snapshot | 913,000 |
| Item | 50 |
| Store | 10 |
| Status | 5 |
| Date | 1,826 (1 Jan 2013 to 31 Dec 2017) |

## Page 1 headline cards that ignore the Day slicer

| Card | Must show |
|---|---|
| Flagged in time ("1,643 of 4,052", all days; the store slicer applies) | 1,643 of 4,052 |
| Slow stock, latest day (36.9% on 31 Dec 2017, whatever day is picked) | 36.9% |

Stock-outs seen too late (not on a card) are 4,052 - 1,643 = 2,409; the share flagged in time is 40.5%.

## Page 1: Reorder list (opens on 16 Jul 2017), and the cards of page 3

| Card | 31 Dec 2017 (the last day) | 16 Jul 2017 (a summer Sunday) |
|---|---|---|
| Items to Reorder (Shelves to reorder) | 0 | 111 |
| Units to Order | 0 | 98,020 |
| Out of Stock Items (Empty shelves) | 0 | 0 |
| Stock Value | 7,707,022 | 5,826,826 |
| Slow Stock Share (a card on page 3; page 1 shows the latest-day figure above) | 36.9% | 12.6% |
| Shelves by status (bars on the Reorder page) | OK 343, Overstock 157 | OK 342, Reorder 111, Overstock 47 |

```sql
SELECT date,
       count(*) FILTER (WHERE order_qty > 0)                     AS items_to_reorder,
       sum(order_qty)                                            AS units_to_order,
       count(*) FILTER (WHERE on_hand = 0)                       AS out_of_stock_items,
       round(sum(stock_value))                                   AS stock_value,
       round(100.0 * sum(stock_value) FILTER (WHERE status = 'Overstock') / sum(stock_value), 1) AS slow_stock_share
FROM stock_rule
WHERE date IN ('2017-12-31', '2017-07-16')
GROUP BY date;

SELECT date, status, count(*) FROM stock_rule
WHERE date IN ('2017-12-31', '2017-07-16') GROUP BY date, status ORDER BY date, status;
```

## Page 2: One shelf (store 1, item 15, 1 Jun to 31 Aug 2017)

| Card | Must show |
|---|---|
| Days the shelf closed empty | 11 |
| Units sold | 9,494 |
| Stock-outs | 10 |
| Flagged in time | 6 |

(11 empty days, 10 of them the first day of a stock-out; 6 of those 10 were flagged in time.)

```sql
SELECT count(*) FILTER (WHERE on_hand = 0) AS empty_shelf_days, sum(units_sold) AS units_sold
FROM stock_rule
WHERE store = 1 AND item = 15 AND date BETWEEN '2017-06-01' AND '2017-08-31';

-- stock-outs and flagged in time: the backtest query above, with
-- WHERE store = 1 AND item = 15 inside the CTE and the date range on the outer count
```

## Page 3: Slow stock (31 Dec 2017)

| Visual | Must show |
|---|---|
| Stock value | $7,707,022 |
| Slow stock value | $2,842,562 |
| Slow stock share | 36.9% |
| Stock value by speed | Fast $4,864,461, Slow $2,842,562 (Dead: none) |
| Top slow items (item: $) | 1: 300,056, 17: 289,429, 49: 270,662 |
| Month-end line, 2017, rounded to whole percent | Jan 42%, Feb 36%, Mar 29%, Apr 19%, May 18%, Jun 14%, Jul 8%, Aug 18%, Sep 18%, Oct 21%, Nov 20%, Dec 37% |

```sql
SELECT status, round(sum(stock_value)) AS stock_value
FROM stock_rule WHERE date = '2017-12-31' GROUP BY status;

SELECT date,
       round(100.0 * sum(stock_value) FILTER (WHERE status = 'Overstock') / sum(stock_value)) AS slow_pct
FROM stock_rule
WHERE date = (date_trunc('month', date) + interval '1 month - 1 day')::date
  AND date >= '2017-01-01'
GROUP BY date ORDER BY date;
```

## The whole history (page 2 with Store, Item and Days cleared, `08-build-checklist.md` step 6)

| Number | Must show |
|---|---|
| Units Sold, all days | 47,514,528 |
| Empty Shelf Days, all days | 4,434 |
| Empty Shelf Days, 2017 | 567 |

```sql
SELECT count(*) AS rows, sum(units_sold) AS units_sold,
       count(*) FILTER (WHERE on_hand = 0) AS empty_shelf_days,
       count(*) FILTER (WHERE on_hand = 0 AND date >= '2017-01-01') AS empty_shelf_days_2017
FROM stock_rule;
```
