"""Rules of src/themes.py on small synthetic vectors. Needs numpy and scipy (not in CI)."""

import sys
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")
pytest.importorskip("scipy")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import themes  # noqa: E402

DIM = 16


def blobs(*sizes, spread=0.05, seed=0):
    """Tight groups around far-apart centres; a size-1 blob is a loner."""
    rng = np.random.default_rng(seed)
    out = []
    for k, n in enumerate(sizes):
        centre = np.zeros(DIM)
        centre[k] = 1.0
        out.append(centre + rng.normal(0, spread, (n, DIM)))
    return np.vstack(out)


def members(theme):
    out = {}
    for i, t in enumerate(theme):
        if t is not None:
            out.setdefault(t, []).append(i)
    return out


def test_groups_big_enough_become_themes_and_small_ones_and_loners_do_not():
    # Under the size cap, the small blob and the loner would join a theme
    # unless the height limit stops it.
    vec = blobs(12, 12, 5, 1)
    theme, fine = themes.groups(vec, cap=20, least=10, height=0.5)
    assert sorted(map(sorted, members(theme).values())) == [list(range(12)), list(range(12, 24))]
    assert theme[24:] == [None] * 6
    assert fine[24:] == [None] * 6  # the small blob is close-knit, but fine groups live inside themes


def test_no_theme_is_larger_than_the_cap():
    # One loose blob of 60 must be split, not kept whole.
    vec = blobs(60, 12, spread=0.4)
    theme, _ = themes.groups(vec, cap=20, least=5, height=9.0)  # the cap alone must split it
    sizes = [len(m) for m in members(theme).values()]
    assert sizes and max(sizes) <= 20 and min(sizes) >= 5
    assert sum(t is not None for t in theme[:60]) > 0


def test_a_theme_is_named_by_its_own_medoid():
    vec = blobs(12, 12)
    theme, _ = themes.groups(vec, cap=20, least=10)
    for t, rows in members(theme).items():
        assert t in rows and t == themes.medoid(vec, rows)


def test_medoid_is_the_most_central_row():
    vec = np.array([[1.0, 0.0], [1.0, 0.1], [1.0, 0.2], [0.0, 1.0]])
    assert themes.medoid(vec, [0, 1, 2]) == 1
    assert themes.medoid(vec, [3, 0, 1, 2]) == 2  # the far row pulls the centre its way


def test_fine_groups_nest_inside_one_theme_and_singletons_have_none():
    vec = np.vstack([blobs(12, 12, spread=0.05), blobs(1, seed=3)[:, ::-1]])
    theme, fine = themes.groups(vec, cap=30, least=10, fine_cut=0.1)
    by_fine = {}
    for i, f in enumerate(fine):
        if f is not None:
            by_fine.setdefault(f, set()).add(theme[i])
    assert by_fine and all(len(ts) == 1 for ts in by_fine.values())
    assert fine[-1] is None


def test_a_fine_cut_above_a_theme_does_not_merge_two_themes():
    vec = blobs(12, 12)
    theme, fine = themes.groups(vec, cap=12, least=10, fine_cut=1.9)
    assert len(members(theme)) == 2
    assert {fine[i] for i in range(12)} != {fine[i] for i in range(12, 24)}


def test_near_themes_need_the_share_and_skip_the_own_theme():
    theme = [0, 0, 0, 3, 3, 3, None]
    nbrs = np.array([[1, 3, 4, 5], [0, 3, 4, 6], [0, 1, 3, 6], [4, 5, 0, 1], [3, 5, 0, 6], [3, 4, 6, 6], [0, 1, 3, 4]])
    near = themes.near_themes(theme, nbrs, share=2)
    assert near == [[3], [3], [], [0], [], [], [0, 3]]


def test_labels_are_distinctive_and_unique():
    theme = [0, 0, 0, 3, 3, 3, None]
    # "society" is in every text, so it never names a theme; a word in one text only is skipped.
    texts = ["society choir music", "society choir music", "society choir concerts",
             "society animal rescue", "society animal rescue", "society animal dogs", "society"]
    assert themes.labels(theme, texts, words=2) == {0: "choir · music", 3: "animal · rescue"}
    texts[3:6] = texts[:3]
    assert themes.labels(theme, texts, words=2) == {0: "music · choir", 3: "music · choir (2)"}


