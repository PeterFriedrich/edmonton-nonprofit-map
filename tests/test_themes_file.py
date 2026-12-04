"""Contract of the committed data/processed/themes.csv.

Standard library only, so it runs in CI against the committed files, and
checks them against the committed data/processed/layout.csv.
"""

import csv
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
THEMES = ROOT / "data" / "processed" / "themes.csv"
LAYOUT = ROOT / "data" / "processed" / "layout.csv"

# Kept apart from themes.COLUMNS and its sizes on purpose: a change fails here
# until it is made in both places (no personal name may reach an output, SPEC §6).
ALLOWED_COLUMNS = ["bn", "theme", "theme_label", "fine_group", "near_themes", "text_sha256"]
# A redraw gives themes of 10 to 120 orgs. Frozen themes then drift as new orgs
# are placed and others leave; past these looser bounds CI goes red, which is
# the signal to redraw (`src/themes.py --recluster`) and rename.
THEME_CAP = 180
THEME_MIN = 5


def _read(path):
    with open(path, encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        return reader.fieldnames, list(reader)


@pytest.fixture(scope="module")
def rows():
    columns, rows = _read(THEMES)
    assert columns == ALLOWED_COLUMNS
    return rows


@pytest.fixture(scope="module")
def layout_rows():
    return _read(LAYOUT)[1]


def test_one_row_per_layout_row_in_the_same_order(rows, layout_rows):
    assert [r["bn"] for r in rows] == [r["bn"] for r in layout_rows]


def test_an_org_with_no_description_has_no_theme_or_group(rows, layout_rows):
    undescribed = {r["bn"] for r in layout_rows if "no_description" in r["flags"].split(";")}
    assert undescribed
    for r in rows:
        if r["bn"] in undescribed:
            assert (r["theme"], r["theme_label"], r["fine_group"], r["near_themes"], r["text_sha256"]) == ("", "", "", "", "")
        else:
            assert len(r["text_sha256"]) == 64, r["bn"]  # freezing keys on it


def test_theme_sizes_are_within_bounds(rows):
    sizes = Counter(r["theme"] for r in rows if r["theme"])
    assert sizes and min(sizes.values()) >= THEME_MIN and max(sizes.values()) <= THEME_CAP


def test_each_theme_has_one_label_and_each_label_one_theme(rows):
    pairs = {(r["theme"], r["theme_label"]) for r in rows if r["theme"]}
    assert all(label for _, label in pairs)
    assert len(pairs) == len({t for t, _ in pairs}) == len({label for _, label in pairs})
    assert all(not r["theme_label"] for r in rows if not r["theme"])


def test_fine_groups_nest_inside_one_theme(rows):
    # Theme and group IDs are frozen keys: once drawn, their namesake org may leave the table.
    theme_of_group = {}
    for r in rows:
        if r["fine_group"]:
            assert r["theme"] and theme_of_group.setdefault(r["fine_group"], r["theme"]) == r["theme"], r["bn"]


def test_fine_groups_have_at_least_two_members(rows):
    sizes = Counter(r["fine_group"] for r in rows if r["fine_group"])
    assert sizes and min(sizes.values()) >= 2


def test_near_themes_are_other_existing_themes(rows):
    existing = {r["theme"] for r in rows if r["theme"]}
    for r in rows:
        near = [t for t in r["near_themes"].split(";") if t]
        assert len(near) == len(set(near))
        assert set(near) <= existing and r["theme"] not in near
