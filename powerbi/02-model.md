# 2. The model

Two business processes, two fact tables, five small dimensions. It is written as TMDL in
`stock-reorder.SemanticModel/definition/`; open **Model view** (third icon on the left) to see it, laid out as the diagram below
(`diagramLayout.json`: facts in the middle, dimensions around them).

![Semantic model: two fact tables in the middle, five dimension tables around them, 8 relationships](../docs/star-schema.drawio.svg)

The diagram and `diagramLayout.json` are drawn from the TMDL files by `python powerbi/diagram.py`; the editable draw.io source is
inside `docs/star-schema.drawio.svg` ([app.diagrams.net](https://app.diagrams.net)).

## Process and grain

| Table | Kind | Business process and grain (one row per) | Rows |
|---|---|---|---|
| `Sales` | Fact, transaction | Units sold: one row per **day, store and item**. Units add up across every dimension, days included. | 913,000 |
| `Stock Snapshot` | Fact, periodic snapshot | The stock of a shelf at closing: one row per **day, store and item**, with the verdict the reorder rules (`sql/03_rules.sql`) gave it that day. `On Hand` and `On Order` are balances: the measures read the closing balance of the last day in view, never a sum across days. | 913,000 |
| `Item` | Dimension | One row per **item**: its number, unit cost and delivery days (the items file). | 50 |
| `Store` | Dimension | One row per **store**: its number. The source holds nothing else about a store. | 10 |
| `Status` | Dimension | One row per **verdict** of the reorder rule, most urgent first. | 5 |
| `Speed` | Dimension | One row per **speed** the verdicts roll up to (Fast, Slow, Dead, Empty). | 4 |
| `Date` | Dimension | One row per **calendar day**, 2013-01-01 to 2017-12-31, no gaps. The one date table both facts share. | 1,826 |
| `_Measures` | Measures | Holds the 18 measures only (one hidden placeholder column). | 0 |

Row counts are in [`numbers.json`](numbers.json) (`python analysis/baseline.py --counts`: the views of `sql/04_model.sql` run on
the input files in DuckDB). Table view in Desktop must show the same numbers (`06-checks.md`).

Why every table is in the model: `Sales` feeds Units Sold; `Stock Snapshot` feeds the reorder list, the one-shelf chart and the
stock value; `Date`, `Store` and `Item` are the slicers and axes of both facts (and `Item` prices the stock); `Status` is the bar
on page 1 and the filter of Slow Stock Value; `Speed` is the bar on page 3. There is no table without a measure or visual on it.

## Relationships

All one to many, single direction, from the dimension to the fact. No bridge, no bidirectional filter, no inactive relationship,
no ambiguous path: the two facts are never related to each other, they share `Date`, `Store` and `Item`.

| From (many) | To (one) | Cardinality | Direction | Active |
|---|---|---|---|---|
| `Sales`[Date] | `Date`[Date] | many to one | single | yes |
| `Sales`[Store Key] | `Store`[Store Key] | many to one | single | yes |
| `Sales`[Item Key] | `Item`[Item Key] | many to one | single | yes |
| `Stock Snapshot`[Date] | `Date`[Date] | many to one | single | yes |
| `Stock Snapshot`[Store Key] | `Store`[Store Key] | many to one | single | yes |
| `Stock Snapshot`[Item Key] | `Item`[Item Key] | many to one | single | yes |
| `Stock Snapshot`[Status Key] | `Status`[Status Key] | many to one | single | yes |
| `Status`[Speed Key] | `Speed`[Speed Key] | many to one | single | yes |

Keys: `Date` is the date itself (a date is its own whole-number key and the model needs the date column to mark the table).
`Store` and `Item` use the source's own whole numbers (1 to 10, 1 to 50): they are stable, there is no history to track, so a
second surrogate number would only repeat them. `Status` and `Speed` have small surrogate keys in the order the report shows
them, which is also their sort order. Every fact row has a parent in every dimension, so no Unknown member (key -1) is needed:
the load stops if a day has no sales row, `sql/01_tables.sql` refuses an item missing from the items file, and the store list is
built from the sales rows.

## The second-fact check (M2)

What I checked before choosing two facts, not one and not three:

- **Sales and stock are two processes.** A sale is an event (units add up over days); a closing count is a state (it does not).
  Before, one table mixed both and `Units Sold` summed with `On Hand` as if they were the same kind of number.
- **Same grain, same keys.** `sales.csv` and `stock.csv` each hold 913,000 rows, one per day, store and item (10 stores x 50 items
  x 1,826 days, no gaps); every stock row has its sales row (the load checks it). That is why they share `Date`, `Store`, `Item`.
- **`StockRule` was not a policy table.** It is a daily verdict per shelf (reorder point, days of cover, status and order quantity
  all change every day with the 28-day forecast), so it is the snapshot's own judgment, not a per-store-and-item policy. There is
  no per-shelf policy in the source: the thresholds are client-wide settings (`rules` in `config/client.yaml`) and the delivery
  time is an attribute of the item (`Item[Lead Days]`). A policy table would be invented.
- **No third fact for the verdict.** It has the same grain and the same process as the snapshot (a derived measure of the same
  closing count), and the report needs stock value by status: `Status` must reach `On Hand` through one relationship. A separate
  fact would force cross-fact filtering, which M9 forbids.
- **No order header and no bridge.** The data has no orders (M3 does not apply) and every one of the 500 shelves exists in every
  store and item combination, so there is no many-to-many (M6 does not apply).

## Hierarchies and small tables (M4, M7)

The source holds no hierarchy: an item is a number with a cost and a delivery time, a store is a number. Nothing was invented
(no categories, no regions). The one real two-level grouping is the owner's own, already in the report: five verdicts roll up to
four speeds. It is normalized into `Status` > `Speed`: two hops from the fact, keys hidden, `Speed` has 4 rows. The words come
from `sql/03_rules.sql` (`sql/04_model.sql` holds the two lookup lists). `Dead` never occurs in this data but stays, so the charts
keep the same words and colours if it ever does.

## Where the tables come from

Power BI reads one view per table from the warehouse (`sql/04_model.sql`, rebuilt by the `rules` step of the daily run):
`fact_sales`, `fact_stock`, `dim_item`, `dim_store`, `dim_status`, `dim_speed`. Only `Date` is made in DAX:

```dax
Date =
VAR FirstDay = MIN ( Sales[Date] )
VAR LastDay = MAX ( Sales[Date] )
RETURN
    ADDCOLUMNS (
        CALENDAR ( FirstDay, LastDay ),
        "Month", FORMAT ( [Date], "mmm yyyy" ),
        "Month Number", YEAR ( [Date] ) * 100 + MONTH ( [Date] )
    )
```

It is marked as the date table (`dataCategory: Time`, `Date` is the key); `Month Number` (201301 to 201712) sorts `Month`. Auto
date/time is off. Stock value is not stored: `Stock Value` multiplies `On Hand` by `Item[Unit Cost]` row by row.

## Refresh size

913,000 rows in each fact. Columns are whole numbers and dates only, apart from three decimals (`Safety Stock Qty`,
`Reorder Point Qty`, `Days of Cover`): `Sales` has 4 columns and `Stock Snapshot` 12. Dropped from the old 16-column table because
no measure or visual used them or because they could be computed: `Daily Demand`, `Daily Units Received`, `Stock Value Amount`
(now `Unit Cost` x `On Hand`), and `Daily Units Sold` moved to `Sales`. The trade-off: more tables mean one more hop for status
(`Stock Snapshot` > `Status` > `Speed`) and two scans of 913,000 rows instead of one; no refresh timing was measured, so no speed
claim is made.

## Hidden columns

Every key and foreign key is hidden (`Date` on both facts, the `... Key` columns, `Month Number`), as are the amounts used only by
measures (`Units Sold`, `Safety Stock Qty`, `Stockout Start`, `Flagged in Time Flag`). `On Hand`, `On Order`, `Days of Cover`,
`Reorder Point Qty` and `Order Qty` stay visible: the reorder table shows them shelf by shelf. Implicit measures are off
(`discourageImplicitMeasures`): every number comes from a measure in `03-measures.dax`. Every table, column and measure has a
description (Model view tooltips).

## Sort by column and formats

| Column | Sort by | Why |
|---|---|---|
| `Date[Month]` | `Date[Month Number]` | Months run Jan 2013 to Dec 2017, not alphabetically |
| `Status[Status]` | `Status[Status Key]` | Out of stock first, then Reorder, OK, Overstock, Dead |
| `Speed[Speed]` | `Speed[Speed Key]` | Fast, Slow, Dead, Empty |

Whole numbers use `#,0`, `Days of Cover` `0.0`, `Unit Cost` `$#,0.00`, the date `d mmm yyyy`; store and item numbers are plain.

## Display folders

| Folder | Measures |
|---|---|
| 1 Reorder list | Selected Day (hidden), Items to Reorder, Units to Order, Out of Stock Items, Store Items, Stock Value |
| 2 Stock vs reorder point | Units Sold, Empty Shelf Days, Stock On Hand, Reorder Point, Safety Stock, Stock When Flagged |
| 3 Slow stock | Slow Stock Value, Slow Stock Share, Slow Stock Share Latest |
| 4 Stock-outs | Stock-outs, Stock-outs Flagged in Time, Flagged in Time Text |

## What changed from the old model (6 tables, 4 relationships, one wide `StockRule`)

| Old | New | Why |
|---|---|---|
| `StockRule` (913,000 rows, sales and stock and verdict mixed) | `Sales` + `Stock Snapshot` | Two processes, two grains of meaning (M1, M2) |
| `Item` (one column) | `Item` with number, unit cost, lead days | Real attributes from the items file; the cost prices the stock |
| `Store` (DAX `DISTINCT` of the fact) | `Store` from the warehouse | A conformed dimension must not be derived from one fact |
| `Status` with `Speed` as a column, DAX `DATATABLE` | `Status` > `Speed`, from the warehouse | M4/M7, and one source of truth for the words |
| Text `status` as the fact's foreign key | `Status Key` (whole number) | M8 |
| `Date` built from `StockRule[date]` | `Date` built from `Sales[Date]` | The fact it comes from was split |
| 4 relationships | 8 | Two facts share three dimensions |
| 8 of 25 columns described | every table, column and measure described | M11 |

Three measures behave differently above the day level, on purpose: `Stock On Hand`, `Reorder Point` and `Safety Stock` now read the
closing value of the last day in view (they summed the days before, which is wrong for a balance). On a single day, which is
every card and chart of the three pages, they return the same numbers.
