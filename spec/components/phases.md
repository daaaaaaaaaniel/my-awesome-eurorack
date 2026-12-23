# Components: phases of development

[overview.md](overview.md) explains the program and the words used here.

The program is built in phases, starting with a small piece. There is one specification, and this page says how far each version goes. Separate overviews for each phase would
repeat most of the text, and a correction in one would be missing in the others.

## The phases

| Phase | What is built | It is finished when |
|---|---|---|
| 1. Extraction | steps 1 and 2: find the documents, extract, save. First the boards (KiCad, Eagle, EasyEDA) of the 100 modules in `data/test-rows.tsv`, then the other kinds of document, then all modules | the two counts agree for every document or the difference is explained, and the examples pass |
| 2. Comparison | everything the old scripts record about a component is looked up in our list of saved fields, and their ways of finding it are compared with ours | each thing is saved, or left out with a reason |
| 3. Results | step 3, then the results, one at a time | each result is as good as today's or better. Where they differ, the maker's file shows which is right |
| 4. Updating | only what depends on a change is done again | changing one document, one rule and one script updates exactly what it should |
| 5. Switching | the old scripts go, and `CLAUDE.md` describes how it really works | d has seen the changes and agrees |

The old scripts stay in use until phase 5.

## What the first version leaves simple

| Subject | First version | Later |
|---|---|---|
| Transcripts of PDFs and pictures | the program can use them, but none are made | made module by module, where they help |
| Saved fields | the list in [saved-components.md](saved-components.md) | whatever the comparison in phase 2 shows is missing |
| Logos | saved like everything else, and left out of the results | d decides how to count them, after a look at what the old scripts do |
| THT/SMD answer | the first kind of document that settles it | perhaps from all documents together, see below |
| Differences between documents | only what a generated BOM needs to know: do board and schematic agree? | all documents of a module compared, and the differences shown on the website |
| GitHub issue 4 (known faults) | no work of its own. Where a rule in this specification avoids such a fault by itself, that is a gain | the remaining faults, one by one |

## A better THT/SMD answer

The first document that settles the answer isn't necessarily the most accurate. d's idea (2026-12-23) is to fit the components of all documents together into the most complete
BOM possible, and to take the answer from that. It is a calculation on the saved components, so the first version doesn't have to prepare anything for it.
These questions have to be answered first:

- Which document is right when they contradict each other, or when one is older than the others?
- How do we know that two documents mean the same component, when the references differ or are missing?
- Does a component that is only in the BOM count, such as a knob or a chip for a socket?

## What replaces what

Phase 2 compares the new program with these old scripts, all in `data/`. They go in phase 5:

- *THT/SMD answer:* `components.sh`, `kicad_parts.py`, `eagle_parts.py`, `easyeda_parts.py`, `ibom_parts.py`, `bom_parts.py`, `gerber_nosmd.py`, `xl2tsv.py`, `html2tsv.py`, `zip_json.py`,
  `part_class.py`, `latest_files.py`, `board_backups.py`, `board_copies.py`, `rerun_rows.py`
- *Parts table:* `part_observations.py`
- *Generated BOMs:* `derive_bom.py`, `derive_board_bom.py`
- *Assembly grade:* `cpl_audit.py`, `cpl_check.py`, `cpl_shipped.py`

What people and agents have decided so far is taken over as recorded decisions, with its reason. Where it is kept today is to check.

`panel_photos.py` and `design_licence_scan.py` also open board files, but for the panel's size and the licence text. They stay.
