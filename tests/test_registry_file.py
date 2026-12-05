"""Contract of the committed site/data/registry.json, the name-only tier.

Runs in CI against the committed files: site/data/orgs.json stands in for the
map charities, so a name-only entry that is a map charity under the same name
fails here.
"""

import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import build_registry as br  # noqa: E402

REGISTRY = ROOT / "site" / "data" / "registry.json"
ORGS = ROOT / "site" / "data" / "orgs.json"
BOUNDARY = ROOT / "config" / "boundary.json"

# Kept apart from build_registry.FIELDS on purpose: a new field fails here until
# it is added in both places. No postal code (owner's decision, 2026-12-05).
ALLOWED_FIELDS = ["name", "legal_type", "municipality", "area", "registered"]
PERSON_WORDS = re.compile(r"director|officer|trustee|first|last|initial|position|person|postal|address", re.I)


@pytest.fixture(scope="module")
def doc():
    return json.loads(REGISTRY.read_text(encoding="utf-8"))


def test_fields_are_exactly_the_approved_ones(doc):
    assert br.FIELDS == ALLOWED_FIELDS
    assert all(list(e) == ALLOWED_FIELDS for e in doc["entries"])
    assert not any(PERSON_WORDS.search(f) for f in ALLOWED_FIELDS)


def test_every_listing_row_is_counted_once(doc):
    c = doc["source"]["counts"]
    assert c["entries"] == len(doc["entries"])
    assert c["rows"] == sum(v for k, v in c.items() if k != "rows")


def test_the_counts_stay_near_the_measured_ones(doc):
    # Measured 2026-12-05 on the 2026-11-14 listing (docs/PLAN_registry_tier.md):
    # 6,617 entries, 1,694 map and 111 off-map name matches, 48 loose matches.
    c = doc["source"]["counts"]
    assert 5_500 <= c["entries"] <= 7_500
    assert 1_400 <= c["match_map"] <= 2_000
    assert 50 <= c["match_off_map"] <= 200
    assert 20 <= c["match_loose"] <= 100


def test_every_entry_is_placed_in_the_boundary(doc):
    munis = json.loads(BOUNDARY.read_text(encoding="utf-8"))["municipalities"]
    retrieved = int(doc["source"]["listing_retrieved_utc"][:4])
    for e in doc["entries"]:
        assert e["area"] == munis[e["municipality"]]["area"], e
        assert isinstance(e["registered"], int) and 1880 <= e["registered"] <= retrieved, e
        assert e["name"] == " ".join(e["name"].split()) and e["name"] and e["legal_type"], e


def test_no_entry_has_a_map_charitys_name(doc):
    orgs = json.loads(ORGS.read_text(encoding="utf-8"))["orgs"]
    taken = set().union(*(br.strict_keys(n) for o in orgs for n in (o["name"], o["legal_name"]) if n))
    clash = [e["name"] for e in doc["entries"] if br.strict_keys(e["name"]) & taken]
    assert clash == []
