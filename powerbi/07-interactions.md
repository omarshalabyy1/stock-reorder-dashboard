# 7. Interactions and filters

Already set in the report (`visualInteractions` in each `page.json`). The report setting "cross filtering instead of cross
highlighting" is on (`defaultFilterActionIsDataFilter`), so a click on a bar filters the other visuals instead of greying part
of each bar.

## Rules on every page

- **Slicers never filter each other:** every day, store and item always stay pickable.
- Cards are never a source: clicking a card selects nothing.

## Per page

| Page | What a click does |
|---|---|
| 1 Reorder list | The table filters nothing: it is the list to read or export. A status in the bars narrows the table to the shelves on the list with that status; the cards and slicers stay on the whole day, so the day's totals never change by a click |
| 2 One shelf | A month in the columns zooms the cards and the line to that month (click it again to clear). The line filters nothing: one day of one shelf is already readable from the tooltip |
| 3 Slow stock | The Day slicer does not filter the month-end line (it always shows every month end, so the day picked can be read against the history). A speed in the bars sets the cards only. An item in the top-items columns sets the cards, the speed bars and the line (its own month-end history) |

## Filters

| Level | Filter | Why |
|---|---|---|
| Visual: page 1 table | `Order Qty` is greater than 0 | The table is the reorder list: only shelves with something to order |
| Visual: speed bars (page 3) | `Status[Speed]` is not "Empty" | Empty shelves hold no stock value; the chart shows fast, slow, dead |
| Visual: top slow items (page 3) | `Item[Item Number]` Top 15 by Slow Stock Value | Fifteen columns stay readable; the rest are in the card total |
| Page and report | none | Each page's slicers do the filtering, visibly |

## Not used, and why

- **Drill-through, bookmarks and tooltip pages:** none. The three sidebar buttons are the whole navigation.
- **Synced slicers:** none. Pages 1 and 3 both have a Day slicer, but they open on different days on purpose; page 2 shows one shelf over a range of days.
