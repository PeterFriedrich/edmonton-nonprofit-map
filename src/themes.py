"""Group charities into broad themes by description similarity.

    python src/themes.py              # keep the committed themes, place new orgs
    python src/themes.py --recluster  # redraw every theme (then rename them)

Reads data/processed/orgs.csv and the embeddings from embed_programs.py;
writes data/processed/themes.csv with one row per org-table row. Nothing is
dropped: an org with no description, or one whose closest group is too small
to be a theme, gets a blank theme.

Themes are frozen, because their names in data/theme_names.csv are kept by
hand and a fresh clustering redraws about half of them when 5% of orgs change
(measured 2026-12-03). By default an org whose description is unchanged
(`text_sha256`) keeps its row; a new or changed one takes the theme that at
least ASSIGN_SHARE of its nearest unchanged orgs hold, or none. Placed orgs get
no fine group. `--recluster` redraws everything from the tree below.

One average-linkage tree on cosine distance over the full vectors. Broad
themes come from walking it from the top and splitting any node larger than
THEME_CAP, or whose members are on average further apart than THEME_HEIGHT
(so a far-off loner is not swept into a small theme). A single height cut gave one blob of 550 to 950 orgs, because the
churches' descriptions are much closer to each other than anything else is.
Fine groups cut the same tree at FINE_CUT inside each theme, so they nest.
`near_themes` lists other themes that hold at least NEAR_SHARE of an org's
neighbours: overlap, stored for later use, not shown on the page.

`theme_label` is a draft: each theme's most distinctive words, made unique. The
names shown on the page are kept by hand in data/theme_names.csv.
"""

import argparse
import csv
import logging
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from scipy.cluster.hierarchy import fcluster, linkage, to_tree
from scipy.spatial.distance import squareform

import embed_programs
import layout

ROOT = Path(__file__).resolve().parent.parent
PROCESSED = ROOT / "data" / "processed"

# The output contract; tests/test_themes_file.py holds its own copy.
COLUMNS = ["bn", "theme", "theme_label", "fine_group", "near_themes", "text_sha256"]
THEME_CAP = 120
THEME_MIN = 10
THEME_HEIGHT = 0.5
FINE_CUT = 0.25
NEAR_SHARE = 3
LABEL_WORDS = 3
ASSIGN_SHARE = 5

log = logging.getLogger(__name__)


def tree(vectors: np.ndarray) -> np.ndarray:
    unit = vectors / np.linalg.norm(vectors, axis=1, keepdims=True)
    dist = np.clip(1 - unit @ unit.T, 0, None)
    np.fill_diagonal(dist, 0)
    return linkage(squareform(dist, checks=False), "average")


def medoid(vectors: np.ndarray, members: list[int]) -> int:
    """The member with the highest summed cosine similarity to the others; ties to the first."""
    unit = vectors[members] / np.linalg.norm(vectors[members], axis=1, keepdims=True)
    return members[int(np.argmax((unit @ unit.T).sum(axis=1)))]


def groups(vectors: np.ndarray, cap: int = THEME_CAP, least: int = THEME_MIN,
           height: float = THEME_HEIGHT, fine_cut: float = FINE_CUT) -> tuple[list[int | None], list[int | None]]:
    """Per row: its theme and its fine group, each named by its medoid row, or None.

    Fine groups exist only inside a theme.
    """
    n = len(vectors)
    theme: list[int | None] = [None] * n
    fine: list[int | None] = [None] * n
    if n < 2:
        return theme, fine
    z = tree(vectors)
    stack = [to_tree(z)]
    while stack:
        node = stack.pop()
        if node.count > cap or node.dist > height:
            stack += [node.right, node.left]
        elif node.count >= least:
            members = sorted(node.pre_order())
            m = medoid(vectors, members)
            for i in members:
                theme[i] = m
    cut = fcluster(z, fine_cut, "distance")
    by_key: dict[tuple, list[int]] = {}
    for i in range(n):
        if theme[i] is not None:
            by_key.setdefault((theme[i], cut[i]), []).append(i)
    for members in by_key.values():
        if len(members) > 1:
            m = medoid(vectors, members)
            for i in members:
                fine[i] = m
    return theme, fine


def near_themes(theme: list, neighbours: np.ndarray, share: int = NEAR_SHARE) -> list:
    """Per row: other themes holding at least `share` of its neighbours, most first, ties by ID."""
    out = []
    for i, row in enumerate(neighbours):
        counts = Counter(theme[j] for j in row if theme[j] is not None and theme[j] != theme[i])
        out.append([t for t, c in sorted(counts.items(), key=lambda tc: (-tc[1], tc[0])) if c >= share])
    return out


def labels(theme: list[int | None], texts: list[str], words: int = LABEL_WORDS) -> dict[int, str]:
    """Each theme's most distinctive words (share in the theme times inverse document frequency)."""
    docs = [set(re.findall(r"[a-z]{4,}", t.lower())) for t in texts]
    df = Counter(w for d in docs for w in d)
    out: dict[int, str] = {}
    for t in sorted({t for t in theme if t is not None}):
        members = [i for i, x in enumerate(theme) if x == t]
        tf = Counter(w for i in members for w in docs[i])
        score = {w: c / len(members) * np.log(len(docs) / df[w]) for w, c in tf.items() if c > 1}
        top = sorted(score, key=lambda w: (-score[w], w))[:words]
        base = label = " · ".join(top) or "unnamed"
        # Two themes may share their top words; a count keeps the labels apart.
        k = 2
        while label in out.values():
            label = f"{base} ({k})"
            k += 1
        out[t] = label
    return out