def test_themes_with_no_scoring_word_are_unnamed_and_still_unique():
    assert themes.labels([0, 0, 1, 1], ["a", "b", "c", "d"]) == {0: "unnamed", 1: "unnamed (2)"}


def test_rows_cover_every_org_in_org_order_with_blanks_for_the_undescribed():
    vec = blobs(12, 12)
    bns = [f"B{i:02d}" for i in range(24)]
    orgs = [{"bn": "NONE"}] + [{"bn": b} for b in reversed(bns)]
    out = themes.rows(orgs, [{"bn": b} for b in bns], vec, {b: "music concerts" for b in bns})
    assert [r["bn"] for r in out] == [o["bn"] for o in orgs]
    assert all(list(r) == themes.COLUMNS for r in out)
    assert {k: v for k, v in out[0].items() if k != "bn"} == dict.fromkeys(themes.COLUMNS[1:], "")
    assert all(r["theme"] in bns for r in out[1:])


def test_rows_are_the_same_on_a_rerun():
    vec = blobs(12, 12, 5, 1, spread=0.2)
    bns = [f"B{i:02d}" for i in range(len(vec))]
    args = ([{"bn": b} for b in bns], [{"bn": b} for b in bns], vec, {b: "text here" for b in bns})
    assert themes.rows(*args) == themes.rows(*args)


def _frozen_setup():
    vec = blobs(12, 12, spread=0.05)
    bns = [f"B{i:02d}" for i in range(24)]
    text = {b: f"text {b}" for b in bns}
    index = [{"bn": b} for b in bns]
    return vec, bns, text, index, themes.rows(index, index, vec, text)


def test_a_frozen_rerun_on_the_same_data_is_identical_to_the_redraw():
    vec, _, text, index, drawn = _frozen_setup()
    assert themes.rows(index, index, vec, text, frozen=drawn) == drawn


def test_frozen_themes_are_kept_even_where_a_redraw_would_differ():
    vec, bns, text, index, drawn = _frozen_setup()
    hand = [dict(r, theme="KEPT", theme_label="kept words") for r in drawn]
    out = themes.rows(index, index, vec, text, frozen=hand)
    assert {r["theme"] for r in out} == {"KEPT"}


def test_a_new_or_rewritten_org_takes_the_theme_most_of_its_unchanged_neighbours_hold():
    vec, bns, text, index, drawn = _frozen_setup()
    theme_of = {r["bn"]: r["theme"] for r in drawn}
    new = np.vstack([vec, vec[0] + 0.01])  # a new org right beside the first blob
    text2 = dict(text, B05="rewritten", NEW="new text")
    index2 = index + [{"bn": "NEW"}]
    out = {r["bn"]: r for r in themes.rows(index2, index2, new, text2, frozen=drawn)}
    for bn in ("NEW", "B05"):
        assert out[bn]["theme"] == theme_of["B00"] and out[bn]["fine_group"] == ""
        assert out[bn]["theme_label"] == next(r["theme_label"] for r in drawn if r["bn"] == "B00")
    assert out["B13"]["theme"] == theme_of["B13"]


def test_a_placed_org_whose_neighbours_split_between_themes_gets_none():
    picked = themes.assign(["A", "B", "C", "D", "NEW"], np.array([[1, 0], [1, 0.01], [0.99, 0], [0, 1], [1, 0.005]]),
                           ["a", "b", "c", "d", "new"],
                           [{"bn": b, "text_sha256": s, "theme": t, "theme_label": t, "fine_group": ""}
                            for b, s, t in [("A", "a", "T1"), ("B", "b", "T2"), ("C", "c", ""), ("D", "d", "T1")]],
                           k=3, share=1)
    assert picked[4] == ("", "", "")  # nearest three: T1, T2 and one with none, a tie
    assert themes.assign(["A", "B", "NEW"], np.array([[1, 0], [0.9, 0.1], [1, 0.01]]), ["a", "b", "new"],
                         [{"bn": "A", "text_sha256": "a", "theme": "T1", "theme_label": "t", "fine_group": "F"},
                          {"bn": "B", "text_sha256": "b", "theme": "", "theme_label": "", "fine_group": ""}],
                         k=2, share=2)[2] == ("", "", "")  # one of two neighbours is under the share
