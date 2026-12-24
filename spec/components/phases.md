# Components: phases of development

This page is the plan for the work: which versions of the program we make, in which order, and what is good enough in each. It holds no rules. The other pages describe the full version.

**A phase isn't a step.** The four steps in [overview.md](overview.md) are what the program does each time it runs. The phases are what we do to build it. From the prototype on, every version goes through all four steps: we
begin with a small program that goes the whole way, and then make it better.

**Where we are:** phase 1.

## The phases

| Phase | What we do | What is still acceptable | It is finished when |
|---|---|---|---|
| 1. Specification | describe the complete program, and check the description against the old scripts and real files | facts marked 'to check' that only the prototype can answer | d has read it and says that the building can begin |
| 2. Prototype | build a small version for a few modules that are as different as possible | it is started by hand, and many documents end as questions. Its results are only used for looking at | its results for these modules have been compared with the makers' files. The old scripts have been gone through once more, to see whether we forgot something they measure (d) |
| 3. Full version | extend it to all modules, all kinds of document and all results, and let it update itself | open questions, as long as they are in `questions.tsv`. The old scripts are still the ones in use | every result is as good as today's or better, and each difference from today's has been explained |
| 4. Switch | the main table and the website use the new results. The old scripts go. `CLAUDE.md` describes how it works now | nothing that works today may be missing | d has seen the differences and the new text of `CLAUDE.md`, and has said yes |
| 5. Improvements | one at a time, from 'The improvements we know of' | | there is no end |

- **There are no dates.** A phase begins when the one before it is finished.

**Why the prototype goes through all steps,** and we don't finish one step after another: whether the saved components are the right ones only shows when a result is made from them. If we found that out after extracting all documents, much of
the work would have to be done again.

## What each version can do

| Subject | Prototype | Full version | Improvements |
|---|---|---|---|
| Modules | a few | all | |
| Kinds of document | boards and BOMs | everything on [extraction.md](extraction.md) | other drawing programs |
| BOMs in PDFs and pictures | not used | the program can use transcripts | transcripts are made, module by module, where they help |
| Saved fields | the fields on [saved-components.md](saved-components.md) | also fields that the prototype shows to be missing | |
| Recorded decisions | only those needed for the few modules | everything that people and agents have decided so far is taken over, with its reason | |
| Results | THT/SMD answer and parts table | also generated BOMs and the assembly grade | |
| THT/SMD answer | everything on [results.md](results.md) | the same | perhaps from all documents together, see below |
| Updating | everything is done again each time | everything on [updating.md](updating.md) | |
| Differences between a module's documents | not compared | board and schematic, for the generated BOMs | all documents, and shown on the website |
| Logos | as the pages say | the same | d decides whether to count them |
| Known faults of GitHub issue 4 | no work of its own | those that the new rules avoid by themselves are gone | the others, one by one |

**Why these two results come first:** the THT/SMD answer is the most difficult judgement, so it tests the rules. The parts table shows every saved component, so it tests the extraction.

## The improvements we know of

**A better THT/SMD answer.** The first document that settles the answer isn't necessarily the most accurate. d's idea (2026-12-23) is to fit the components of all documents together into the most complete BOM possible, and to take the
answer from that. It is a calculation on the saved components, so the earlier versions don't have to prepare anything for it. These questions have to be answered first:

- Which document is right when they contradict each other, or when one is older than the others?
- How do we know that two documents mean the same component, when the references differ or are missing?
- Does a component that is only in the BOM count, such as a knob or a chip for a socket?

**All documents of a module compared.** A board, its schematic and its BOM describe the same module. A component that is in one and not in another is either a mistake in our extraction or a real difference between the maker's documents. Both are worth knowing.

The other improvements are in the last column of the table 'What each version can do'.

## The old scripts that go in phase 4

All in `data/`:

- *THT/SMD answer:* `components.sh`, `kicad_parts.py`, `eagle_parts.py`, `easyeda_parts.py`, `ibom_parts.py`, `bom_parts.py`, `gerber_nosmd.py`, `xl2tsv.py`, `html2tsv.py`, `zip_json.py`, `part_class.py`, `latest_files.py`, `board_backups.py`,
  `board_copies.py`, `rerun_rows.py`
- *Parts table:* `part_observations.py`
- *Generated BOMs:* `derive_bom.py`, `derive_board_bom.py`
- *Assembly grade:* `cpl_audit.py`, `cpl_check.py`, `cpl_shipped.py`

`panel_photos.py` and `design_licence_scan.py` also open board files, but for the size of the panel and the text of the licence. They stay.
