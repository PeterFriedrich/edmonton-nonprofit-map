"""Build the name-only tier: active Alberta non-profits in the boundary that are not CRA charities.

    python src/build_registry.py

Reads data/raw/alberta_nonprofit_listing/listing.xlsx, the current CRA
Identification file (data/raw/cra_charities_<LIST_YEAR>/ident.csv),
data/processed/orgs.csv, config/boundary.json and data/raw_manifest.json;
writes site/data/registry.json. Run it after src/build_orgs.py.
Design and measurements: docs/PLAN_registry_tier.md.

Matching to CRA is by name alone, since the listing has no registry or
business number. A listing row is left out when its name matches any CRA
charity's legal or account name at one of three strict levels (strict_keys),
or a map charity's name once that charity's own place words are dropped
(loose_key). Every row is counted into exactly one bucket in the file's header,
so nothing is dropped silently.
"""

import argparse
import csv
import json
import logging
import re
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path

import openpyxl

import build_orgs
import download_alberta
import download_cra

ROOT = Path(__file__).resolve().parent.parent
LISTING = ROOT / "data" / "raw" / download_alberta.SOURCE / "listing.xlsx"
IDENT = ROOT / "data" / "raw" / download_cra.SOURCE / "ident.csv"
ORGS = ROOT / "data" / "processed" / "orgs.csv"
CONFIG_DIR = ROOT / "config"
MANIFEST = ROOT / "data" / "raw_manifest.json"
OUT = ROOT / "site" / "data" / "registry.json"

# The output contract. tests/test_registry_file.py holds its own copy, so adding
# a field means editing both. No postal code: a small society's registered
# office is often a member's home (owner's decision, 2026-12-05).
FIELDS = ["name", "legal_type", "municipality", "area", "registered"]

ACTIVE = "Active"
DATE = re.compile(r"^(\d{4})/\d{2}/\d{2}$")
SUFFIX = re.compile(r"(?: (?:INC|INCORPORATED|LTD|LIMITED|CORP|CORPORATION|CO|COMPANY|LTEE))+$")
# Words a loose match ignores, besides the charity's own place words.
LOOSE_DROP = {"OF", "IN", "AT", "THE", "AND", "SOCIETY", "ASSOCIATION", "SOCIETE"}
# A city spelling the loose match keeps: STRATHCONA is also an Edmonton neighbourhood
# name (Old Strathcona, Strathcona Place), and dropping it leaves keys as bare as PLACE.
KEEP_IN_NAME = {"STRATHCONA"}

log = logging.getLogger(__name__)


def read_listing(path: Path) -> list[dict]:
    """Data rows of the listing's first sheet, keyed by stripped header names; empty cells are ""."""
    with open(path, "rb") as f:
        sheet = openpyxl.load_workbook(f, read_only=True).worksheets[0]
        sheet.reset_dimensions()
        header, rows = None, []
        for row in sheet.iter_rows(values_only=True):
            cells = ["" if c is None else str(c).strip() for c in row]
            if not any(cells):
                continue
            if header is None:
                # The publisher puts a blank row above the header (data/DATA.md).
                if all(c in cells for c in download_alberta.LISTING_COLUMNS):
                    header = cells
                continue
            rows.append(dict(zip(header, cells)))
    if header is None:
        raise ValueError(f"{path}: no header row with columns {download_alberta.LISTING_COLUMNS}")
    return rows


def city_key(raw: str) -> str:
    # The listing has "ST.  ALBERT" with two spaces.
    return " ".join(raw.upper().split())


def _plain(name: str) -> str:
    name = name.upper().replace("&", " AND ")
    return " ".join(re.sub(r"[^\w\s]", " ", name).split())


def _bare(name: str) -> str:
    return SUFFIX.sub("", re.sub(r"^THE ", "", _plain(name)))


def strict_keys(name: str) -> set[str]:
    """The name at three levels: punctuation and spacing ignored; then a leading THE
    and trailing INC, LTD and the like dropped; then every space dropped."""
    bare = _bare(name)
    return {"1:" + _plain(name), "2:" + bare, "3:" + bare.replace(" ", "")}


def place_phrases(place: dict[str, tuple[str, str]]) -> dict[str, list[str]]:
    """Municipality -> its city spellings and its own name, longest first, as _plain text."""
    phrases = defaultdict(set)
    for city, (municipality, _) in place.items():
        phrases[municipality] |= {_plain(city), _plain(municipality)} - KEEP_IN_NAME
    return {m: sorted(p, key=len, reverse=True) for m, p in phrases.items()}


