# Data Sources

Reference for raw input files. Update this file when you discover column name
quirks, encoding issues, or anything unexpected. Do not rely on memory — write it
down here. A defect in the *publisher's* data goes in `docs/DATA_ISSUES.md`,
with a status saying whether they have been told.

**Download completeness:** an API that pages or caps (`$limit` on Socrata, for
instance) truncates *silently* — it returns exactly that many rows with no
error. Every downloader verifies its row count against the live server count
and fails hard on a mismatch.

**In this project** both sources are whole-file downloads, and the one live
row count on offer (CRA's datastore API) disagrees with CRA's own CSVs
(`docs/DATA_ISSUES.md`). So `src/ckan_download.py` checks the file instead: its
byte size equals the size the catalogue states, it parses with the expected
columns, business numbers are unique in the identification file, and its row
count is at least 90% of the last good run. A failed run replaces nothing.

**Vintage:** record, per source, the dataset id, the retrieval timestamp and
the publisher's own last-updated stamp. A guard must measure the DATA (row
counts, max date in the file), never a metadata string that can go stale
while the guard stays green.

## Sources

Raw files are not in git. `python src/download_cra.py` and
`python src/download_alberta.py` fetch them into `data/raw/<source>/`, and
`data/raw_manifest.json` (committed) records each file's URL, retrieval time,
publisher's last-modified stamp, bytes, checksum and row count. Row counts
below are from the 2026-11-14 run; the manifest is the record.

