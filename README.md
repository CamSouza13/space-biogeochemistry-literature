# Space biogeochemistry literature map

A tagged bibliography of literature on closed ecological systems, bioregenerative life support, and the analysis methods used to study them.

Status: seed list of 26 references. Twenty-one have complete citations. Five are marked `incomplete`, each with a note saying what is missing. Every entry was confirmed against a web source on 2026-11-29. This is a starting point and does not cover the field.

## Files

| Path | Content |
|---|---|
| `references.json` | The source of record |
| `references.bib` | BibTeX, generated |
| `docs/index.html` | Searchable page, generated; self-contained |
| `tools/build.py` | Validates the JSON and regenerates the other two files |

## Entry fields

`id`, `type`, `authors`, `year`, `title`, `tags`, and `status` are required. `container`, `volume`, `issue`, `pages`, `publisher`, `doi`, `url`, and `isbn` are optional, but each entry needs at least one locating field. An entry with `status: incomplete` must carry a `note`.

Tags in use: `facility-experiment`, `review`, `reference-values`, `crops`, `microbiome`, `network-analysis`, `methods`, `biosphere-2`, `bios-3`, `lunar-palace`, `melissa`, `atmosphere`. The validator also accepts `ceef`, `modeling`, `waste-processing`, and `water`.

## Build

```
python tools/build.py
pytest
```

Standard library only. The tests fail if the generated files are out of date.

## Adding a reference

1. Confirm the citation against the publisher page or a library record.
2. Add the entry to `references.json`. Use `incomplete` and a note when any detail is unconfirmed.
3. Run `python tools/build.py` and `pytest`.

Do not add abstracts or quoted text.

## Coverage gaps

MELiSSA has one entry. There are no entries yet for CEEF, waste processing, or system modeling.

## License

MIT for the tools. Bibliographic facts are not subject to copyright.
