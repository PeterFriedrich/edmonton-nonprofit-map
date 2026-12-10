# SPEC — Edmonton non-profit map, v1

Scope locked with the owner on 2026-11-14; the site is live at
https://peterfriedrich.github.io/edmonton-nonprofit-map/. The counts in §2 and
§3 were measured on 2026-11-14 from the publishers' files (see
`data/DATA.md`); they size the project and are not published numbers.

## 1. Purpose

A map of non-profits in and around Edmonton, placed by what they do, so
volunteer groups can find organizations to offer pro bono work to. The output is
a static site on GitHub Pages.

## 2. Universe

The map covers **CRA-registered charities only**. The Alberta registry's other
active non-profits in the boundary are a separate **name-only list** (decided
2026-12-05, `docs/PLAN_registry_tier.md`): name, legal type, municipality,
area and registration year, with no card, no dot and no postal code. A listing
name that matches a CRA charity is left out (`src/build_registry.py`).

| Source | Edmonton orgs | What each org has |
|---|---|---|
| CRA List of Charities 2024 | 1,866 | Category and sub-category code, address, free-text program description, financial files |
| Alberta Non-Profit Listing | 6,813 active (15,141 with struck, dissolved and other statuses) | Name, legal type, status, registration date, city, postal code |

Why: the map relates orgs by what they do, and only the CRA files say what an
org does. Of the 1,866 Edmonton charities, 1,769 have an ongoing-program
description (median 245 characters; 56 are under 40 characters). The Alberta
listing has no description and no category, so its orgs can be listed but not
related. The metro ring's descriptions have not been measured.

Rejected: including the registry orgs from the start. Most of the map would be
points with nothing to place them by.

## 3. Boundary

The City of Edmonton **plus the metro ring**, and every org carries the
division: `area` is `edmonton` or `metro_ring`, next to its municipality. The
site shows the division and filters on it.

The ring is the other 12 of the 13 member municipalities of the former
Edmonton Metropolitan Region Board (dissolved 2025): St. Albert, Strathcona
County, Spruce Grove, Leduc, Fort Saskatchewan, Stony Plain, Devon, Sturgeon
County, Morinville, Beaumont, Leduc County and Parkland County. The list, with
the CRA `City` spellings that place a charity in each, is
`config/boundary.json`. On the 2026-11-14 file it gives 1,866 charities in
Edmonton and 564 in the ring. Rejected: Statistics Canada's census
metropolitan area, which adds eight small towns and villages (about 57
charities) and is revised each census.

CRA's `City` is a free-text mailing-address field, so the municipality is the
mailing place, and a new spelling of a ring place must be added to the config;
`tests/test_boundary.py` fails until it is.

## 4. Main view

A **similarity map**: orgs sit near others whose program descriptions are
similar, with search, filters, and an org card that shows its description and
ten nearest neighbours and links to its CRA page
(`https://apps.cra-arc.gc.ca/ebci/hacc/srch/pub/chrtydtls/<BN>`, checked
2026-11-20 in a headless browser; the older `dsplyRprtngPrd?selectedCharityBn=`
form returns an error page).

**Colour** (settled 2026-11-20). Dots are one colour; the visitor highlights
one of CRA's four heads of charity at a time (relief of poverty, codes
0001–0002; education, 0010–0015; religion, 0030–0090; other purposes
beneficial to the community, 0100–0215; from the Codes Lists PDF §2.2), and
the rest turn grey. The category filter does the same for any of the 28
categories. Rejected: a colour per head. No set of four or five colours from
a validated categorical palette stays apart in every pair, in both light and
dark mode, for colour-blind readers, and a scatter puts every pair side by
side. Also rejected: four colours with four marker shapes (one pair still
fails for full-colour readers), and three colours with the fourth head grey
(reads as "unclassified").

Rejected as the main view: a street map. CRA addresses are often mailing
addresses and the Alberta listing gives only a postal code, so a street map
would show where mail goes, not where work happens. It stays possible as a
secondary view.

CRA's own categories are not enough on their own: 27 category codes appear in
Edmonton and one holds 580 of the 1,866 orgs.

**Placement** (settled 2026-11-20). The text is the ongoing-program (`OP`)
description alone, without the name, which would group orgs by words like
"church" or "society". It is embedded by `BAAI/bge-small-en-v1.5`, run locally
through `fastembed` (`src/embed_programs.py`). UMAP with cosine distance and a
fixed seed lays it out in 2D, and each org's ten nearest neighbours are found
by cosine similarity on the full vectors (`src/layout.py`). An org with no
description is listed, searchable and flagged, but not placed, because a
position would claim a similarity with no evidence behind it. Short and
word-for-word shared descriptions are flagged. Both axes are scaled by one
factor, so the picture keeps UMAP's proportions. The 41 Jehovah's Witnesses
congregations sit far from everything else, so the page's default view fits
the 2.5th to 97.5th percentile of the dots on each axis, says how many are
outside the view, and offers to show all. `data/processed/layout.csv` is
committed, so the Pages build needs no model. Rejected: an embeddings API
(billed), t-SNE (loses the large-scale structure), PCA (blurs the clusters),
and placing undescribed orgs by sub-category.

