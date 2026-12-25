# Power BI: the stock reorder report

The report reads the local warehouse (six views of `sql/04_model.sql` in PostgreSQL) and answers the questions of an owner who
runs out of stock while cash sits in slow items. Three pages, each titled with the question it answers:

| Page | Question |
|---|---|
| Reorder list | What do I reorder this week? |
| One shelf | Why did this shelf run out? |
| Slow stock | Where is my cash tied up? |

The first page opens on a headline row of the pain (shelves to reorder, units, empty shelves, how many stock-outs were
flagged in time, how much stock is slow) and the reorder list below it is the hero.

Open **`stock-reorder.pbip`** in Power BI Desktop. It is a PBIP project: the model is TMDL
(`stock-reorder.SemanticModel/definition/`) and the report is PBIR (`stock-reorder.Report/definition/`), so every change is a
readable diff. **Start with [`08-build-checklist.md`](08-build-checklist.md)**: start the warehouse, open, refresh, check
the numbers, take the page images. It points to the other files:

| File | What it holds |
|---|---|
| [`01-power-query.md`](01-power-query.md) | Five queries on the local warehouse, one per table, and the stock-out flags |
| [`02-model.md`](02-model.md) | Seven tables: two facts (`Sales`, `Stock Snapshot`), four dimensions, `_Measures`; grain of each, seven relationships, the second-fact check, hidden columns, sort, display folders, with the reason for each |
| [`03-measures.dax`](03-measures.dax) | The `_Measures` table and its 18 measures, grouped by folder |
| [`04-pages.md`](04-pages.md) | Three pages: visuals, fields, saved view |
| [`05-theme.json`](05-theme.json) | The theme of the report (View > Themes > Browse for themes) |
| [`06-checks.md`](06-checks.md) | The numbers before and after the redesign (`baseline.json`), then every card and chart with its SQL; row counts in [`numbers.json`](numbers.json) |
| [`07-interactions.md`](07-interactions.md) | Which visual filters which, per page |
| [`08-build-checklist.md`](08-build-checklist.md) | Prepare, open, refresh, check, screenshot |
| [`03-design-brief.md`](03-design-brief.md), `spec.json`, `layout.json`, `brand/`, `backgrounds/` | The design: brief, page spec, card rectangles, palette, the drawn page backgrounds (SVG) |

## To change something

| Change | Edit |
|---|---|
| A page's look (sidebar, cards, icons, cover) | `spec.json`, then rerun the kit's `make_frames.py` (it redraws `backgrounds/*.svg` and the PNGs) |
| Colours | `brand/brand.json`, then rebuild `05-theme.json` with the kit's `make_theme.py` |
| A number or rule | the measure in `03-measures.dax` and the same measure in `_Measures.tmdl`; rules in `sql/03_rules.sql`; a column of a table in `sql/04_model.sql` and its `.tmdl` file |
| The diagram and Model view layout | `python powerbi/diagram.py` (reads the TMDL files) |
| The numbers must not change | `python analysis/baseline.py` (identical to `baseline.json`, or it lists the differences) |
| Thresholds (service level, overstock days) | `config/client.yaml`, then rerun the DAG and press Refresh |

After a new day of data, run the DAG (or `python pipeline.py`) and press **Refresh** in Power BI.

The page images go in `docs/screenshots/` (`08-build-checklist.md`, step 9). Only the project's own numbers are on the
pages: the report names no client and carries no logo.
