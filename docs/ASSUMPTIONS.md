# Assumptions index

One row per premise a published number rests on that no guard proves. Use it to
come back to an assumption, and read it before scoping an audit. **This is an
index, not an argument:** each row points at the place that holds the evidence,
and the reasoning stays there. A row copies no figures, so it can't drift from
its source. Only a rough size is kept here, for ranking.

How this differs from the other docs:
- `docs/DECISIONS.md` records *choices*. An `[unverifiable]` decision row is
  not a premise; add one here only if a published number rests on it.
- `docs/DATA_ISSUES.md` records *defects* in other people's data. One belongs
  here only once a number rests on working around it.
- `docs/AUDIT_LEDGER.md` records *what has been checked*.
- This index records *what we take as true without having proven it*.

Rules:
- **Add a row when a number starts depending on something unproven.** That
  includes a "looks like" or "probably" inference written in `data/DATA.md`.
- **Point at the machine-readable source when there is one** (a data file's
  field, a notebook row), not at prose that describes it. Prose about a field
  goes stale while the field moves.
- **Update a row in place when its status changes; never reuse an ID.** A row a
  test now proves becomes `VERIFIED`, naming the test. A premise found wrong
  gets a test before it gets a new status.
- **Keep the pointer live.** When the evidence moves, move the pointer.
- **Add a completeness test once the project keeps a register of its own** (a
  verified notebook's sized rows, a `confidence` field in a data file): it fails
  when a register entry has no row here. The template can't write it, because
  every project's registers differ.

Status values:
- `VERIFIED`: a guard proves it; the row names the test.
- `SUPPORTED`: the evidence agrees, but doesn't cover every year or member the
  row applies to.
- `UNVERIFIED`: taken on trust.
- `ACCEPTED`: known to be off by a measured amount, and used anyway by decision.

`scripts/check_assumptions.py` fails on an unknown status, a VERIFIED row with
no existing test, a row other than VERIFIED with no size, a row with no evidence,
or a repeated ID. `scripts/check_doc_citations.py` checks the `.md` pointers.
Extra columns (`Build`, `Lens`) and several tables are fine: columns are found
by header name, and any table with a `Status` column is part of the index.

| ID | Assumption | Status | If wrong (rough size) | Evidence and test |
|----|------------|--------|-----------------------|-------------------|
| A1 | A charity's `OP` description says what it does closely enough that description similarity stands for similarity of work. Boilerplate (shared religious-order text, "donations to qualified donees") may place orgs by wording rather than work. | UNVERIFIED | Every placed org's position and neighbours | `docs/SPEC_map.md` §4; spot checks only so far |
| A2 | A well-formed donee business number that belongs to a map charity names the charity the giver meant, so a gift link is real. | ACCEPTED | A fraction of a percent of linked gift lines; each one shows a false link on two cards | `docs/FINDINGS_gift_links.md` L2 (hand read); the size is held by `test_linked_lines_whose_filed_name_shares_no_word_stay_near_the_audited_count`, local only; accepted 2026-11-27 (`docs/DECISIONS.md`) |
| A3 | The first CRA yearly list a charity is on (`listed_since`) is close to its registration year. It runs late by the time to a first filed return, and on the first list CRA publishes it only bounds the year. | SUPPORTED | Each org's card line and its band in the "On CRA's list since" filter; a late list can move an org one band younger | `data/DATA.md` §"CRA List of Charities, earlier years" (the Alberta `Registration Date` comparison covers name-matched charities first listed after 1991 only); no CRA effective date checked |
| A4 | A name match between the Alberta listing and a CRA charity means the same organization, so leaving the listing row out of the name-only list hides no real non-profit; and a non-profit with no name match is not a charity. | ACCEPTED | A few name-only entries hidden by the loose match, and about ten map charities shown again in the name-only list under a misspelled name | `docs/PLAN_registry_tier.md` §1 (20 sampled strict matches, the loose pairs read by hand); `src/build_registry.py` logs each loose pair at DEBUG; accepted by the owner 2026-12-05 (`docs/DECISIONS.md`) |
