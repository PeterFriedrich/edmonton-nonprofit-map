# TODO

The source of truth for what's left. Read first every session; update in place.

**Format contract** (`tools/todo_archive.py` depends on it): top-level items are
`- [ ]` / `- [x]` lines directly under `## Open work`; `###` sub-headings may
group them; closed items are moved to `docs/TODO_archive.md` by the tool, which
leaves a one-line stub under `## Done`. An open item can be stale — reproduce the
symptom and re-measure the stated cause before acting on it.

**Item IDs** (`tools/todo_ids.py`, checked by `tests/test_todo_ids.py`): each
item line starts `- [ ] **T-12. Title.**`. An ID is never reused or renumbered,
and the `## Done` stub keeps it. `python tools/todo_ids.py --next` gives the next
free one; `--assign` numbers items that have none (the check is off until a repo's
first ID). Sub-steps are cited as
"T-12 step 3". `Owner runs:` lines take no ID.

**By-hand actions** only the owner can do (a command a session's permissions
block, a settings change) go under `### Waiting on the owner`, the last group in
`## Open work`, one line each, so they can be collated across repos with
`grep -n '^- \[ \] \*\*Owner runs:'` (anchored, so this example doesn't match):
``- [ ] **Owner runs:** `<command or action>` — why · confirm: `<check>` · urgency · since YYYY-MM-DD``
The SessionStart hook lists the open ones; run each `confirm:` check and tick
the lines that pass.

## Open work

### Housekeeping

- [ ] **T-1. Decide whether to tell CRA's open-data team** about the three CRA rows in `docs/DATA_ISSUES.md` (CSV vs API, donee business numbers, the 0155 sub-codes). A draft is in `/home/opc/research/edmonton-nonprofit-map/`; all NOT SENT. The draft includes the on-map typo class found in the 2026-11-26 audit (`docs/FINDINGS_gift_links.md` L2).

### Later

- [ ] **T-6. Registration age** on the card and as a filter (owner chose both, 2026-12-05; `docs/DECISIONS.md` 2026-12-05). The stand-in is the first CRA yearly list a charity is on: no CRA source carries a registration date (`data/DATA.md` §"CRA List of Charities, earlier years"). **Step 1 done** on branch `t6-cra-history`: `src/download_cra.py` fetches the 1990–2023 Identification files into `data/raw/cra_charities_<year>/`. **Step 2, still to do:**
  - `src/build_orgs.py`: new column `listed_since` (first year with the BN, 1990–2024) and flag `listing_gap` (missing from a year between that and 2024). Read the history files as `download_cra.HISTORY_ENCODING`; a missing year stops the build. Add the column to the test's `ALLOWED_COLUMNS` too.
  - `src/build_site_data.py`: field `listed_since` (int) in `FIELDS` and in `tests/test_site_data_file.py`; source header `listed_since_from: 1990` and `list_year: 2024`, so the page can say "1990 or earlier" and compute bands.
  - `site/app.js` + `site/index.html`: card line "On CRA's charity list since YEAR" ("since 1990 or earlier" at the floor); filter "On CRA's list since" with bands from `list_year`: last 5 lists (2020–2024, 260 orgs), 2010–2019 (439), 1991–2009 (807), 1990 or earlier (924); add to `state`, `matches`, `filtering`, `bind` and Reset; `FLAG_TEXT` for `listing_gap`.
  - Guards: the floor marker exactly when the first year is 1990; every org on the 2024 list; a raw-data test recounting `listed_since` independently. Break each on purpose.
  - Docs: `docs/ASSUMPTIONS.md` row (first-listed year ≈ registration year, unproven: runs late by the time to a first return, likely 0–2 years); `docs/SPEC_map.md` card and filter lines (synced file).
- [ ] **T-7. Fine groups and overlap on the page.** `data/processed/themes.csv` stores a fine group per themed org (348 groups holding 1,404 orgs) and `near_themes` (1,051 orgs have one). Not shown yet; wait for use of the broad themes. Since 2026-12-04 themes are frozen, and orgs placed later by their neighbours get no fine group. Possible forms: tags on the card, a second level under the Theme filter.
- [ ] **T-8. Recheck the CRA 2025 list** (dataset `4b60228a-2b78-45d3-8e05-f7150b8fe8d8`). On 2026-12-05 it held 79,174 Identification rows against 84,057 for 2024, and 2,239 of the 2,430 map charities, so it was still filling. Move the map to it (and 2024 into `HISTORY`) once its count is near 2024's.
- [ ] **T-2. Registry-only tier:** the Alberta listing's active non-profits that are not CRA charities, as name-only entries. Name matching measured 2026-11-29: about 6,590 entries would remain. The proposal and four owner decisions are in `docs/PLAN_registry_tier.md`. No code until the owner decides.
- [ ] **T-3. Geographic view** as a secondary view.
- [ ] **T-4. Other directories** (211 Alberta, InformAlberta, ECVO): no open licence was found on 2026-11-14. Using one needs the publisher's permission first.

### Waiting on the owner

- [ ] **Owner runs:** `Press Sync in the claude.ai Project for data/DATA.md and docs/SPEC_map.md` — PRs #18 and #20 changed them, and the web side can't tell it is stale · confirm: `the owner says both paths are synced; no check from this box can see the Project` · low, before the next Claude web chat · since 2026-11-24
- [ ] **Owner runs:** `Open https://peterfriedrich.github.io/edmonton-nonprofit-map/ on a real phone and a desktop browser; try the Filters fold, pan/pinch, and the gift sections on #122437072RR0001` — this box has no web fonts or touch, so headless checks (PRs #11, #12, #18) can't show wrapping or gestures · confirm: `the owner reports what they saw; close this item and archive it` · low · since 2026-11-20

## Done

Closed items moved out of `## Open work` live in **`docs/TODO_archive.md`** — one line each below, reasoning there.

- [x] **T-5. Name the broad themes.** — CLOSED 2026-12-04 · `docs/TODO_archive.md`

- [x] **Decide the fix for gift links that name the wrong charity** — DONE 2026-11-27 · `docs/TODO_archive.md`

- [x] **Funding links between orgs** · `docs/TODO_archive.md`

- [x] **Replace `README.md`** · `docs/TODO_archive.md`

- [x] **Embed descriptions, lay them out in 2D, compute nearest neighbours.** — DONE 2026-11-20 · `docs/TODO_archive.md`

- [x] **Build the org table.** — DONE 2026-11-19 · `docs/TODO_archive.md`
- [x] **Guard: no director or officer name in any output.** — DONE 2026-11-19 · `docs/TODO_archive.md`

- [x] **Answer the fit table** — DONE 2026-11-19 · `docs/TODO_archive.md`

- [x] **Settle the metro-ring place list.** — DONE 2026-11-17 · `docs/TODO_archive.md`

- [x] **Ingest the CRA 2024 files and the Alberta listing.** · `docs/TODO_archive.md`
