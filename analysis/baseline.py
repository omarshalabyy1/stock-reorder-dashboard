"""Headline numbers of the stock model, computed from the input CSVs, so a redesign cannot change a figure.

The numbers were captured once, before the model was redesigned (`--capture`), and saved in powerbi/baseline.json. After a
rebuild, the default run recomputes them from the redesigned model tables and fails if one differs.

    python analysis/baseline.py --capture   # rules replayed from data/input/*.csv  -> powerbi/baseline.json
    python analysis/baseline.py             # the model views of sql/04_model.sql, joined back to one flat list, vs baseline.json
    python analysis/baseline.py --counts    # row count of every model table -> powerbi/numbers.json (by model table name)

No PostgreSQL and no Docker: the repo's own SQL files (sql/02_forecast.sql, sql/03_rules.sql, sql/04_model.sql) run on DuckDB
after four mechanical edits (see adapt()). `pip install duckdb pyyaml`. `headline(con)` reads only the view `flat`, so it does not
depend on the table layout; it is the same for the old stock_rule table and the new facts.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

import duckdb
import yaml

ROOT = Path(__file__).resolve().parent.parent
BASELINE = ROOT / "powerbi" / "baseline.json"
NUMBERS = ROOT / "powerbi" / "numbers.json"
CFG = yaml.safe_load((ROOT / "config" / "client.yaml").read_text(encoding="utf-8"))


def adapt(sql):
    """Postgres SQL of this repo -> DuckDB: settings as literals, no drops or indexes, materialized views as tables."""
    sql = re.sub(r"current_setting\('client\.(\w+)'\)(::\w+)?", lambda m: str(CFG["rules"][m.group(1)]), sql)
    sql = re.sub(r"^DROP .*?;\s*$|^CREATE INDEX .*?;\s*$", "", sql, flags=re.M)
    return sql.replace("CREATE MATERIALIZED VIEW", "CREATE TABLE")


def build(files):
    """Load the three input files and run the given SQL files on them; returns the connection."""
    con = duckdb.connect()
    for table, key in [("item", "items"), ("sales", "sales"), ("stock", "stock")]:
        path = (ROOT / "data" / "input" / CFG["inputs"][key]).as_posix()
        con.execute(f"CREATE TABLE {table} AS SELECT * FROM read_csv('{path}', header = true)")
    for name in files:
        con.execute(adapt((ROOT / "sql" / name).read_text(encoding="utf-8")))
    return con


def flat_old(con):
    """The old model: stock_rule as it is, plus the two stock-out flags the old Power Query computed."""
    con.execute("""
        CREATE VIEW flat AS
        SELECT date, store, item, units_sold, on_hand, on_order, stock_value, safety_stock, reorder_point, days_of_cover,
               status, order_qty,
               (on_hand = 0 AND coalesce(lag(on_hand) OVER w, 1) > 0)::int AS stockout_start,
               (on_hand = 0 AND coalesce(lag(on_hand) OVER w, 1) > 0
                AND coalesce(bool_or(order_qty > 0) OVER (w ROWS BETWEEN 7 PRECEDING AND 5 PRECEDING), false))::int AS flagged_in_time
        FROM stock_rule WINDOW w AS (PARTITION BY store, item ORDER BY date)""")


def flat_new(con):
    """The new model: both facts and the dimensions joined back by key, with the stock value worked out as the measure does."""
    con.execute("""
        CREATE VIEW flat AS
        SELECT k.date, k.store_key AS store, k.item_key AS item, s.units_sold, k.on_hand, k.on_order,
               k.on_hand * i.unit_cost AS stock_value, k.safety_stock, k.reorder_point, k.days_of_cover,
               st.status, k.order_qty, k.stockout_start, k.flagged_in_time
        FROM fact_stock k
        JOIN fact_sales s  ON s.date = k.date AND s.store_key = k.store_key AND s.item_key = k.item_key
        JOIN dim_item i    ON i.item_key = k.item_key
        JOIN dim_status st ON st.status_key = k.status_key""")


def one(con, sql):
    return con.execute(sql).fetchone()[0]


def table(con, sql):
    """Two-column query -> {key: number}."""
    return {str(k): float(v) if v is not None else None for k, v in con.execute(sql).fetchall()}


def headline(con):
    last, summer = [str(d) for d in CFG["report"]["check_days"]]
    shelf = CFG["report"]["check_shelf"]
    s, i = shelf["store"], shelf["item"]
    out = {
        "rows": one(con, "SELECT count(*) FROM flat"),
        "units_sold_all_days": one(con, "SELECT sum(units_sold) FROM flat"),
        "empty_shelf_days_all": one(con, "SELECT count(*) FROM flat WHERE on_hand = 0"),
        "empty_shelf_days_2017": one(con, "SELECT count(*) FROM flat WHERE on_hand = 0 AND date >= '2017-01-01'"),
        "stockouts": one(con, "SELECT sum(stockout_start) FROM flat"),
        "stockouts_flagged_in_time": one(con, "SELECT sum(flagged_in_time) FROM flat"),
        # independent of the flag columns: any reorder flag in the 7 days before the first empty closing
        "stockouts_flagged_7_days": one(con, """
            SELECT count(*) FROM (SELECT on_hand, lag(on_hand) OVER w AS prev,
                   bool_or(order_qty > 0) OVER (w ROWS BETWEEN 7 PRECEDING AND 1 PRECEDING) AS flagged
                   FROM flat WINDOW w AS (PARTITION BY store, item ORDER BY date)) WHERE on_hand = 0 AND coalesce(prev, 1) > 0 AND flagged"""),
        "units_sold_by_store": table(con, "SELECT store, sum(units_sold) FROM flat GROUP BY ALL ORDER BY 1"),
        "stockouts_by_store": table(con, "SELECT store, sum(stockout_start) FROM flat GROUP BY ALL ORDER BY 1"),
        "units_sold_by_item_1_15_17_49": table(con, "SELECT item, sum(units_sold) FROM flat WHERE item IN (1, 15, 17, 49) GROUP BY ALL ORDER BY 1"),
        "on_hand_by_store_last_day": table(con, f"SELECT store, sum(on_hand) FROM flat WHERE date = '{last}' GROUP BY ALL ORDER BY 1"),
        "stock_value_by_store_last_day": table(con, f"SELECT store, round(sum(stock_value), 2) FROM flat WHERE date = '{last}' GROUP BY ALL ORDER BY 1"),
        "stock_value_by_speed_last_day": table(con, f"""
            SELECT CASE WHEN status = 'Overstock' THEN 'Slow' WHEN status = 'Dead' THEN 'Dead' WHEN status = 'Out of stock' THEN 'Empty' ELSE 'Fast' END,
                   round(sum(stock_value), 2) FROM flat WHERE date = '{last}' GROUP BY ALL ORDER BY 1"""),
        "top3_slow_items_last_day": table(con, f"""
            SELECT item, round(sum(stock_value), 2) FROM flat WHERE date = '{last}' AND status = 'Overstock'
            GROUP BY ALL ORDER BY 2 DESC LIMIT 3"""),
        "slow_share_month_ends_2017": table(con, """
            SELECT date, round(sum(stock_value) FILTER (WHERE status = 'Overstock') / sum(stock_value), 4) FROM flat
            WHERE date = (date_trunc('month', date) + interval 1 month - interval 1 day)::date AND date >= '2017-01-01'
            GROUP BY ALL ORDER BY 1"""),
        "one_shelf": {
            "empty_days": one(con, f"SELECT count(*) FROM flat WHERE store = {s} AND item = {i} AND date BETWEEN '{shelf['from']}' AND '{shelf['to']}' AND on_hand = 0"),
            "units_sold": one(con, f"SELECT sum(units_sold) FROM flat WHERE store = {s} AND item = {i} AND date BETWEEN '{shelf['from']}' AND '{shelf['to']}'"),
            "stockouts": one(con, f"SELECT sum(stockout_start) FROM flat WHERE store = {s} AND item = {i} AND date BETWEEN '{shelf['from']}' AND '{shelf['to']}'"),
            "flagged_in_time": one(con, f"SELECT sum(flagged_in_time) FROM flat WHERE store = {s} AND item = {i} AND date BETWEEN '{shelf['from']}' AND '{shelf['to']}'"),
        },
        # every row, every column the model keeps, folded into one number (order does not matter)
        "row_hash_sum": str(one(con, """
            SELECT sum(hash(concat_ws('|', date, store, item, units_sold, on_hand, on_order, stock_value, safety_stock, reorder_point,
                                      days_of_cover, status, order_qty))::hugeint) FROM flat""")),
    }
    for name, day in [("last_day", last), ("summer_day", summer)]:
        out[name] = {
            "date": day,
            "items_to_reorder": one(con, f"SELECT count(*) FROM flat WHERE date = '{day}' AND order_qty > 0"),
            "items_below_reorder_point_status": one(con, f"SELECT count(*) FROM flat WHERE date = '{day}' AND status = 'Reorder'"),
            "units_to_order": one(con, f"SELECT coalesce(sum(order_qty), 0) FROM flat WHERE date = '{day}'"),
            "empty_shelves": one(con, f"SELECT count(*) FROM flat WHERE date = '{day}' AND on_hand = 0"),
            "stock_value": one(con, f"SELECT round(sum(stock_value), 2) FROM flat WHERE date = '{day}'"),
            "slow_stock_value": one(con, f"SELECT round(sum(stock_value) FILTER (WHERE status = 'Overstock'), 2) FROM flat WHERE date = '{day}'"),
            "slow_stock_share": one(con, f"SELECT round(sum(stock_value) FILTER (WHERE status = 'Overstock') / sum(stock_value), 4) FROM flat WHERE date = '{day}'"),
            "shelves_by_status": table(con, f"SELECT status, count(*) FROM flat WHERE date = '{day}' GROUP BY ALL ORDER BY 1"),
        }
    return json.loads(json.dumps(out, default=float))


def compare(a, b, path=""):
    """List every difference between two nested results."""
    if isinstance(a, dict) and isinstance(b, dict):
        return [d for k in sorted(set(a) | set(b)) for d in compare(a.get(k), b.get(k), f"{path}/{k}")]
    return [] if a == b else [f"{path}: baseline {a} vs now {b}"]


if __name__ == "__main__":
    if "--capture" in sys.argv:
        con = build(["02_forecast.sql", "03_rules.sql"])
        flat_old(con)
        BASELINE.write_text(json.dumps(headline(con), indent=2), encoding="utf-8")
        print("baseline saved:", BASELINE)
    else:
        con = build(["02_forecast.sql", "03_rules.sql", "04_model.sql"])
        if "--counts" in sys.argv:
            names = {"Sales": "fact_sales", "Stock Snapshot": "fact_stock", "Item": "dim_item", "Store": "dim_store",
                     "Status": "dim_status", "Speed": "dim_speed"}
            counts = {model: one(con, f"SELECT count(*) FROM {view}") for model, view in names.items()}
            counts["Date"] = one(con, "SELECT count(DISTINCT date) FROM fact_sales")  # the Date table is made in DAX: one row per day
            NUMBERS.write_text(json.dumps(counts, indent=2), encoding="utf-8")
            print(counts)
        else:
            flat_new(con)
            diff = compare(json.loads(BASELINE.read_text(encoding="utf-8")), headline(con))
            print("\n".join(diff) if diff else "identical to powerbi/baseline.json")
            sys.exit(1 if diff else 0)
