# 8. Open, refresh, check, screenshot

The report is already built (`stock-reorder.pbip`). These steps load the data, check it against `06-checks.md` and take
the page images. A **Check** line is a number to verify before going on; if it is off, fix that step first.

## Prepare the warehouse

1. In the repo folder, on a fresh clone only, make the data: `python data/demo/make_data.py` (a client puts their
   files in `data/input/` instead). **Check:** it prints `913,000 sales rows, 913,000 stock rows, 50 items`.
2. Start Docker Desktop, then `docker compose up -d`. Wait a minute or two, then open Airflow on port 8097 (no login).
3. In Airflow: **Dags > stock_reorder > Trigger**. Wait until load, forecast, rules and alert are all green (about
   5 minutes). Instead of Airflow, `python pipeline.py` runs the same four steps.
4. **Check:** `docker exec stock-reorder-warehouse-1 psql -U stock -d stock -c "SELECT count(*) FROM stock_rule"`
   prints 913000, `SELECT count(*) FROM fact_stock` prints 913000 as well, and the backtest query in `06-checks.md` prints 4052 · 4052 · 1643.

## Open and refresh

5. Close other heavy programs (the model holds two tables of 913,000 rows), then open `powerbi/stock-reorder.pbip` in Power BI Desktop.
   Answer the first-connection questions of `01-power-query.md` (Database user and `DB_PASSWORD`, no encryption, **Run** each
   native query, six in all), then **Home > Refresh** (about half a minute).
   **Check** in Table view: Sales 913,000 · Stock Snapshot 913,000 · Item 50 · Store 10 · Status 5 · Speed 4 · Date 1,826 (`numbers.json`).
   Open **Model view**: the two facts in the middle, eight relationships, no line left unconnected.
6. **Check**, on page 2: clear the Store, Item and Days slicers, then Units sold shows 47,514,528 and Days the shelf closed
   empty 4,434. Put the slicers back (Store 1, Item 15, Days 1 Jun 2017 to 31 Aug 2017) and the cards show
   11 · 9,494 · 10 · 6. Save.

## Check every page (numbers in `06-checks.md`)

7. **Reorder list** (opens on 16 Jul 2017): 111 shelves, 98,020 units, 0 empty, flagged in time 1,643 of 4,052, slow stock
   36.9%; the table lists 111 rows. Pick 31 Dec 2017: the table is empty and the first three cards read 0. Put the Day slicer
   back on 16 Jul 2017.
8. **Slow stock** (opens on 31 Dec 2017): $7,707,022 · $2,842,562 · 36.9%; Fast $4,864,461, Slow $2,842,562.

## Page images

9. For each page, with the slicers on their saved view and nothing clicked: **View > Page view > Fit to page**, then capture
   the canvas (Windows: Win+Shift+S around the canvas). Save 1336 × 740 or larger as `docs/screenshots/`:
   `1-reorder-list.png`, `2-one-shelf.png`, `3-slow-stock.png`.
10. Put the images in the main README's "The Power BI report" section. If a visual is blank or a number is off, send the
    page image and the number back; do not edit the files by hand until you have.
