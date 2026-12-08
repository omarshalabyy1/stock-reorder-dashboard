# 2. The model

A star: one fact table, `StockRule`, with four small tables around it that every slicer and axis
uses. It is written as TMDL in `stock-reorder.SemanticModel/definition/`; open **Model view** (the third
icon on the left) to see it.

## Tables

| Table | Grain (one row per) | Key | Rows | Made by |
|---|---|---|---|---|
| `StockRule` | day, store and item | `date` + `store` + `item` | 913,000 | Power Query (`01-power-query.md`) |
| `Item` | item | `item` | 50 | Power Query |
| `Store` | store | `store` | 10 | DAX table, below |
| `Status` | status word | `status` | 5 | DAX table, below |
| `Date` | day, 2013-01-01 to 2017-12-31 | `Date` | 1,826 | DAX table, below |
| `_Measures` | holds the measures only | none | 1 (hidden column) | Power Query (empty table) |

There are no calculated columns on the fact table. Implicit measures are off (`discourageImplicitMeasures`): every number
comes from a measure in `03-measures.dax`.

## The three DAX tables

```dax
Date =
VAR FirstDay = MIN ( StockRule[date] )
VAR LastDay = MAX ( StockRule[date] )
RETURN
    ADDCOLUMNS (
        CALENDAR ( FirstDay, LastDay ),
        "Month", FORMAT ( [Date], "mmm yyyy" ),
        "Month Number", YEAR ( [Date] ) * 100 + MONTH ( [Date] )
    )
```

Why: one row per day with no gaps, so months group correctly and the Day slicer lists every day.
`Month Number` (201301 to 201712) sorts `Month`.
It is marked as the date table (`dataCategory: Time`, `Date` is the key). Auto date/time is off.

```dax
Store =
DISTINCT ( StockRule[store] )
```

Why: one Store slicer that filters the fact table through a relationship, as a star schema should.
`DISTINCT` (not `VALUES`) avoids a circular dependency when the relationship is created.

```dax
Status =
DATATABLE (
    "status", STRING,
    "Status Order", INTEGER,
    "Speed", STRING,
    "Speed Order", INTEGER,
    {
        { "Out of stock", 1, "Empty", 4 },
        { "Reorder", 2, "Fast", 1 },
        { "OK", 3, "Fast", 1 },
        { "Overstock", 4, "Slow", 2 },
        { "Dead", 5, "Dead", 3 }
    }
)
```

Why: the five words from `sql/03_rules.sql` in a fixed order, most urgent first. `Speed` groups them the way the
owner thinks about cash: **Fast** (Reorder, OK), **Slow** (Overstock: more than 30 days of cover), **Dead**
(stock with no sale in the forecast window). Dead never occurs in this data but stays, so the charts keep the same
words and colours if it ever does. "Empty" shelves hold no stock value and are filtered out of the speed charts.

## Relationships

| From (many) | To (one) | Cardinality | Cross-filter direction | Active | Why |
|---|---|---|---|---|---|
| `StockRule[date]` | `Date[Date]` | Many to one | Single | Yes | The Day slicer, the date range and the month axes |
| `StockRule[store]` | `Store[store]` | Many to one | Single | Yes | The Store slicers and the by-store charts |
| `StockRule[item]` | `Item[item]` | Many to one | Single | Yes | The Item slicer and the top-items charts |
| `StockRule[status]` | `Status[status]` | Many to one | Single | Yes | The status and speed charts and the Slow Stock Value measure |

Why single direction everywhere: filters flow from the small tables to the fact table, never back, so every
number has one meaning.

## Hidden columns

Slicers and axes always use the small tables, so the fact table's keys (`date`, `store`, `item`, `status`) and the
raw amounts used by measures only (Daily Units Sold, Daily Units Received, Stock Value Amount, Daily Demand,
Safety Stock Qty, Stockout Start, Flagged in Time Flag) are hidden, as are `Month Number`, `Status Order` and `Speed Order`.
`On Hand`, `On Order`, `Days of Cover`, `Reorder Point Qty` and `Order Qty` stay visible: the reorder table shows them shelf by shelf.

## Sort by column and formats

| Column | Sort by | Why |
|---|---|---|
| `Date[Month]` | `Date[Month Number]` | Months run Jan 2013 to Dec 2017, not alphabetically |
| `Status[status]` | `Status[Status Order]` | Out of stock first, then Reorder, OK, Overstock, Dead |
| `Status[Speed]` | `Status[Speed Order]` | Fast, Slow, Dead |

Whole numbers use `#,0`, `Days of Cover` `0.0`, the date `d mmm yyyy`; store and item are plain numbers. Every other
number comes from a measure with its own format string.

## Display folders

| Folder | Measures |
|---|---|
| 1 Reorder list | Selected Day (hidden), Items to Reorder, Units to Order, Out of Stock Items, Store Items, Stock Value |
| 2 Stock vs reorder point | Units Sold, Empty Shelf Days, Stock On Hand, Reorder Point, Safety Stock, Stock When Flagged |
| 3 Slow stock | Slow Stock Value, Slow Stock Share, Slow Stock Share Latest |
| 4 Stock-outs | Stock-outs, Stock-outs Flagged in Time, Flagged in Time Text |
