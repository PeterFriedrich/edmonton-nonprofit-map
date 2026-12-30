# Claude Instructions

## Project
A map of registered charities in Edmonton and its metro ring, placed by similarity of what they do and grouped by category, so volunteer groups can find organizations for pro bono work. It produces a static site on GitHub Pages from CRA and Alberta open data. It is **not** a street map of offices, v1 leaves out non-profits that are not CRA charities, and it names no directors or officers. Spec: `docs/SPEC_map.md`.

- **Who it's for:** volunteer groups looking for non-profits to offer pro bono work to.
- **What it answers:** which charities in and around Edmonton do similar work, and what each one does.

## Key Files
- `TODO.md` — living backlog and the source of truth for progress. Read it first; update it as items open and close. Never redo a closed item (`## Done`) without asking. When an item closes, run `python tools/todo_archive.py`, which moves its body to `docs/TODO_archive.md`. **Open items, findings, audits and handoffs were true when written:** reproduce the symptom, look for a later correction, and take a live number from the guard or notebook that produces it.
- `docs/DECISIONS.md` — append-only index of locked decisions: one row + pointer to the doc holding the full reasoning. **Add a row whenever a decision locks.** Check it before re-opening anything that feels "already settled".
- `docs/CHANGE_PIPELINE.md` — the path a change takes, in order: before the PR, the PR, merging, after the merge, and when to stop and ask. **Read before opening your first PR of a session.**
- `docs/TOKEN_EFFICIENCY.md` — context/token hygiene (what NOT to read raw, session-summary archiving) and disk use (scratch intermediates, `df -h /` before a big build). **Read before bulk-reading data or summaries.**
- `docs/DATA_ISSUES.md` — pointer to the `data-issues` repo, which tracks defects in data we DON'T control and **whether the publisher has been told**, with a map from this file's old rows to its issues. **Send a new upstream defect to the `data-issues` session**, with its evidence and what it breaks here; don't add rows. Workarounds stay in `data/DATA.md`.
- `docs/ASSUMPTIONS.md` — index of the premises a published number rests on that no guard proves: status, rough size if wrong, pointer to the evidence. **Add a row when a number starts resting on something unproven; read it before scoping an audit.** Rows copy no figures.
- `docs/AUDIT_LEDGER.md` — coverage map of executed audit runs. **Add a row when an audit executes; check it before scoping a new one.**
- `data/DATA.md` — data source details, column names, known quirks. **Read before touching any data files. Update if you discover anything new.**
- `docs/REMOTE_VM.md` — **read FIRST in a Claude Code web/remote VM session**: network-policy constraints, environment setup.
- `docs/WEB_CACHE_BUSTING.md` — **read when the project first ships a web page**, or before touching the build step that stamps asset URLs.
- `docs/CLAUDE_WEB.md` — **read when the owner raises Claude web research**, or asks what to sync (answer with repo paths, one per line). Otherwise never remind them to press Sync: not in a PR, a handoff or `TODO.md`.
- `docs/COPIER.md` — **read before pulling template changes** (`copier update`) or starting a project from the template.
- `session-summary/` — session handoffs. Run `git fetch` first and pull if `master` is behind, then read only the newest one for your role. Don't bulk-read `session-summary/archive/`.
- `data/raw_manifest.json` — the committed record of each raw file: URL, retrieval time, bytes, checksum, rows. Raw files are not in git; **in a fresh clone run `python src/download_cra.py` and `python src/download_alberta.py`** before anything that reads `data/raw/`.
- `docs/SPEC_map.md` — the v1 scope: universe, boundary, main view, what is left out, open questions. **Read before proposing a feature or a new data source.**
- `site/` — the published page (plain HTML, CSS and JS) and its data file. **After `src/layout.py`, run `python src/themes.py` then `python src/build_site_data.py`**; after `src/build_orgs.py` or a new Alberta listing, `python src/build_registry.py` writes `site/data/registry.json` (the name-only list); `python scripts/build_site.py` builds `_site/` as Pages serves it (`docs/WEB_CACHE_BUSTING.md`).
- <`docs/ARCHITECTURE.md`, `docs/RUNBOOK.md` … add as they are written, one line each, with WHEN to read it>

## Token Efficiency
- **Never `Read` raw data files** (`.geojson`/`.csv`/large `.json`) — inspect via a small python summary instead. See `docs/TOKEN_EFFICIENCY.md`.
- One handoff file per session, 3 live per role: the `/handoff` skill has the naming and archiving rules, and `tests/test_loaded_path.py` enforces the count.

## Session Management
- **At session start, run `gh issue list --state open`.** Automated reports are filed there and nothing else shows them to a session. An unread report is a finding.
- Write the `/handoff` yourself, without being asked, after a big chunk of work or past about 120K tokens; always before `/clear`. A hook reports work that landed after the last handoff; its silence doesn't mean the handoff is good.
- Commit each working unit and push it without asking, in every environment. A cloud VM is reclaimed without warning, and unpushed work is lost (`docs/REMOTE_VM.md`).
- **No timed PR check-ins** (`send_later`, triggers, `/loop`, `CronCreate`, `ScheduleWakeup`): each one re-sends the whole context. Check the PR at the next real turn. Details: `.claude/skills/steward/SKILL.md`.
- **⚠️ The owner merges PRs mid-session.** Before every push to an existing branch, check whether its PR merged; if it did, start a fresh branch. `.githooks/pre-push` blocks the bad push, but it lets the push through when `gh` or the network fails, and a fresh clone must run `git config core.hooksPath .githooks`. After a merge, confirm with `git merge-base --is-ancestor <sha> origin/master`.
- When compacting, keep: the branch, open PRs and their state, files changed, commands run with their results, and messages awaiting a reply.

## Code Style
- **A decision that protects a number is a test first, prose second.** Write the guard, then the `DECISIONS.md` row cites its ID; a row with nothing to cite is tagged `[unverifiable]`. `scripts/check_decisions_log.py` gates new rows on the merge path.
- Keep processing steps as separate, independently runnable modules in `src/`
- No silent data drops — flag unmatched or missing records explicitly
- Never write a director's or officer's name to any output file (`docs/SPEC_map.md` §6).
- Every org carries `area` (`edmonton` or `metro_ring`) and its municipality (`docs/SPEC_map.md` §3).

## Comments & Scope
- Make the **smallest change that satisfies the request**: no refactor, rename or reformat you weren't asked for, and comments only for a non-obvious *why*. Delete obsolete code rather than leaving it.
- No abstractions for a single use case — inline until there are 3+ call sites. (The `src/` module split is a deliberate architecture choice, not an abstraction to collapse.)
- **Propose the plan first** for: a new module, a change to a data contract or output schema, or anything that changes CI behaviour. Routine edits don't need a proposal.
- These are scope rules, not verification rules: they never relax `no silent data drops`, the guard scripts, or reproducing a bug before fixing it.
