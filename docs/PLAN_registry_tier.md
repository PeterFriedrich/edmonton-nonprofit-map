# Plan: the registry-only tier

Status: **decided 2026-12-05 and built** (`src/build_registry.py`, `docs/DECISIONS.md` 2026-12-05). The owner chose to build the tier and took every recommendation in §3. The build re-measured the counts (8,470 rows in the boundary once the spellings below are added, 1,694 map and 111 off-map name matches, 48 loose matches, 6,617 entries); the figures below are the proposal's. Measured 2026-11-29 on the files in
`data/raw_manifest.json` (CRA 2024 list retrieved 2026-11-13, Alberta listing
2026-11-14). The measurement scripts are in session scratch, not the repo; the
tier's module would reproduce these numbers as tests (step 2 below).

The tier would add the Alberta Non-Profit Listing's active non-profits that are
not CRA charities, as name-only entries (`docs/SPEC_map.md` §2;
`docs/DECISIONS.md` 2026-11-14).

## 1. What was measured

**The universe.** 28,592 listing rows are `Active` province-wide, and 8,459
of them have a `City` that `config/boundary.json` places in the boundary
(6,813 in Edmonton). Another 114 active rows have no city and are not placed.
About 12 rows use a spelling for a place in the boundary that is missing from
the CRA list: `STRATHCONA COUNTY` (2), `STRATHCONA`, `ST.  ALBERT` with two
spaces, `JOSEPHBURG`, `PARKLAND`, `EDMONTON INTERNATIONAL AIRPORT` (5) and
`CFB EDMONTON`.

**Matching names to CRA.** Names were compared at three strictness levels:
- upper case, `&` as AND, punctuation and spacing ignored;
- the same, plus a leading THE and trailing INC, LTD, CORP and the like dropped;
- the same, plus all spaces dropped.

Each listing name was checked against each map charity's legal and account
names:

| Active rows in the boundary | Rows |
|---|---|
| Match a map charity | 1,693 (1,667 at the strictest level) |
| Match a CRA charity that is not on the map | 111 (the CRA address is elsewhere: Calgary 14, Ontario 13, BC 9, …) |
| Match no CRA charity | 6,655 (5,326 Edmonton, 1,329 ring) |

**Exact matches can be trusted even when the cities differ.** In 113 of the
1,693 matches, the listing's city puts the organization in a different
municipality from its CRA address. All 20 sampled are the same organization
(e.g. `FORGET ME NOT CAT SANCTUARY SOCIETY`, Edmonton vs St. Albert). The
names are distinctive enough that a mailing address explains the difference.

**Some map charities hide in the 6,655.** Searching the other way, 1,818 of
the 2,430 map charities (75%) are in the listing under some status; 72 of
those are listed only as struck or otherwise not active. Of the 612 not found:
- **About 60 are a disguised exact match.** A looser match was tried: accents
  dropped, SOCIETY and ASSOCIATION dropped, SAINT read as ST, and the charity's
  own place words dropped. A place word may be dropped only when it is the
  charity's own municipality, so `SHERWOOD PARK UNITED CHURCH` does not match
  `MORINVILLE UNITED CHURCH`. That finds 63 pairs. By hand, about 60 are clearly
  the same organization (`HOPE LUTHERAN CHURCH` / `HOPE LUTHERAN CHURCH
  EDMONTON`) and about 3 are doubtful.
- **About 10 more are typos** that only a fuzzy score finds (`HIGHLANDS BAPTIST
  CHURC…`, `POTALA BUDDIST SOCIETY`).
- **The rest, about 540, are not in the listing at all.** This is expected:
  trusts, federal and private-act bodies, and churches incorporated another way
  are not Alberta registrations. This part was not checked further.

So after the exact match, roughly 70 of the 6,655 (about 1%) are map charities
that would appear twice.

**What the remaining rows are.** By legal type: Alberta Society 4,394,
Religious Society 758, Non-Profit Private Company 723, Extra-Provincial 519,
Non-Profit Public Company 211, and 50 others. 2,395 (36%) were registered in
2020 or later. 146 names are numbered (`2631251 ALBERTA SOCIETY`). No name
appears twice.

A crude keyword pass (first match wins, unverified) puts about 880 as religious,
800 sport and recreation, 570 cultural, 530 school or parent groups, 380 service
and hobby clubs, 370 community leagues and residents' or homeowners'
associations, 350 health and social, 190 arts, 170 professional or trade, and
2,400 none of these. Province-wide bodies with an Edmonton address are common
(`ALBERTA FIRE CHIEFS ASSOCIATION`).

## 2. Proposed design

Convention followed: `docs/DECISIONS.md` 2026-11-20, under which "an org with no
description is listed and flagged but not placed". That row also rejected
placing undescribed orgs by a proxy (sub-category), so registry orgs would not
be placed either, by name embedding or by keyword.

1. **Universe:** `Status == Active` and a city in the boundary. Add the Alberta
   spellings above to `config/boundary.json`, collapse runs of spaces before
   lookup, and count the rows dropped for having no city (no silent drops).
   `CFB EDMONTON` needs a ruling: the base is at Namao, in Sturgeon County.
2. **Exclusion:** a row whose name matches any CRA charity at the three
   strict levels is not a registry entry. That covers both on-map (1,693) and
   off-map (111) charities, and the counts are reported. The place-consistent
   loose match (63) is also excluded, so a charity doesn't appear twice; the
   cost is about 3 real registry orgs hidden. The ~10 typo duplicates remain,
   and the page says so. Guards: the counts are pinned in bands, and a test
   asserts that no entry's strict name equals a map charity's.
3. **Output:** a new file, `site/data/registry.json`. Each entry has the
   legal name, legal type, municipality, `area` and registration year. That is
   a new output schema, so it needs a `DECISIONS.md` row and guards in the
   style of `test_output_columns_are_exactly_the_approved_ones`.
4. **Left out:**
   - **postal code:** a small society's registered office is often a
     member's home;
   - **status:** every entry is active;
   - **any category:** the listing has none, and a keyword guess would look
     like data.
5. **Page:** a searchable, filterable list ("Other registered non-profits,
   name only"), separate from the map and from the charity list. It filters by
   area, municipality, legal type and registration year. No dots.
6. **Module:** `src/build_registry.py`, after `src/build_orgs.py`, reading
   `listing.xlsx` and `orgs.csv`.

## 3. For the owner to decide

1. **Whether the tier is worth it.** It would hold about 6,590 name-only
   entries, 2.7 times the map's 2,430 charities. A third were registered
   since 2020, and many are homeowners', trade or province-wide bodies a pro
   bono group would skip. The tier's value is a name to search for, not a
   relation.
2. **The loose-match exclusion** (step 2): hide about 3 real orgs to keep
   about 60 charities from appearing twice. Recommended: yes.
3. **No postal code** (step 4). Recommended: leave it out.
4. **A separate list** (step 5), rather than merging these names into the
   charity list. Recommended: separate, so a name-only entry is never mistaken
   for a charity with a card.
