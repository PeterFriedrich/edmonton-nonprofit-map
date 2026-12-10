# TODO — archive of CLOSED items

Closed work moved out of `TODO.md` so the file that is read at the start of **every** session carries only live work. **Nothing here is a to-do.**

`TODO.md`'s `## Done` section keeps a one-line entry for each of these, so the *never redo a closed item without asking* rule still works by grepping there; this file holds the reasoning behind each one.

Items are verbatim as they were closed, newest-moved first in the order they appeared in `TODO.md`. Line numbers and "next up" markers inside them are historical — do not act on them.

---

- [x] **T-9. Shortlist: the use path after finding a charity.** — DONE 2026-12-10. The owner chose a shortlist over a mailing address on the card or a how-to note (2026-12-10): a card button adds a charity; "Your shortlist (n)" lists them with Remove, Download CSV, Clear and a share link `?shortlist=BN,…`; a shared link opens "Shared shortlist" with "Add these to my shortlist" and never overwrites the visitor's own list. Kept in `localStorage` only. Unknown or repeated BNs are counted in a note, never dropped silently; CSV cells are quoted and a leading `= + - @` gets an apostrophe. Guards in `tests/test_build_site.py` (three node tests), each red with its bug put back. Headless check: card add, the list, the stored value, a shared link with a bad and a repeated BN, and no CSP violation on Download CSV; the saved file itself and a real phone are not checked from this box.

- [x] **T-2. Registry-only tier:** the Alberta listing's active non-profits that are not CRA charities, as name-only entries. Decided 2026-12-05: the owner chose to build it and took all four recommendations in `docs/PLAN_registry_tier.md` §3. Built the same day: `src/build_registry.py` writes `site/data/registry.json` (6,617 entries), and the page lists them separately (`docs/DECISIONS.md` 2026-12-05).

- [x] **T-6. Registration age** on the card and as a filter (owner chose both, 2026-12-05; `docs/DECISIONS.md` 2026-12-05). The stand-in is the first CRA yearly list a charity is on: no CRA source carries a registration date (`data/DATA.md` §"CRA List of Charities, earlier years"). **Step 1 done** on branch `t6-cra-history`: `src/download_cra.py` fetches the 1990–2023 Identification files into `data/raw/cra_charities_<year>/`. **Step 2, still to do:**
  - `src/build_orgs.py`: new column `listed_since` (first year with the BN, 1990–2024) and flag `listing_gap` (missing from a year between that and 2024). Read the history files as `download_cra.HISTORY_ENCODING`; a missing year stops the build. Add the column to the test's `ALLOWED_COLUMNS` too.
  - `src/build_site_data.py`: field `listed_since` (int) in `FIELDS` and in `tests/test_site_data_file.py`; source header `listed_since_from: 1990` and `list_year: 2024`, so the page can say "1990 or earlier" and compute bands.
  - `site/app.js` + `site/index.html`: card line "On CRA's charity list since YEAR" ("since 1990 or earlier" at the floor); filter "On CRA's list since" with bands from `list_year`: last 5 lists (2020–2024, 260 orgs), 2010–2019 (439), 1991–2009 (807), 1990 or earlier (924); add to `state`, `matches`, `filtering`, `bind` and Reset; `FLAG_TEXT` for `listing_gap`.
  - Guards: the floor marker exactly when the first year is 1990; every org on the 2024 list; a raw-data test recounting `listed_since` independently. Break each on purpose.
  - Docs: `docs/ASSUMPTIONS.md` row (first-listed year ≈ registration year, unproven: runs late by the time to a first return, likely 0–2 years); `docs/SPEC_map.md` card and filter lines (synced file).

- [x] **T-5. Name the broad themes.** Closed 2026-12-04: named in `data/theme_names.csv` (49 themes, 39 names, 8 groups), themes frozen; `docs/SPEC_map.md` §4, DECISIONS 2026-12-04. `src/themes.py` (2026-12-02) gives 49 themes labelled by their three most distinctive words, e.g. `pastoral · weekly · care`. Name them with the owner. Names need a home that survives a rerun: match new themes to old ones by shared members before reusing a name. About 12 of the 49 are church themes; decide whether to merge them.

- [x] **Decide the fix for gift links that name the wrong charity** — DONE 2026-11-27: caption on the card plus a local guard on the size (`docs/DECISIONS.md`) (2026-11-26 audit, L2 CONDITIONAL): caption only, withhold a link on a name mismatch, or a hand-kept exception list. Options and recommendation in `docs/FINDINGS_gift_links.md`; premise A2 in `docs/ASSUMPTIONS.md`.


- [x] **Funding links between orgs** from the CRA qualified-donees file, as a second way orgs relate.

- [x] **Replace `README.md`**, which is still the template's own README, with this project's.


- [x] **Embed descriptions, lay them out in 2D, compute nearest neighbours.** Plan first (new module): model, layout method, how orgs with no description appear. Check `df -h /` before installing a model. DONE 2026-11-20: `src/embed_programs.py`, `src/layout.py`, `data/processed/layout.csv`; reasoning in `docs/SPEC_map.md` §4.

- [x] **Build the org table.** Edmonton and ring filter, decoded category and sub-category, `area` and municipality, revenue band and paid staff (confirm the T3010 line numbers against CRA's data dictionary first). Unmatched or missing records are flagged, not dropped. Done when a test asserts the row count against the raw file and that every row has `area`.

- [x] **Guard: no director or officer name in any output.** Owed with the first output file; the 2026-11-14 decision row then cites it in place of `[unverifiable]`.

- [x] **Answer the fit table** in `docs/CHANGE_PIPELINE.md` (every row is still `not evaluated`), and list this repo's risk paths.

- [x] **Settle the metro-ring place list.** DONE 2026-11-17: `config/boundary.json`, the 12 other metro-board municipalities. Seven places were measured; find the rest (smaller towns, county hamlets) from the CRA `City` values in Alberta and propose the list to the owner. Done when the list is in one config file and has a `docs/DECISIONS.md` row.

- [x] **Ingest the CRA 2024 files and the Alberta listing.** Downloaders in `src/` for CRA identification, charitable programs and the financial files, and the Alberta Non-Profit Listing, each failing hard when its row count differs from the publisher's. Done when the raw files are in `data/raw/` and `data/DATA.md` records columns, counts and vintage for each.