**Themes** (settled 2026-12-02; named and frozen 2026-12-04). CRA's categories are too
coarse to browse by, so each described org also gets a broad theme from the
same embeddings (`src/themes.py`). One average-linkage tree on cosine distance
over the full vectors is walked from the top, and any node with more than 120
orgs, or whose members are on average further apart than 0.5, is split. A
piece with at least 10 orgs is a theme; the rest get none rather than being
forced into one. On the 2026-11 data that gives 49 themes holding 2,061 of the
2,302 described orgs; churches still fill about a dozen of them. A single
height cut was rejected: it gave one group of 550 to 950 orgs, mostly
churches, whose descriptions are much closer to each other than anything else
is. `data/processed/themes.csv` also stores, for later use and not
shown on the page, a fine group per org (the same tree cut at 0.25 inside its
theme) and `near_themes`, the other themes holding at least 3 of its 10
neighbours.

The owner names the themes by hand in `data/theme_names.csv`, one row per
theme: its name and one of eight broad groups (Faith, Health and social
services, Children and education, Arts and culture, Community and heritage,
Environment and animals, Grantmakers, Mixed). Themes that only differ in
wording share a name, so nine church themes show as one "Christian
congregations" (49 themes, 39 names). Five themes whose members share wording
but no purpose are named "Mixed: …". The page's Theme filter lists the groups,
each with an option for the whole group, then its themes; the card shows
group and theme.

Themes are **frozen** so the names stay true. Redrawing the tree after a 5%
change in the orgs kept only 21 to 29 of about 45 themes (measured 2026-12-03),
which would mean renaming half of them each CRA year. So `src/themes.py` keeps
each org's theme while its description is unchanged; a new or rewritten
description takes the theme held by at least 5 of its 10 nearest unchanged
orgs, or none (in the same test, 75% of left-out orgs landed where a full
redraw put them). Placed orgs get no fine group. A theme that drifts outside 5
to 180 orgs turns the checks red, the signal to redraw (`--recluster`) and
rename.

**Gifts** (settled 2026-11-24). A second, reported way charities relate: the
gifts each one listed to other qualified donees on its T3010 (CRA's qualified
donees file), for the period the org table picked. A gift links two charities
only when the donee's business number is exactly one on the map; names are
never matched, because a near-miss number is not proof (`src/build_gifts.py`).
Each card lists the charities it gave to and received from, largest first, the
first ten and then all on request, with each pair's yearly total in four bands
(under $1k, $1k–10k, $10k–100k, $100k and over; the in-kind value stands in
when CRA's total is blank), and counts its gift lines to recipients that are
not linked. On the map, squares mark the selected charity's
gift partners. A giver with a blank or malformed donee number is flagged.
Rejected: lines between every giver and donee on the map (two foundations
give to 416 and 308 map charities, so the picture would be one tangle), exact
dollar amounts, and listing recipients off the map by name.

**Shortlist** (settled 2026-12-10). The step after finding a charity: the
card has "Add to shortlist", and "Your shortlist (n)" lists the chosen
charities with a CSV download (name, legal name, business number, place,
category, theme, revenue, paid staff, list-since year, website, CRA page, map
link) and a link, `?shortlist=BN,…`, that opens the same list in any browser as
"Shared shortlist", with "Add these to my shortlist". The list is kept in the
browser only; nothing is sent anywhere. A BN in a saved list or a link that is
not on the current map is counted in a note, not dropped silently. Name-only
non-profits have no card and cannot be shortlisted. Rejected: a mailing address
on the card (a small charity's address is often a home) and a written guide to
approaching a charity (wait until the map has been used).

## 5. Pro bono filters

Size filters from the T3010 financial files (revenue band, paid staff), so a
visitor can find orgs large enough to have data and small enough to lack an
analyst. Revenue is T3010 line 4700 (total revenue), in five bands: under
$50k, $50k–250k, $250k–1M, $1M–5M, $5M and over. Paid staff is line 3400
(yes or no), with counts of full-time (line 300) and part-time (line 370)
staff from Schedule 3. A blank stays unknown, never zero, a negative revenue gets
no band, and the org carries a flag saying why (`src/build_orgs.py`; line details in `data/DATA.md`).

Registration age: the first CRA yearly list a charity is on, 1990 to the
current list (2024), stands in for its registration year, which CRA's open data
does not carry. The card says "On CRA's charity list since YEAR", or "since 1990
or earlier" for a charity on the first list CRA publishes. The filter "On CRA's
list since" has four bands counted back from the current list: the last 5 lists
(2020–2024), 2010–2019, 1991–2009, and 1990 or earlier. A charity missing from
a list between its first and the current one is flagged `listing_gap`
(`data/DATA.md` §"CRA List of Charities, earlier years").

## 6. People

No director's or officer's name is written to any output. The CRA files
publish them, but the map is about organizations.

The rule is about fields: no output column or field carries a person's name.
Free text a charity wrote itself is shown as CRA publishes it, so a program
description may name someone (on the 2024 file, a title-and-name search finds
a researcher whose method a program uses and a reverend). CRA's website field
also holds names and email addresses in place of a web address; only values
that parse as a web address are shown (`src/build_site_data.py`). Checked
2026-11-20.

## 7. Stack

Static only. A Python pipeline in `src/` writes one JSON file, a plain
JavaScript page reads it, and GitHub Actions deploys to GitHub Pages. At about
2,300 orgs the file is small enough that no tiles or map library are needed.

The JSON is `site/data/orgs.json`, built locally by `src/build_site_data.py`
after `src/layout.py` and committed, so CI needs no raw data and no model. It
holds every org-table row; an unplaced org has no position. It is about 2.5 MB
(about 0.7 MB compressed), most of it descriptions and neighbour lists.

## 8. Open questions

- Whether the 2024 list omits charities that had not filed when it was built.
