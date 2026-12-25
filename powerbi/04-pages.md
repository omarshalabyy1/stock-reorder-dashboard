# 4. Pages and visuals

Three pages, as in the project's plan, canvas 1280 × 720. The look (dark sidebar, page grey, white rounded cards, icon tiles)
is **drawn into each page's background image** (`backgrounds/*.svg`, rendered to
`stock-reorder.Report/StaticResources/RegisteredResources/bg_*.png`); every chart, card and table is a real Power BI visual
placed on a card. The exact rectangles are in `layout.json`, the design choices in `03-design-brief.md`. Colours come from
`05-theme.json` (blue `#2563EB`, navy `#0E1630`, danger `#C2410C`: danger means "too late", "empty" or "slow" only). Numbers on
cards show in full (no K or M).

Every page title is a question the owner asks, in plain words. The sidebar buttons switch pages.

| # | Page (button) | Title | Saved view |
|---|---|---|---|
| 1 | Reorder list | What do I reorder this week? | Day 16 Jul 2017 (the list has 111 shelves), all stores |
| 2 | One shelf | Why did this shelf run out? | Store 1, Item 15, 1 Jun to 31 Aug 2017 |
| 3 | Slow stock | Where is my cash tied up? | Day 31 Dec 2017 (36.9% slow), all stores |

The saved days were picked from the data: on the last day (31 Dec 2017) the reorder list is empty, so page 1 opens on a day with
a real list; page 3 opens on the last day.

## 1 Reorder list (the hero)

| Visual | Fields | Notes |
|---|---|---|
| Slicers Day (single, dropdown), Store (dropdown) | `Date[Date]`, `Store[Store Number]` | header |
| 5 KPI cards (the pain) | Items to Reorder ("Shelves to reorder"), Units to Order, Out of Stock Items ("Empty shelves", red), Flagged in Time Text ("1,643 of 4,052", all days), Slow Stock Share Latest ("Slow stock, latest day", red) | the first three follow the Day slicer; the last two ignore it |
| Table "Shelves to order, most urgent first" | `Store[Store Number]`, `Item[Item Number]`, `Stock Snapshot` On Hand, On Order, Days of Cover (red below 4), Reorder Point Qty, Order Qty (data bars) | visual filter `Order Qty > 0`, sorted by Days of Cover ascending, no totals; three quarters of the page |
| Bars "Shelves by status" | `Status[Status]`; Store Items | Out of stock red, Reorder blue, OK grey, Overstock navy, Dead slate |

## 2 One shelf

| Visual | Fields | Notes |
|---|---|---|
| Slicers Store, Item (dropdowns), Days (between) | `Store[Store Number]`, `Item[Item Number]`, `Date[Date]` | header |
| 4 KPI cards | Empty Shelf Days ("Days the shelf closed empty", red), Units Sold, Stock-outs, Stock-outs Flagged in Time | over the days in view |
| Line "Did the stock cross the reorder point before the shelf ran out?" | `Date[Date]` (continuous); Stock On Hand (navy, solid), Reorder Point (blue, dashed), Safety Stock (slate, dotted), Stock When Flagged (red dots) | tooltip adds Units Sold |
| Columns "Which months did the shelf sit empty?" | `Date[Month]`; Empty Shelf Days | clicking a month zooms the cards and the line to it |

The red dots sit on the days the shelf was on the reorder list; the shelf empties on Thursdays, the day before the Friday delivery.

## 3 Slow stock

| Visual | Fields | Notes |
|---|---|---|
| Slicers Day (single, dropdown), Store | `Date[Date]`, `Store[Store Number]` | header |
| 3 KPI cards | Stock Value ("Stock value at cost"), Slow Stock Value ("Cash in slow items", red), Slow Stock Share ("Share in slow items", red) | on the day picked |
| Bars "Stock value by speed: fast, slow, dead" | `Status[Speed]`; Stock Value | Empty filtered out; Fast blue, Slow red, Dead slate |
| Columns "Which items hold the most slow stock?" | `Item[Item Number]`; Slow Stock Value | Top N 15 by Slow Stock Value |
| Smooth line "How much of my stock is slow at each month end?" | `Date[Month]`; Slow Stock Share | the Day slicer does not filter it |

Every visual has alt text, a name that says what it is (`v08TableReorderList`) and a unique tab order.