def loose_key(name: str, phrases: list[str]) -> str:
    """The name with accents, SOCIETY, ASSOCIATION, small words and the given place
    phrases dropped and SAINT read as ST. The phrases are one municipality's, so
    SHERWOOD PARK UNITED CHURCH never meets MORINVILLE UNITED CHURCH."""
    name = "".join(c for c in unicodedata.normalize("NFKD", name) if not unicodedata.combining(c))
    padded = " " + _bare(name).replace("SAINT", "ST") + " "
    for p in phrases:
        padded = padded.replace(f" {p} ", " ")
    return "".join(w for w in padded.split() if w not in LOOSE_DROP)


def registered_year(value: str) -> int:
    m = DATE.match(value)
    if not m:
        raise ValueError(f"Registration Date {value!r} is not YYYY/MM/DD")
    return int(m.group(1))


def build(listing: list[dict], cra_ident: list[dict], orgs: list[dict],
          place: dict[str, tuple[str, str]]) -> tuple[list[dict], dict[str, int], list[tuple[str, str]]]:
    """(entries, counts, loose pairs). Each listing row lands in exactly one count."""
    on_map = {o["bn"] for o in orgs}
    map_keys, off_keys = set(), set()
    for r in cra_ident:
        keys = set().union(*(strict_keys(n) for n in (r["Legal Name"], r["Account Name"]) if n.strip()))
        (map_keys if r["BN"] in on_map else off_keys).update(keys)

    phrases = place_phrases(place)
    loose = {}
    for o in orgs:
        for n in (o["legal_name"], o["account_name"]):
            key = loose_key(n, phrases[o["municipality"]]) if n.strip() else ""
            if key:
                loose.setdefault((o["municipality"], key), n.strip())

    counts = dict.fromkeys(["rows", "not_active", "no_city", "outside", "match_map", "match_off_map",
                            "match_loose", "entries"], 0)
    entries, pairs = [], []
    for r in listing:
        counts["rows"] += 1
        name = r["Legal Entity Name"]
        if r["Status"] != ACTIVE:
            counts["not_active"] += 1
            continue
        city = city_key(r["City"])
        if not city:
            counts["no_city"] += 1
            continue
        if city not in place:
            counts["outside"] += 1
            continue
        keys = strict_keys(name)
        if keys & map_keys:
            counts["match_map"] += 1
            continue
        if keys & off_keys:
            counts["match_off_map"] += 1
            continue
        hit = next((loose[(m, k)] for m in sorted(phrases)
                    if (k := loose_key(name, phrases[m])) and (m, k) in loose), None)
        if hit:
            counts["match_loose"] += 1
            pairs.append((name, hit))
            continue
        municipality, area = place[city]
        entries.append({"name": " ".join(name.split()), "legal_type": r["Legal Entity Type Description"],
                        "municipality": municipality, "area": area,
                        "registered": registered_year(r["Registration Date"])})
    counts["entries"] = len(entries)
    entries.sort(key=lambda e: (e["name"], e["municipality"], e["registered"]))
    return entries, counts, pairs


def write(entries: list[dict], source: dict, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    # One entry per line, as in orgs.json: readable diffs, byte-identical on the same inputs.
    lines = ",\n".join(json.dumps({k: e[k] for k in FIELDS}, ensure_ascii=False, separators=(",", ":"))
                       for e in entries)
    head = json.dumps(source, ensure_ascii=False, separators=(",", ":"))
    path.write_text(f'{{"source":{head},\n"entries":[\n{lines}\n]}}\n', encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--listing", type=Path, default=LISTING)
    parser.add_argument("--ident", type=Path, default=IDENT)
    parser.add_argument("--orgs", type=Path, default=ORGS)
    parser.add_argument("--config-dir", type=Path, default=CONFIG_DIR)
    parser.add_argument("--manifest", type=Path, default=MANIFEST)
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--log-level", default="INFO")
    args = parser.parse_args()
    logging.basicConfig(level=args.log_level, format="%(asctime)s %(levelname)s %(message)s")

    with open(args.ident, encoding="utf-8", newline="") as f:
        cra_ident = list(csv.DictReader(f))
    with open(args.orgs, encoding="utf-8", newline="") as f:
        orgs = list(csv.DictReader(f))
    place = build_orgs.load_boundary(args.config_dir / "boundary.json")
    entries, counts, pairs = build(read_listing(args.listing), cra_ident, orgs, place)
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))[download_alberta.SOURCE]
    source = {"listing_dataset_id": manifest["dataset_id"], "listing_retrieved_utc": manifest["retrieved_utc"],
              "counts": counts}
    write(entries, source, args.out)
    for listed, charity in pairs:
        log.debug("loose match: listing %r ~ charity %r", listed, charity)
    log.info("wrote entries=%d out=%s counts=%s", len(entries), args.out, json.dumps(counts))
    return 0


if __name__ == "__main__":
    sys.exit(main())
