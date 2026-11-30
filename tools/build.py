#!/usr/bin/env python3
"""Validate references.json and build references.bib and docs/index.html.

Usage: python tools/build.py [--check]

With --check, only validation runs. Standard library only.
"""
from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TYPES = {"article", "preprint", "book", "report", "presentation", "encyclopedia", "thesis", "dataset"}
TAGS = {"facility-experiment", "review", "reference-values", "crops", "microbiome", "network-analysis", "methods",
        "biosphere-2", "bios-3", "lunar-palace", "melissa", "ceef", "modeling", "waste-processing", "atmosphere", "water"}
STATUS = {"complete", "incomplete"}
BIBTYPE = {"article": "article", "preprint": "misc", "book": "book", "report": "techreport", "presentation": "misc",
           "encyclopedia": "misc", "thesis": "phdthesis", "dataset": "misc"}


def load(path: Path = ROOT / "references.json") -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))["references"]


def validate(refs: list[dict]) -> list[str]:
    errors, seen = [], set()
    for i, r in enumerate(refs):
        where = f"entry {i} ({r.get('id', '?')})"
        for key in ("id", "type", "authors", "year", "title", "tags", "status"):
            if not r.get(key):
                errors.append(f"{where}: {key} is required")
        rid = r.get("id", "")
        if not re.fullmatch(r"[a-z][a-z0-9]*", rid):
            errors.append(f"{where}: id must be lowercase letters and digits")
        if rid in seen:
            errors.append(f"{where}: duplicate id")
        seen.add(rid)
        if r.get("type") not in TYPES:
            errors.append(f"{where}: unknown type {r.get('type')!r}")
        if r.get("status") not in STATUS:
            errors.append(f"{where}: status must be one of {sorted(STATUS)}")
        if r.get("status") == "incomplete" and not r.get("note"):
            errors.append(f"{where}: an incomplete entry needs a note saying what is missing")
        for tag in r.get("tags", []):
            if tag not in TAGS:
                errors.append(f"{where}: unknown tag {tag!r}")
        if not isinstance(r.get("year"), int) or not 1900 <= r["year"] <= 2100:
            errors.append(f"{where}: year must be an integer")
        if r.get("doi") and not re.fullmatch(r"10\.\d{4,9}/\S+", r["doi"]):
            errors.append(f"{where}: malformed doi")
        if not (r.get("doi") or r.get("url") or r.get("container") or r.get("publisher")):
            errors.append(f"{where}: needs a doi, url, container, or publisher")
        if not isinstance(r.get("authors"), list) or any(not isinstance(a, str) or not a.strip() for a in r.get("authors", [])):
            errors.append(f"{where}: authors must be a list of names")
    return errors


def _bib_escape(text: str) -> str:
    return text.replace("&", "\\&").replace("%", "\\%")


def to_bibtex(refs: list[dict]) -> str:
    out = []
    for r in sorted(refs, key=lambda r: r["id"]):
        fields = [("author", " and ".join(r["authors"])), ("title", "{" + r["title"] + "}"), ("year", str(r["year"]))]
        kind = BIBTYPE[r["type"]]
        if r.get("container"):
            key = {"article": "journal", "techreport": "number", "book": "series"}.get(kind, "howpublished")
            fields.append((key, r["container"]))
        if kind == "techreport":
            fields.append(("institution", r["authors"][0]))
        for key in ("volume", "pages", "publisher", "doi", "url", "isbn"):
            if r.get(key):
                fields.append((key, r[key].replace("-", "--") if key == "pages" else r[key]))
        if r.get("issue"):
            fields.append(("number", r["issue"]))
        if r.get("note"):
            fields.append(("note", r["note"]))
        body = ",\n".join(f"  {k} = {{{_bib_escape(v)}}}" for k, v in fields)
        out.append(f"@{kind}{{{r['id']},\n{body}\n}}")
    return "\n\n".join(out) + "\n"


PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Space biogeochemistry literature map</title>
<style>
:root { color-scheme: light dark; }
body { font: 15px/1.55 system-ui, sans-serif; margin: 0 auto; max-width: 900px; padding: 24px 16px 64px; }
h1 { font-size: 1.5rem; margin: 0 0 4px; }
.controls { display: flex; gap: 8px; flex-wrap: wrap; margin: 16px 0 8px; }
input, select { font: inherit; padding: 6px 8px; } input { flex: 1 1 260px; }
ol { padding-left: 1.4em; } li { margin-bottom: 14px; }
.tag { border: 1px solid currentColor; border-radius: 3px; padding: 0 5px; font-size: 12px; margin-right: 4px; white-space: nowrap; }
.note { font-size: 13px; opacity: .8; }
</style></head><body>
<h1>Space biogeochemistry literature map</h1>
<p id="summary"></p>
<div class="controls"><input type="search" id="q" placeholder="Search author, title, year" aria-label="Search">
<select id="tag" aria-label="Tag"><option value="">All tags</option></select></div>
<p id="count"></p><ol id="list"></ol>
<script id="data" type="application/json">__DATA__</script>
<script>
const R = JSON.parse(document.getElementById("data").textContent);
const esc = s => String(s).replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const tagSel = document.getElementById("tag");
for (const t of [...new Set(R.flatMap(r => r.tags))].sort()) { const o = document.createElement("option"); o.value = t; o.textContent = t; tagSel.appendChild(o); }
document.getElementById("summary").textContent = R.length + " references, " + R.filter(r => r.status === "complete").length + " with complete citations.";
function cite(r) {
  let s = esc(r.authors.join("; ")) + " (" + r.year + "). " + esc(r.title) + ".";
  if (r.container) s += " <em>" + esc(r.container) + "</em>" + (r.volume ? " " + esc(r.volume) : "") + (r.issue ? "(" + esc(r.issue) + ")" : "") + (r.pages ? ":" + esc(r.pages) : "") + ".";
  if (r.publisher) s += " " + esc(r.publisher) + ".";
  const link = r.doi ? "https://doi.org/" + r.doi : r.url;
  if (link) s += ' <a href="' + esc(link) + '">' + (r.doi ? "doi:" + esc(r.doi) : "link") + "</a>";
  return s;
}
function render() {
  const q = document.getElementById("q").value.trim().toLowerCase(), t = tagSel.value;
  const rows = R.filter(r => (!t || r.tags.includes(t)) && (!q || (r.authors.join(" ") + " " + r.title + " " + r.year + " " + (r.container || "")).toLowerCase().includes(q)))
    .sort((a, b) => a.authors[0].localeCompare(b.authors[0]) || a.year - b.year);
  document.getElementById("count").textContent = rows.length + " of " + R.length + " shown";
  document.getElementById("list").innerHTML = rows.map(r => "<li>" + cite(r) + "<br>" + r.tags.map(x => '<span class="tag">' + esc(x) + "</span>").join("") +
    (r.status === "incomplete" ? '<div class="note">Incomplete citation: ' + esc(r.note) + "</div>" : "") + "</li>").join("");
}
document.getElementById("q").addEventListener("input", render); tagSel.addEventListener("input", render); render();
</script></body></html>
"""


def build_page(refs: list[dict]) -> str:
    return PAGE.replace("__DATA__", json.dumps(refs, ensure_ascii=False).replace("</", "<\\/"))


def main(argv: list[str]) -> int:
    refs = load()
    errors = validate(refs)
    for e in errors:
        print(f"ERROR {e}")
    if errors:
        return 1
    if "--check" not in argv:
        (ROOT / "references.bib").write_text(to_bibtex(refs), encoding="utf-8")
        (ROOT / "docs").mkdir(exist_ok=True)
        (ROOT / "docs" / "index.html").write_text(build_page(refs), encoding="utf-8")
    complete = sum(r["status"] == "complete" for r in refs)
    print(f"{len(refs)} references, {complete} complete, {len(refs) - complete} incomplete")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
