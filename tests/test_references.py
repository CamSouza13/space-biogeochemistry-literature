import copy
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from build import build_page, load, to_bibtex, validate  # noqa: E402

REFS = load()


def test_shipped_references_are_valid():
    assert validate(REFS) == []


def test_ids_are_unique():
    assert len({r["id"] for r in REFS}) == len(REFS)


def test_incomplete_entries_explain_what_is_missing():
    for r in REFS:
        if r["status"] == "incomplete":
            assert r["note"]


def test_validation_catches_problems():
    bad = copy.deepcopy(REFS)
    bad[0]["tags"] = ["astrology"]
    bad[1]["doi"] = "not-a-doi"
    bad[2]["id"] = bad[3]["id"]
    del bad[4]["title"]
    errors = validate(bad)
    assert any("unknown tag" in e for e in errors)
    assert any("malformed doi" in e for e in errors)
    assert any("duplicate id" in e for e in errors)
    assert any("title is required" in e for e in errors)


def test_bibtex_has_one_entry_per_reference():
    bib = to_bibtex(REFS)
    assert len(re.findall(r"^@\w+\{", bib, re.M)) == len(REFS)
    for r in REFS:
        assert "{" + r["id"] + "," in bib
    assert bib.count("{") == bib.count("}")


def test_committed_outputs_are_current():
    assert (ROOT / "references.bib").read_text(encoding="utf-8") == to_bibtex(REFS)
    assert (ROOT / "docs" / "index.html").read_text(encoding="utf-8") == build_page(REFS)


def test_page_embeds_all_references():
    page = build_page(REFS)
    payload = re.search(r'<script id="data" type="application/json">(.*?)</script>', page, re.S).group(1)
    assert [r["id"] for r in json.loads(payload.replace("<\\/", "</"))] == [r["id"] for r in REFS]
