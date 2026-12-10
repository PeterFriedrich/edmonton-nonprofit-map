"""The Pages build (scripts/build_site.py) and the page's text-only rendering rule."""

import csv
import hashlib
import io
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
sys.path.insert(0, str(ROOT / "scripts"))

import build_site  # noqa: E402

LOCAL_REF = re.compile(r'(?:href|src|data-orgs|data-registry)="([^"#:]+\.(?:css|js|json)[^"]*)"')


def _sha10(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:10]


@pytest.fixture
def built(tmp_path):
    out = tmp_path / "_site"
    build_site.build(SITE, out)
    return out


def test_every_asset_is_referenced_with_its_current_content_hash(built):
    html = (built / "index.html").read_text(encoding="utf-8")
    refs = LOCAL_REF.findall(html)
    assert refs, "no asset references found"
    for ref in refs:
        path, _, query = ref.partition("?")
        assert query == f"v={_sha10(built / path)}", ref
    shipped = {p.relative_to(built).as_posix() for p in built.rglob("*") if p.suffix in {".css", ".js", ".json"}}
    assert shipped == {r.partition("?")[0] for r in refs}


def test_the_source_page_stays_unstamped(built):
    assert "?v=" not in (SITE / "index.html").read_text(encoding="utf-8")


def _copy_site(tmp_path):
    src = tmp_path / "src"
    shutil.copytree(SITE, src)
    return src


def test_a_reference_to_a_missing_file_stops_the_build(tmp_path):
    src = _copy_site(tmp_path)
    page = src / "index.html"
    page.write_text(page.read_text(encoding="utf-8").replace('src="app.js"', 'src="main.js"'), encoding="utf-8")
    with pytest.raises(ValueError, match="main.js, which does not exist"):
        build_site.build(src, tmp_path / "_site")


def test_a_dropped_reference_stops_the_build(tmp_path):
    src = _copy_site(tmp_path)
    page = src / "index.html"
    page.write_text(page.read_text(encoding="utf-8").replace(' data-orgs="data/orgs.json"', ""), encoding="utf-8")
    with pytest.raises(ValueError, match="no longer references"):
        build_site.build(src, tmp_path / "_site")


def test_an_unreferenced_asset_stops_the_build(tmp_path):
    src = _copy_site(tmp_path)
    (src / "extra.js").write_text("// not linked\n", encoding="utf-8")
    with pytest.raises(ValueError, match="never references"):
        build_site.build(src, tmp_path / "_site")


def test_the_build_only_replaces_a_folder_named_site(tmp_path):
    keep = tmp_path / "docs"
    keep.mkdir()
    with pytest.raises(ValueError, match="must be named _site"):
        build_site.build(SITE, keep)
    assert keep.exists()


def test_the_build_never_replaces_its_own_source(tmp_path):
    src = tmp_path / "_site"
    shutil.copytree(SITE, src)
    with pytest.raises(ValueError, match="overlap"):
        build_site.build(src, src)
    assert (src / "index.html").exists()


def test_every_flag_in_the_data_has_a_note_on_the_card():
    code = (SITE / "app.js").read_text(encoding="utf-8")
    block = code[code.index("const FLAG_TEXT = {"):]
    block = block[:block.index("};")]
    explained = set(re.findall(r"^\s+(\w+):", block, re.M))
    data = json.loads((SITE / "data" / "orgs.json").read_text(encoding="utf-8"))
    used = {f for o in data["orgs"] for f in o["flags"]} - {"no_description"}
    assert used - explained == set()


# CRA descriptions and names are free text (some contain "<", ">" and "&"), so
# the page must never hand a string to the HTML parser (docs/SPEC_map.md §6).
HTML_SINKS = re.compile(r"innerHTML|outerHTML|insertAdjacentHTML|document\.write|DOMParser|createContextualFragment"
                        r"|\beval\(|new Function|srcdoc")


def test_the_page_script_never_parses_strings_as_html():
    code = (SITE / "app.js").read_text(encoding="utf-8")
    assert HTML_SINKS.findall(code) == []


def test_the_page_loads_no_third_party_script_or_style():
    html = (SITE / "index.html").read_text(encoding="utf-8")
    assert re.findall(r'<(?:script|link)[^>]+(?:src|href)="(?:https?:)?//', html) == []
    assert "Content-Security-Policy" in html and "script-src 'self'" in html