### CRA List of Charities 2024 (`data/raw/cra_charities_2024/`)
- **Publisher / URL:** Canada Revenue Agency, https://open.canada.ca/data/dataset/80c00cdb-1358-415c-bb8b-0de7f12675b8 (Open Government Licence – Canada)
- **Dataset id:** `80c00cdb-1358-415c-bb8b-0de7f12675b8` (CKAN). One dataset per year, each with its own id; file URLs change every year, so the downloader finds each file by name pattern.
- **Retrieved:** 2026-11-14 — **publisher last-updated:** 2026-11-13 (per resource, in the manifest)
- **Files** (local name, publisher's name, rows, first columns):
  - `ident.csv` (Identification): 84,057 rows, one per business number. `BN, Category, Sub Category, Designation, Legal Name, Account Name, Address Line 1, Address Line 2, City, Province, Postal Code, Country`.
  - `programs.csv` (Charitable Programs): 95,863 rows over 81,476 business numbers. `BN, FPE, Form ID, Program Type, Description`.
  - `general_info.csv` (General information, T3010 sections A to C): 84,221 rows, 70 columns named by T3010 line number.
  - `financial.csv` (Financial data, section D and schedule 6): 83,872 rows over 83,710 business numbers, 85 columns named by line number.
  - `compensation.csv` (schedule 3): 43,135 rows over 43,048 business numbers. `BN, FPE, Form ID, 300, 305, …, 345, 370, 380, 390`.
  - `weburl.csv` (Charity Contact Web Addresses): 34,529 rows over 34,253 business numbers. `BN/NE, #, Contact URL`.
  - `qualified_donees.csv` (Qualified Donees, added 2026-11-24): 344,932 rows from 28,156 givers, one per gift line. `BN, FPE, Form ID, #, Donee BN, Donee Name, Associated, City, Province, Total Gifts, Gifts in Kind, Political Activity Gift, Political Activity Amount`. The pattern is anchored so it never picks `non_qualified_donees_<year>`.
- **Not downloaded:** Directors/Officers, by decision (personal names; `docs/SPEC_map.md` §6, and the downloader refuses it). Non-qualified donees, foundations and the other schedules are not needed yet.
- **Quirks:**
  - All files are UTF-8 with no byte-order mark.
  - Every file except `ident.csv` can hold several rows per business number (more than one fiscal period, or several programs or web addresses). Pick the row before joining.
  - `City` is free text in upper case from the mailing address. `Province == 'AB'` and `City == 'EDMONTON'` gives 1,866 rows.
  - Places come in several spellings (`ST ALBERT`, `ST-ALBERT`, `FT-SASKATCHWN`) and as county names or hamlets (`STURGEON COUNTY`, `NISKU`). `config/boundary.json` lists the ones found.
  - `Program Type` takes `OP`, `NP` and `NA`. `NP` rows often read "No new programs were introduced", so descriptions come from `OP` rows.
  - The financial, general-information and compensation columns are T3010 line numbers. Their meanings are in the dataset's data dictionary PDF (v2.0, checked 2026-11-19); the detailed line guide is CRA's T4033. The lines this project uses:
    - `financial.csv` `4700`: total revenue (lines 4500, 4510 to 4580, 4600 to 4650). `Section Used` is `D` or `6` (the short or the full financial form); both carry 4700.
    - `general_info.csv` `3400`: Y/N, the charity incurred expenses for compensation of employees. Schedule 3 (`compensation.csv`) is filed exactly when this is Y: of our 2,430 charities, 1,284 say Y, 1,275 of those have a compensation row, and no compensation row has anything but Y.
    - `compensation.csv` `300`: permanent full-time compensated positions; `370`: part-time or part-year employees.
  - The dictionary marks most amounts "Empty for exempt charities" without defining an exempt charity. Of our 2,420 charities with a financial row, 4700 is blank for 97 (22 of them blank in every amount) and 0 for 29; 2 are negative.
  - Blank is not zero in Schedule 3: on our rows `300` is blank 159 times and `0` 42 times, `370` blank 242 times and `0` 66 times. `src/build_orgs.py` keeps blank as not reported.
  - Total compensation appears twice, `390` in Schedule 3 and `4880` in the financial file; they differ by $1 or more for 118 of the 1,124 charities that have both.
  - The general-information header `5030  ` has two trailing spaces.
  - Category, sub-category and designation codes are decoded by `config/cra_codes.json`, taken from the Codes Lists PDF (v1.0, 2021-05-26). Sub-category codes repeat across categories, so the key is `<category>-<sub-category>`. The PDF lists no sub-categories for category `0155` (Upholding Human Rights), which `ident.csv` uses for 53 charities (`docs/DATA_ISSUES.md`).
  - The weburl key column is `BN/NE`, not `BN`.
  - `Contact URL` is free text, not always a web address. Of our 2,430 charities, 1,284 have a value (1,287 values; 3 charities have two). Most lack a scheme (`WWW.EXAMPLE.CA`, often upper case). 17 values are not web addresses: people's names with a role, email addresses, `N/A`, `NONE`, a society's name, or a malformed host. Two more end in a dot; with it stripped one is a real address and one (a misspelt host with no top-level domain) passes the check but will not resolve. `src/build_site_data.py` keeps a value only when it parses as a host with an optional path, adds `https://` when no scheme is given, and flags the rest `website_unusable` (17 charities on 2026-11-20). An upper-cased path is kept as given and may not resolve.
  - Qualified donees, on our 2,430 charities (checked 2026-11-24): 857 filed 7,062 gift lines, all for the period the org table picked. `Donee BN` is blank in 598 of them and malformed in 177 more (9 or 8 digits, a short or missing `RR` suffix), against 9% blank or malformed across the whole file; 4 more are filed with a lower-case `rr` and are read upper-cased. 84 more lines carry a well-formed number that is not on the map while the donee name matches a map charity's name exactly (for example `119233269RR0001` for a charity whose number is `119232692RR0001`): most look like typos. The reverse also happens: some well-formed numbers that *are* on the map belong to a different charity from the one named (for example `Edmonton Symphony` under Hope Mission's number). Those lines are linked; an estimated 12–25 of 2,768 linked lines, read by hand on 2026-11-26 (`docs/FINDINGS_gift_links.md`). `src/build_gifts.py` links by exact number only, so neither group is linked; 219 givers are flagged `gift_donee_bn_malformed`. 2,768 lines link 2,734 giver–donee pairs among 1,205 charities; 12 lines are a charity's gift to itself. `Total Gifts` includes gifts in kind (on lines with both, it is at least `Gifts in Kind` 200 times in 203); it is blank on 55 of our lines, 17 of which give `Gifts in Kind` instead, so that value stands in. 8 linked lines have neither. Two lines report `0`. `Donee Name` is an organization's name, never written to an output. Two givers dominate: the Edmonton Community Foundation gives to 416 map charities and United Way of the Alberta Capital Region to 308.
  - Programs, on our 2,430 charities (checked 2026-11-20): each has at most one `OP` row for the period the org table picked, and none has an `OP` row only for another period. 128 have no `OP` description (97 Edmonton, 31 ring). Two texts are shared word for word by 22 and by 14 charities (the same Jehovah's Witnesses text, once in mixed case and once in upper case), one by 3, and twelve come in pairs (recounted 2026-11-20). `src/layout.py` flags these as `no_description` and `shared_description`.

### CRA List of Charities, earlier years (`data/raw/cra_charities_<year>/`, 1990–2023)
- **Publisher / URL:** Canada Revenue Agency, one open.canada.ca dataset per year ("<year> List of charities"), Open Government Licence – Canada. The 34 dataset ids are in `HISTORY` in `src/download_cra.py`; 1990 is the first year CRA publishes.
- **Retrieved:** 2026-12-05. Only the Identification file is downloaded (`ident.csv` in each folder), and only its `BN` column is read: the first list a charity is on stands in for its registration year. `src/build_orgs.py` writes it as `listed_since` (1990 to 2024; 2024 when the charity is on no earlier list) and flags `listing_gap`; a missing year's file stops the build.
- **Why a stand-in:** CRA's open data has no registration or effective date (2024 and 2025 data dictionaries, checked 2026-12-02 and 2026-12-05). CRA's charity search site shows an effective date, but it sits behind hCaptcha, is marked `noindex, nofollow` and has no bulk download.
- **Rows:** 56,850 in 1990 rising to 85,113 in 2012, then about 84,800 a year to 2023 (per year in the manifest). `BN` is unique within every year.
- **Quirks:**
  - Columns vary: 1990 has `Category` but no `Sub Category`, and adds `Public Contact Name, Phone, Email, Website`. Only `BN` is relied on.
  - 2009 to 2012 are not UTF-8 (a Latin-1 `é` at byte 138 of 2009); the other years are. The downloader reads these files as Latin-1, which decodes any byte; `BN` is ASCII either way (`docs/DATA_ISSUES.md`).
  - Most years before 2017 state no file size in the catalogue, so the downloader checks the served `Content-Length` instead.
  - A list holds the charities that filed a return for that period, so a charity can be missing from a year between its first list and 2024 (late filing, or revoked and restored). Of the 2,430 map charities, 2,294 have no such gap and 136 have one (flagged `listing_gap`): 97 miss a single year and 22 miss more than 2 in all (measured 2026-12-05; `test_listed_since_matches_an_independent_count`).
  - 924 of the 2,430 map charities are already on the 1990 list, so for them the first year only says "1990 or earlier". The 1991 list adds 93, about twice a usual year, which suggests late filers missing from 1990.
  - Against the Alberta listing's `Registration Date` (1,800 single exact-name matches; charities first listed after 1991), the first CRA year is a median of 2 years later, 0 to 5 years for 859 of 1,122, and earlier for 53 (an Alberta re-registration, e.g. a 2009 date for a charity listed since 1993). No CRA effective date could be checked against the first-listed year.
  - The 2025 list exists (dataset `4b60228a-2b78-45d3-8e05-f7150b8fe8d8`, files dated 2026-11-12) but was still filling on 2026-12-05: 79,174 rows against 84,057 for 2024, and 2,239 of the 2,430 map charities.

### Alberta Non-Profit Listing (`data/raw/alberta_nonprofit_listing/`)
- **Publisher / URL:** Government of Alberta, Corporate Registry, https://open.alberta.ca/opendata/alberta-non-profit-listing (Open Government Licence – Alberta)
- **Dataset id:** `bcc15e72-fe46-4215-8de0-33951662465e` (CKAN).
- **Retrieved:** 2026-11-14 — **publisher last-updated:** 2026-11-03 for the listing, 2022-10-13 for the status definitions; stated frequency is monthly.
- **Files:**
  - `listing.xlsx`: 70,383 data rows, one sheet. `Legal Entity Type Description, Legal Entity Name, Status, Registration Date, City, Postal Code`.
  - `status_definitions.xlsx`: 13 statuses, each with a description.
- **Quirks:**
  - Row 1 is blank, the header is on row 2, and the sheet ends with a blank row.
  - The `City` header has a leading space (`' City'`).
  - `Registration Date` is text, `YYYY/MM/DD`.
  - `City` is empty on 9,258 rows and `Postal Code` on 9,660. The other four columns are never empty.
  - It lists every status, not only active orgs: `City == 'EDMONTON'` gives 15,141 rows, of which 6,813 are `Active` and 7,033 are `Struck`.
  - No description, category, address or registry number, so matching to CRA is by name.
  - Matching to CRA by name (checked 2026-11-29, `docs/PLAN_registry_tier.md`): 1,818 of the map's 2,430 charities are in the listing under some status when punctuation, spacing, a leading THE and trailing INC/LTD are ignored. Exact matches hold even where the two cities disagree (113 of 1,693 in-boundary matches; 20 sampled, all the same org). About 70 more map charities are in it under a variant: an added place (`HOPE LUTHERAN CHURCH EDMONTON`), SOCIETY, an accent, or a typo (`POTALA BUDDIST SOCIETY`).
  - Some `City` spellings for a place in the boundary are not CRA spellings. Since 2026-12-05 `config/boundary.json` lists them too, and `src/build_registry.py` collapses runs of spaces (`ST.  ALBERT`). The rulings: `STRATHCONA` is Edmonton (its one row is a south Edmonton church); `STRATHCONA COUNTY` and `JOSEPHBURG` are Strathcona County; `EDMONTON INTERNATIONAL AIRPORT` is Leduc County; `CFB EDMONTON` is Sturgeon County (the base is at Namao; its one row's postal code is a downtown Edmonton box). `PARKLAND` is outside: its one row's postal code, T0L, is southern Alberta, not Parkland County. `CHERRY GROVE` and `VIOLET GROVE` are outside too.
  - **Name-only tier** (`site/data/registry.json`, 2026-12-05): active rows in the boundary whose name matches no CRA charity. The file's header counts every listing row into one bucket. Typo duplicates of map charities (about 10, such as `POTALA BUDDIST SOCIETY`) are not caught and appear in both lists.
