"""src/build_registry.py: which Alberta listing rows become name-only entries.

The fixture tests run in CI. The last test rebuilds from the raw files and
compares with the committed site/data/registry.json, so it skips without them.
"""

import csv
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import build_orgs  # noqa: E402
import build_registry as br  # noqa: E402

PLACE = build_orgs.load_boundary(ROOT / "config" / "boundary.json")


def row(name, city="EDMONTON", status="Active", kind="Alberta Society", date="2001/02/03", postal="T5J0A1"):
    return {"Legal Entity Type Description": kind, "Legal Entity Name": name, "Status": status,
            "Registration Date": date, "City": city, "Postal Code": postal}


def cra(bn, legal, account=""):
    return {"BN": bn, "Legal Name": legal, "Account Name": account}


def org(bn, legal, municipality="Edmonton", account=""):
    return {"bn": bn, "legal_name": legal, "account_name": account, "municipality": municipality}


def run(listing, ident=(), orgs=()):
    return br.build(list(listing), list(ident), list(orgs), PLACE)


def names(entries):
    return [e["name"] for e in entries]


def test_an_entry_carries_only_the_approved_fields_and_no_postal_code():
    entries, _, _ = run([row("ZETA CLUB", city="SHERWOOD PARK", date="1999/12/31")])
    assert entries == [{"name": "ZETA CLUB", "legal_type": "Alberta Society",
                        "municipality": "Strathcona County", "area": "metro_ring", "registered": 1999}]
    assert list(entries[0]) == br.FIELDS


def test_each_row_lands_in_exactly_one_count():
    listing = [row("GONE SOCIETY", status="Struck"), row("NO CITY CLUB", city=""),
               row("CALGARY CLUB", city="CALGARY"), row("MAP CHARITY"), row("ELSEWHERE CHARITY"),
               row("HOPE LUTHERAN CHURCH EDMONTON"), row("KEPT CLUB")]
    ident = [cra("1", "MAP CHARITY"), cra("2", "ELSEWHERE CHARITY"), cra("3", "HOPE LUTHERAN CHURCH")]
    orgs = [org("1", "MAP CHARITY"), org("3", "HOPE LUTHERAN CHURCH")]
    entries, counts, pairs = run(listing, ident, orgs)
    assert names(entries) == ["KEPT CLUB"]
    assert counts == {"rows": 7, "not_active": 1, "no_city": 1, "outside": 1, "match_map": 1,
                      "match_off_map": 1, "match_loose": 1, "entries": 1}
    assert pairs == [("HOPE LUTHERAN CHURCH EDMONTON", "HOPE LUTHERAN CHURCH")]


@pytest.mark.parametrize("listed, charity", [
    ("ST. JOHN'S CHURCH", "ST JOHNS CHURCH"),            # level 1: punctuation ignored
    ("THE FOOD BANK SOCIETY INC.", "FOOD BANK SOCIETY"),  # level 2: THE and INC dropped
    ("SOUTH SIDE CLUB", "SOUTHSIDE CLUB"),               # level 3: spaces dropped
    ("ARTS & CRAFTS GUILD", "ARTS AND CRAFTS GUILD"),
])
def test_a_strict_name_match_to_a_charity_anywhere_is_left_out(listed, charity):
    for orgs in ([org("9", charity)], []):  # on the map, then elsewhere in Canada
        entries, counts, _ = run([row(listed)], [cra("9", "OTHER NAME", account=charity)], orgs)
        assert entries == [] and counts["match_map" if orgs else "match_off_map"] == 1


def test_a_place_word_is_dropped_only_for_the_charitys_own_municipality():
    orgs = [org("1", "SHERWOOD PARK UNITED CHURCH", "Strathcona County"),
            org("2", "GRACE CHAPEL", "St. Albert")]
    listing = [row("MORINVILLE UNITED CHURCH", city="MORINVILLE"),  # Morinville is not the charity's place
               row("GRACE CHAPEL OF EDMONTON"),                    # Edmonton is not the charity's place
               row("GRACE CHAPEL OF ST. ALBERT", city="ST ALBERT")]
    entries, counts, _ = run(listing, [cra("1", "X"), cra("2", "Y")], orgs)
    assert names(entries) == ["GRACE CHAPEL OF EDMONTON", "MORINVILLE UNITED CHURCH"]
    assert counts["match_loose"] == 1



def test_strathcona_stays_in_an_edmonton_charitys_loose_name():
    """STRATHCONA is an Edmonton city spelling and a neighbourhood name; dropped,
    STRATHCONA PLACE would become PLACE and swallow any Edmonton ... PLACE."""
    orgs = [org("1", "STRATHCONA PLACE")]
    listing = [row("EDMONTON PLACE SOCIETY"), row("STRATHCONA PLACE SOCIETY OF EDMONTON")]
    entries, counts, _ = run(listing, [cra("1", "X")], orgs)
    assert names(entries) == ["EDMONTON PLACE SOCIETY"]
    assert counts["match_loose"] == 1

def test_the_loose_match_reads_accents_saint_and_society_alike():
    orgs = [org("1", "Société Saint-Jean", "Edmonton")]
    entries, counts, _ = run([row("SOCIETE ST JEAN"), row("ST JEAN ASSOCIATION")], [cra("1", "X")], orgs)
    assert entries == [] and counts["match_loose"] == 2


def test_a_listing_city_with_doubled_spaces_is_placed():
    entries, _, _ = run([row("A CLUB", city="ST.  ALBERT"), row("B CLUB", city=" cfb edmonton ")])
    assert [e["municipality"] for e in entries] == ["St. Albert", "Sturgeon County"]


def test_a_malformed_registration_date_stops_the_build():
    with pytest.raises(ValueError, match="not YYYY/MM/DD"):
        run([row("A CLUB", date="2001-02-03")])


LISTING = ROOT / "data" / "raw" / "alberta_nonprofit_listing" / "listing.xlsx"


@pytest.mark.skipif(not (LISTING.exists() and br.IDENT.exists() and br.ORGS.exists()),
                    reason="raw files not downloaded or org table not built")
def test_the_committed_registry_file_is_what_the_raw_files_build(tmp_path):
    with open(br.IDENT, encoding="utf-8", newline="") as f:
        ident = list(csv.DictReader(f))
    with open(br.ORGS, encoding="utf-8", newline="") as f:
        orgs = list(csv.DictReader(f))
    entries, counts, _ = br.build(br.read_listing(LISTING), ident, orgs, PLACE)
    committed = json.loads(br.OUT.read_text(encoding="utf-8"))
    assert committed["source"]["counts"] == counts
    assert committed["entries"] == entries