def _js_function(code: str, name: str) -> str:
    start = code.index(f"  function {name}(")
    depth, i = 0, code.index("{", start)
    while True:
        depth += {"{": 1, "}": -1}.get(code[i], 0)
        if depth == 0:
            return code[start:i + 1]
        i += 1


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_listed_since_bands_and_floor_marker_on_the_page(tmp_path):
    """Runs the page's own band and card-text functions on the committed data.

    The bands must split every org once, as the T-6 plan sets them for the 2024
    list; "or earlier" must appear exactly when the first list is 1990, the
    first CRA publishes.
    """
    code = (SITE / "app.js").read_text(encoding="utf-8")
    script = tmp_path / "since.js"
    script.write_text("let sinceBands = [], sinceFrom = 0;\n"
                      + "\n".join(_js_function(code, n) for n in ("makeSinceBands", "sinceBand", "sinceText"))
                      + """
const doc = JSON.parse(require("fs").readFileSync(process.argv[2], "utf8"));
sinceFrom = doc.source.listed_since_from;
sinceBands = makeSinceBands(sinceFrom, doc.source.list_year);
console.log(JSON.stringify({
  bands: sinceBands.map((b) => [b.id, b.label]),
  inBands: doc.orgs.map((o) => sinceBands.filter((b) => o.listed_since >= b.from && o.listed_since <= b.to).length),
  band: doc.orgs.map((o) => sinceBand(o).id),
  text: doc.orgs.map(sinceText),
}));
""", encoding="utf-8")
    out = subprocess.run(["node", str(script), str(SITE / "data" / "orgs.json")],
                         capture_output=True, text=True, check=True)
    got = json.loads(out.stdout)
    data = json.loads((SITE / "data" / "orgs.json").read_text(encoding="utf-8"))
    years = [o["listed_since"] for o in data["orgs"]]
    assert got["bands"] == [["recent", "2020–2024 (last 5 lists)"], ["decade", "2010–2019"],
                            ["older", "1991–2009"], ["floor", "1990 or earlier"]]
    assert set(got["inBands"]) == {1}
    want = ["recent" if y >= 2020 else "decade" if y >= 2010 else "older" if y > 1990 else "floor" for y in years]
    assert got["band"] == want
    assert [t.endswith("or earlier") for t in got["text"]] == [y == 1990 for y in years]
    assert [t[:4] for t in got["text"]] == [str(y) for y in years]


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_since_filter_skips_an_org_in_no_band(tmp_path):
    """An org whose year is outside every band is in none of them; the filter
    must not throw, which blanks the list and the map."""
    code = (SITE / "app.js").read_text(encoding="utf-8")
    script = tmp_path / "matches.js"
    script.write_text('const THEME_GROUP = "#group:", NO_THEME = "_none_";\n'
                      'let state = {area: "", muni: "", cat: "", theme: "", rev: "", staff: "", since: "recent"};\n'
                      "let sinceBands = makeSinceBands(1990, 2024);\n"
                      + "\n".join(_js_function(code, n) for n in ("matches", "sinceBand", "makeSinceBands"))
                      + "\nconsole.log(JSON.stringify([1800, 2022].map((y) => matches({listed_since: y}))));\n",
                      encoding="utf-8")
    out = subprocess.run(["node", str(script)], capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    assert json.loads(out.stdout) == [False, True]


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_the_name_only_list_filters_on_the_committed_registry(tmp_path):
    """The page's own filter and decade functions, run on site/data/registry.json:
    each decade option holds the years it names, and the filters combine."""
    code = (SITE / "app.js").read_text(encoding="utf-8")
    script = tmp_path / "registry.js"
    script.write_text(
        'let state = {q: "", area: "", muni: "", regType: "", regYear: ""};\n'
        + "\n".join(_js_function(code, n) for n in ("regDecade", "registryMatches"))
        + f"\nconst doc = JSON.parse(require('fs').readFileSync({json.dumps(str(SITE / 'data' / 'registry.json'))}, 'utf8'));"
        + """
for (const e of doc.entries) e._search = e.name.toLowerCase();
const bad = doc.entries.filter((e) => { const d = regDecade(e);
  return d === "before1980" ? e.registered >= 1980 : !(e.registered >= +d && e.registered <= +d + 9); });
const n = () => doc.entries.filter(registryMatches).length;
const all = n();
Object.assign(state, {area: "metro_ring"}); const ring = n();
Object.assign(state, {muni: "St. Albert", regYear: "2020"}); const stal20 = n();
const want = doc.entries.filter((e) => e.municipality === "St. Albert" && e.registered >= 2020 && e.registered <= 2029).length;
Object.assign(state, {area: "", muni: "", regYear: "", q: "society"}); const soc = n();
console.log(JSON.stringify({bad: bad.length, all, ring, stal20, want, soc,
  wantRing: doc.entries.filter((e) => e.area === "metro_ring").length,
  wantSoc: doc.entries.filter((e) => e.name.toLowerCase().includes("society")).length}));
""", encoding="utf-8")
    out = subprocess.run(["node", str(script)], capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    r = json.loads(out.stdout)
    assert r["bad"] == 0
    assert r["all"] == len(json.loads((SITE / "data" / "registry.json").read_text(encoding="utf-8"))["entries"])
    assert r["ring"] == r["wantRing"] > 0
    assert r["stal20"] == r["want"] > 0
    assert r["soc"] == r["wantSoc"] > 0


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_back_from_the_name_only_list_clears_its_own_filters(tmp_path):
    """Off screen, the list's Legal type and Registered choices would still narrow
    the search hint's count, with no control left to show why."""
    code = (SITE / "app.js").read_text(encoding="utf-8")
    script = tmp_path / "back.js"
    script.write_text(
        'const PAGE_SIZE = 50;\nlet state = {list: "registry", regType: "Alberta Society", regYear: "2020", shown: 200};\n'
        'let registry = null, registryError = "HTTP 503";\nconst got = [], results = {append: (...xs) => got.push(...xs)};\n'
        "function el(tag, props, ...kids) { return {tag, props, kids}; }\nfunction renderList() {}\nfunction loadRegistry() {}\n"
        + _js_function(code, "renderRegistry")
        + '\nrenderRegistry();\ngot.find((x) => x.props && x.props.className === "link-button back").props.onclick();\n'
        "console.log(JSON.stringify(state));\n", encoding="utf-8")
    out = subprocess.run(["node", str(script)], capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    assert json.loads(out.stdout) == {"list": None, "regType": "", "regYear": "", "shown": 50}


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_the_search_hint_says_what_its_count_covers(tmp_path):
    """The hint's count ignores the charity-only filters, so with one set it must not
    say "also match"; a failed load says so instead of dropping the hint."""
    code = (SITE / "app.js").read_text(encoding="utf-8")
    script = tmp_path / "hint.js"
    script.write_text(
        'const fmt = new Intl.NumberFormat("en-CA");\n'
        'let state = {q: "club", area: "", muni: "", cat: "", theme: "", rev: "", staff: "", since: "", regType: "", regYear: ""};\n'
        'let registryError = "", registry = {entries: [{name: "A CLUB", _search: "a club", area: "edmonton", '
        'municipality: "Edmonton", legal_type: "Alberta Society", registered: 2001}]};\n'
        "function el(tag, props, ...kids) { return {tag, props, kids}; }\nfunction openRegistry() {}\nfunction loadRegistry() {}\n"
        + "\n".join(_js_function(code, n) for n in ("regDecade", "registryMatches", "registryHint"))
        + """
const text = (p) => (p.kids[0].kids ? p.kids[0].kids[0] : p.kids[0]);
const plain = text(registryHint());
state.cat = "Religion"; const filtered = text(registryHint());
registryError = "HTTP 503"; const failed = text(registryHint());
console.log(JSON.stringify({plain, filtered, failed}));
""", encoding="utf-8")
    out = subprocess.run(["node", str(script)], capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    r = json.loads(out.stdout)
    assert r["plain"] == "1 name-only non-profit (not charities) also matches"
    assert "also" not in r["filtered"] and "charity filters don't apply" in r["filtered"]
    assert r["failed"].startswith("Could not load the name-only list (HTTP 503)")


def _run_node(tmp_path, name, body):
    script = tmp_path / name
    script.write_text(body, encoding="utf-8")
    out = subprocess.run(["node", str(script)], capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_shortlist_csv_quotes_every_cell_and_disarms_formulas(tmp_path):
    """Charity names are third-party text opened in a spreadsheet: a cell starting
    with = + - @ would run as a formula, and a quote or comma would split a row."""
    code = (SITE / "app.js").read_text(encoding="utf-8")
    r = _run_node(tmp_path, "csv.js",
        'const CRA_PAGE = "https://cra.example/", fmt = new Intl.NumberFormat("en-CA");\n'
        'const REVENUE_LABEL = {under_50k: "Under $50k"}; let sinceFrom = 1990;\n'
        + "\n".join(_js_function(code, n) for n in ("csvCell", "shortlistCsv", "revenueText", "staffText", "sinceText"))
        + """
const o = {bn: "123456789RR0001", name: '=HYPERLINK("x"), "Ltd"', legal_name: null, municipality: "St. Albert",
  area: "metro_ring", category: "Welfare", theme: "Food banks", theme_group: "Health and social services",
  revenue_band: "under_50k", has_paid_staff: "no", staff_full_time: null, staff_part_time: null,
  listed_since: 1990, website: "-www.example.ca", flags: []};
const text = shortlistCsv([o], "https://map.example/");
console.log(JSON.stringify({text, cells: ["+1", "@a", "-2", "\\tx", "plain", null].map(csvCell)}));
""")
    assert r["cells"] == ['"\'+1"', '"\'@a"', '"\'-2"', '"\'\tx"', '"plain"', '""']
    text = r["text"]
    assert text.startswith("﻿") and text.endswith("\r\n")
    rows = list(csv.reader(io.StringIO(text.lstrip("﻿"), newline="")))
    assert rows[0] == ["Name", "Legal name", "Business number", "Municipality", "Area", "Category", "Theme",
                       "Revenue", "Paid staff", "On CRA's list since", "Website", "CRA page", "Map link"]
    assert rows[1] == ['\'=HYPERLINK("x"), "Ltd"', "", "123456789RR0001", "St. Albert", "Metro ring", "Welfare",
                       "Health and social services › Food banks", "Under $50k", "No paid staff", "1990 or earlier",
                       "'-www.example.ca", "https://cra.example/123456789RR0001", "https://map.example/#123456789RR0001"]


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_a_shortlist_link_or_saved_list_drops_nothing_silently(tmp_path):
    """Unknown, malformed and repeated BNs in a link or a saved list are counted,
    not shown and not lost without a word; known ones keep their order."""
    code = (SITE / "app.js").read_text(encoding="utf-8")
    bns = [o["bn"] for o in json.loads((SITE / "data" / "orgs.json").read_text(encoding="utf-8"))["orgs"][:3]]
    r = _run_node(tmp_path, "parse.js",
        f"const byBn = new Map({json.dumps([[b, {}] for b in bns])});\n"
        'const SHORTLIST_KEY = "shortlist:v1"; let shortlist = [], shortlistGone = 0, shortlistNotKept = false;\n'
        "const store = {};\nconst localStorage = {getItem: (k) => store[k] ?? null, setItem: (k, v) => { store[k] = String(v); }};\n"
        + "\n".join(_js_function(code, n) for n in ("parseBns", "loadShortlist", "saveShortlist", "toggleShortlist"))
        + f"""
const [a, b, c] = {json.dumps(bns)};
const link = parseBns(` ${{c}},${{a.toLowerCase()}},999999999RR0001,<script>,,${{c}}`);
store[SHORTLIST_KEY] = [b, "000000000RR0000", a].join(",");
loadShortlist();
const loaded = {{list: [...shortlist], gone: shortlistGone}};
toggleShortlist(c); toggleShortlist(b);
console.log(JSON.stringify({{link, loaded, after: [...shortlist], saved: store[SHORTLIST_KEY], a, b, c}}));
""")
    a, b, c = r["a"], r["b"], r["c"]
    assert r["link"] == {"bns": [c, a], "unknown": 2}
    assert r["loaded"] == {"list": [b, a], "gone": 1}
    assert r["after"] == [a, c] and r["saved"] == f"{a},{c}"


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_the_shortlist_survives_a_browser_that_refuses_storage(tmp_path):
    """Private modes can throw on localStorage; the list must still work for the
    page's life and say it is not kept, not break the page."""
    code = (SITE / "app.js").read_text(encoding="utf-8")
    r = _run_node(tmp_path, "nostore.js",
        'const byBn = new Map([["123456789RR0001", {}]]);\n'
        'const SHORTLIST_KEY = "shortlist:v1"; let shortlist = [], shortlistGone = 0, shortlistNotKept = false;\n'
        'const localStorage = {getItem: () => { throw new Error("denied"); }, setItem: () => { throw new Error("denied"); }};\n'
        + "\n".join(_js_function(code, n) for n in ("parseBns", "loadShortlist", "saveShortlist", "toggleShortlist"))
        + '\nloadShortlist(); toggleShortlist("123456789RR0001");\nconsole.log(JSON.stringify({shortlist, shortlistNotKept}));\n')
    assert r == {"shortlist": ["123456789RR0001"], "shortlistNotKept": True}
