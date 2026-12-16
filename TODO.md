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

- [ ] **T-7. Fine groups and overlap on the page.** `data/processed/themes.csv` stores a fine group per themed org (348 groups holding 1,404 orgs) and `near_themes` (1,051 orgs have one). Not shown yet; wait for use of the broad themes. Since 2026-12-04 themes are frozen, and orgs placed later by their neighbours get no fine group. Possible forms: tags on the card, a second level under the Theme filter.
- [ ] **T-8. Recheck the CRA 2025 list** (dataset `4b60228a-2b78-45d3-8e05-f7150b8fe8d8`). On 2026-12-05 it held 79,174 Identification rows against 84,057 for 2024, and 2,239 of the 2,430 map charities, so it was still filling. Move the map to it (and 2024 into `HISTORY`) once its count is near 2024's. Rechecked 2026-12-16: unchanged (Identification `last_modified` 2026-11-12). CRA seems to update in batches, not as returns arrive: the 2024 list came out 2026-03-06, and all of 2021–2024 were re-uploaded together on 2026-11-12/13. So the 2025 list may stay as it is until the next batch. Recheck monthly (next around 2027-01-15), not weekly.
- [ ] **T-3. Geographic view** as a secondary view.
- [ ] **T-4. Other directories** (211 Alberta, InformAlberta, ECVO): no open licence was found on 2026-11-14. Using one needs the publisher's permission first.

### Waiting on the owner

- [ ] **Owner runs:** `Press Sync in the claude.ai Project for data/DATA.md and docs/SPEC_map.md` — PRs #18 and #20 changed them, and the web side can't tell it is stale · confirm: `the owner says both paths are synced; no check from this box can see the Project` · low, before the next Claude web chat · since 2026-11-24
- [ ] **Owner runs:** `Open https://peterfriedrich.github.io/edmonton-nonprofit-map/ on a real phone and a desktop browser; try the Filters fold, pan/pinch, the gift sections on #122437072RR0001, and the shortlist: add two charities, Download CSV, open the copied link in another browser` — this box has no web fonts or touch, so headless checks (PRs #11, #12, #18) can't show wrapping or gestures · confirm: `the owner reports what they saw; close this item and archive it` · low · since 2026-11-20

## Done

Closed items moved out of `## Open work` live in **`docs/TODO_archive.md`** — one line each below, reasoning there.

- [x] **T-9. Shortlist: the use path after finding a charity.** — DONE 2026-12-10 · `docs/TODO_archive.md`

- [x] **T-2. Registry-only tier:** — DECIDED 2026-12-05 · `docs/TODO_archive.md`

- [x] **T-6. Registration age** — 2026-12-05 · `docs/TODO_archive.md`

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
