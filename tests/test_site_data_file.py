"""Contract of the committed site/data/orgs.json, the page's one data file.

Standard library only, so it runs in CI against the committed files. It checks
the JSON against the committed data/processed/layout.csv, so a page file built
from a stale layout fails here.
"""

import csv
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SITE_DATA = ROOT / "site" / "data" / "orgs.json"
LAYOUT = ROOT / "data" / "processed" / "layout.csv"
THEMES = ROOT / "data" / "processed" / "themes.csv"
THEME_NAMES = ROOT / "data" / "theme_names.csv"

# Kept apart from build_site_data.FIELDS on purpose: a new field fails here
# until it is added in both places (no personal name may reach an output, SPEC §6).
ALLOWED_FIELDS = [
    "bn", "name", "legal_name", "designation", "municipality", "area",
    "category_code", "category", "sub_category", "theme", "theme_group", "fpe",
    "revenue_band", "has_paid_staff", "staff_full_time", "staff_part_time", "listed_since",
    "x", "y", "neighbours", "description", "website",
    "gives_to", "receives_from", "gives_outside", "flags",
]
GIFT_BANDS = {"under_1k", "1k_10k", "10k_100k", "100k_plus", None}
PERSON_WORDS = re.compile(r"director|officer|trustee|first|last|initial|position|person", re.I)
KNOWN_FLAGS = {
    # src/build_orgs.py
    "revenue_not_reported", "revenue_negative", "staff_not_reported", "paid_staff_not_reported",
    "paid_staff_zero_positions", "no_financial_row", "no_general_info_row", "no_compensation_row",
    "multiple_periods", "periods_differ", "category_not_decoded", "sub_category_not_decoded",
    "designation_not_decoded", "listing_gap",
    # src/layout.py
    "no_description", "short_description", "shared_description", "no_other_description",
    # src/build_site_data.py
    "website_unusable", "gift_donee_bn_malformed",
}
# What the page may turn into a link: a scheme, a dotted host, a path with no
# space and no "@" (CRA's website field also holds names and email addresses).
WEB_LINK = re.compile(r"^https?://(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+[a-z]{2,}(?:/[^\s@]*)?$")


@pytest.fixture(scope="module")
def doc():
    return json.loads(SITE_DATA.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def orgs(doc):
    return doc["orgs"]


@pytest.fixture(scope="module")
def layout_rows():
    with open(LAYOUT, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def test_fields_are_exactly_the_approved_ones(orgs):
    assert orgs and all(list(o) == ALLOWED_FIELDS for o in orgs)


def test_no_field_names_a_person():
    assert [f for f in ALLOWED_FIELDS if PERSON_WORDS.search(f)] == []


def test_source_names_the_cra_pull(doc):
    assert set(doc) == {"source", "orgs"}
    assert re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", doc["source"]["cra_retrieved_utc"])


def test_listed_since_is_a_list_year_within_the_header_range(doc, orgs):
    """The page shows "1990 or earlier" at listed_since_from and bands back from list_year."""
    lo, hi = doc["source"]["listed_since_from"], doc["source"]["list_year"]
    assert (lo, hi) == (1990, 2024)
    years = [o["listed_since"] for o in orgs]
    assert all(type(y) is int and lo <= y <= hi for y in years)
    assert min(years) == lo and max(years) == hi
    # A charity first on the current list has no earlier list to be missing from.
    assert not [o["bn"] for o in orgs if o["listed_since"] == hi and "listing_gap" in o["flags"]]


def test_one_entry_per_layout_row_in_the_same_order(orgs, layout_rows):
    assert [o["bn"] for o in orgs] == [r["bn"] for r in layout_rows]


def test_positions_and_neighbours_match_the_layout(orgs, layout_rows):
    for o, r in zip(orgs, layout_rows):
        assert o["x"] == (float(r["x"]) if r["x"] else None), o["bn"]
        assert o["y"] == (float(r["y"]) if r["y"] else None), o["bn"]
        want = [[b, float(s)] for b, s in (n.split(":") for n in r["neighbours"].split(";") if n)]
        assert o["neighbours"] == want, o["bn"]
        assert set(r["flags"].split(";")) - {""} <= set(o["flags"]), o["bn"]


def test_placed_exactly_when_there_is_a_description(orgs):
    for o in orgs:
        has_text = isinstance(o["description"], str) and o["description"].strip() != ""
        assert (o["x"] is not None) == has_text or "no_other_description" in o["flags"], o["bn"]
        assert o["description"] is None or has_text, o["bn"]


def test_every_entry_has_area_and_municipality(orgs):
    for o in orgs:
        assert o["area"] in {"edmonton", "metro_ring"}, o["bn"]
        assert o["municipality"], o["bn"]


def test_websites_are_web_links_only(orgs):
    for o in orgs:
        assert o["website"] is None or WEB_LINK.match(o["website"]), (o["bn"], o["website"])
        if "website_unusable" in o["flags"]:
            assert o["website"] is None, o["bn"]


def test_only_flags_we_know(orgs):
    assert set().union(*(o["flags"] for o in orgs)) <= KNOWN_FLAGS


def test_gift_links_join_charities_on_the_map_both_ways(orgs):
    bns = {o["bn"] for o in orgs}
    gives = {(o["bn"], d, b) for o in orgs for d, b in o["gives_to"]}
    receives = {(g, o["bn"], b) for o in orgs for g, b in o["receives_from"]}
    assert gives and gives == receives
    assert sum(len(o["gives_to"]) for o in orgs) == len(gives), "a pair is listed twice"
    for giver, donee, band in gives:
        assert giver in bns and donee in bns and giver != donee, (giver, donee)
        assert band in GIFT_BANDS, (giver, donee, band)


def test_gives_outside_is_a_count(orgs):
    assert all(isinstance(o["gives_outside"], int) and o["gives_outside"] >= 0 for o in orgs)
    # A malformed donee number is never linked, so it is counted outside.
    for o in orgs:
        if "gift_donee_bn_malformed" in o["flags"]:
            assert o["gives_outside"] > 0, o["bn"]


def _csv(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def test_each_org_carries_its_theme_from_the_committed_themes_file(orgs):
    named = {r["theme"]: (r["name"], r["group"]) for r in _csv(THEME_NAMES)}
    want = {r["bn"]: named[r["theme"]] if r["theme"] else (None, None) for r in _csv(THEMES)}
    assert {o["bn"]: (o["theme"], o["theme_group"]) for o in orgs} == want
    assert any(o["theme"] for o in orgs)


def test_every_theme_has_exactly_one_hand_kept_name_and_group():
    names = _csv(THEME_NAMES)
    label = {r["theme"]: r["theme_label"] for r in _csv(THEMES) if r["theme"]}
    assert sorted(r["theme"] for r in names) == sorted(label)
    assert all(r["draft_label"] == label[r["theme"]] for r in names)
    assert all(r["name"].strip() and r["group"].strip() and r["name"][0] not in "#_" for r in names)
    group_of = {}
    for r in names:  # merging two themes means giving them one name, so a name has one group
        assert group_of.setdefault(r["name"], r["group"]) == r["group"], r["name"]