def assign(bns: list[str], vectors: np.ndarray, sha: list[str], frozen: list[dict],
           k: int = layout.NEIGHBOURS, share: int = ASSIGN_SHARE) -> list[tuple[str, str, str]]:
    """Per row: (theme, label, fine group). Unchanged orgs keep their frozen row; the rest take
    the theme held by at least `share` of their k nearest unchanged orgs, if one theme alone does."""
    prev = {r["bn"]: r for r in frozen}
    out = [("", "", "")] * len(bns)
    kept = [i for i, b in enumerate(bns) if b in prev and prev[b]["text_sha256"] == sha[i]]
    for i in kept:
        r = prev[bns[i]]
        out[i] = (r["theme"], r["theme_label"], r["fine_group"])
    rest = sorted(set(range(len(bns))) - set(kept))
    if not rest or not kept:
        return out
    unit = vectors / np.linalg.norm(vectors, axis=1, keepdims=True)
    sim = unit[rest] @ unit[kept].T
    nearest = np.argsort(-sim, axis=1, kind="stable")[:, :k]
    for r, i in enumerate(rest):
        counts = Counter(out[kept[j]][:2] for j in nearest[r] if out[kept[j]][0]).most_common(2)
        if counts and counts[0][1] >= share and (len(counts) == 1 or counts[1][1] < counts[0][1]):
            out[i] = (*counts[0][0], "")
    return out


def rows(orgs: list[dict], index: list[dict], vectors: np.ndarray, text: dict[str, str],
         frozen: list[dict] | None = None) -> list[dict]:
    """One row per org. With `frozen` (the committed themes.csv) themes are kept; without, redrawn."""
    bns = [r["bn"] for r in index]
    sha = [embed_programs.sha(text[b]) for b in bns]
    if frozen is None:
        theme, fine = groups(vectors)
        names = labels(theme, [text[b] for b in bns])
        picked = [(bns[t], names[t], bns[f] if f is not None else "") if t is not None else ("", "", "")
                  for t, f in zip(theme, fine)]
    else:
        picked = assign(bns, vectors, sha, frozen)
    near_idx, _ = layout.nearest(vectors, layout.NEIGHBOURS) if len(bns) > 1 else (np.zeros((len(bns), 0), int), None)
    near = near_themes([p[0] or None for p in picked], near_idx)
    by_bn = {}
    for i, bn in enumerate(bns):
        by_bn[bn] = {
            "bn": bn,
            "theme": picked[i][0],
            "theme_label": picked[i][1],
            "fine_group": picked[i][2],
            "near_themes": ";".join(near[i]),
            "text_sha256": sha[i],
        }
    blank = dict.fromkeys(COLUMNS[1:], "")
    return [by_bn.get(o["bn"], {"bn": o["bn"], **blank}) for o in orgs]


def write(out: list[dict], path: Path) -> None:
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(out)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--processed", type=Path, default=PROCESSED)
    parser.add_argument("--programs", type=Path, default=embed_programs.PROGRAMS)
    parser.add_argument("--model", default=embed_programs.MODEL)
    parser.add_argument("--recluster", action="store_true",
                        help="redraw every theme; the names in data/theme_names.csv must then be redone")
    parser.add_argument("--log-level", default="INFO")
    args = parser.parse_args()
    logging.basicConfig(level=args.log_level, format="%(asctime)s %(levelname)s %(message)s")

    orgs = embed_programs.read_csv(args.processed / "orgs.csv")
    text = embed_programs.descriptions(orgs, embed_programs.read_csv(args.programs))
    index = embed_programs.read_csv(args.processed / "embeddings_index.csv")
    layout.check_current(index, text, args.model)
    path = args.processed / "themes.csv"
    frozen = None
    if not args.recluster:
        if not path.exists():
            raise SystemExit(f"{path} is missing: run with --recluster to draw the themes")
        frozen = embed_programs.read_csv(path)
        if "text_sha256" not in frozen[0]:
            raise SystemExit(f"{path} has no text_sha256 column: run once with --recluster")
    out = rows(orgs, index, np.load(args.processed / "embeddings.npy"), text, frozen)
    write(out, path)
    if frozen is not None:
        before = {r["bn"]: r for r in frozen}
        placed = [r for r in out if r["text_sha256"] and before.get(r["bn"], {}).get("text_sha256") != r["text_sha256"]]
        log.info("frozen: kept=%d placed_new_or_changed=%d of_them_no_theme=%d left_the_table=%d",
                 sum(bool(r["text_sha256"]) for r in out) - len(placed), len(placed),
                 sum(not r["theme"] for r in placed), len(before.keys() - {r["bn"] for r in out}))
    sizes = Counter(r["theme"] for r in out if r["theme"])
    log.info("wrote orgs=%d described=%d themes=%d in_a_theme=%d described_no_theme=%d "
             "largest=%d smallest=%d with_near_themes=%d",
             len(out), len(index), len(sizes), sum(sizes.values()),
             len(index) - sum(sizes.values()), max(sizes.values(), default=0),
             min(sizes.values(), default=0), sum(bool(r["near_themes"]) for r in out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
