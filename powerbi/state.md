# state: stock-reorder Power BI report

client: Stock reorder (own portfolio project, no client). logo: no logo, so the site palette is the fallback (accent #2563EB, dark #0E1630). No client or Power BI logo anywhere.

- S0 done 2026-12-08: PBIP with PBIR report; semantic model converted from model.bim to TMDL (definition/), by hand (the pbir CLI is not used).
- S1 done 2026-12-08: three pages (the repo's own plan), titles are business-pain questions (03-design-brief.md, 04-pages.md). KPI formulas in 03-measures.dax.
- S2 done 2026-12-08: no logo, brand/brand.json from the kit's fallback palette.
- S3 done 2026-12-08: 03-design-brief.md (viewed reference images 02 and 05 of 5).
- S4 done 2026-12-08: 05-theme.json (make_theme.py output from brand.json), registered as StockReorderTheme.json. design_gate.py expects `theme.json`; it passed before the file was merged into 05-theme.json.
- S5-S7 done 2026-12-08: make_frames.py (a scratch copy without the cover: three pages only, by the owner's correction), sidebar layout, tiles KPI style, 3D icons. design_gate.py would STOP on the missing cover; not run on purpose. layout.json and backgrounds/ sit in powerbi/ (the script expects the report next to powerbi/, here it is inside).
- S8-S10 done 2026-12-08: existing model fixed (rule 12): stock-out flags added to the StockRule query, business column names, a Speed column on Status, Item reduced to its key, 18 measures (14 original + 4) with descriptions, DAX formatted by DaxFormatter.
- S11 done 2026-12-08: three pages written as PBIR on the drawn backgrounds (generator was a scratch script, not kept in the repo).
- S12 open: Power BI Desktop was not opened here (free RAM 2.7 GB, below the 6 GB rule, and another Analysis Services process was running). pbip_check.py: 0 errors 0 warnings; validate_pbip.py: 0 errors; every report JSON checked against its published schema: 0 problems. Rendering is NOT verified: Omar opens the file, refreshes, and screenshots each page (08-build-checklist.md).

Saved slicer days (chosen from the data): Reorder list 16 Jul 2017 (111 shelves on the list); One shelf store 1, item 15, 1 Jun to 31 Aug 2017; Slow stock 31 Dec 2017 (36.9% slow).

Control totals (06-checks.md) were reproduced in DuckDB from data/input, not in PostgreSQL and not in Power BI.

A six-page variant (cover, overview, stock-outs, data table) was built first and is kept in the shared notes folder: stock-reorder-six-page-variant.
