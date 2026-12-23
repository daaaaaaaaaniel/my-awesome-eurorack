# Which file does what

The words are explained in [overview.md](overview.md). None of the scripts and tables in sections 2 to 4 exists yet.

## 1. What must be true

1. For every question there is one place that answers it. Two scripts never decide the same thing.
2. What a person or an agent writes and what the program writes are in different files. So the program can never overwrite a decision, and nobody corrects a result by hand.
3. Somebody who looks for a rule finds it on a page, not in a script.

## 2. The scripts

All in `data/components/`, in Python, as the rest of the project.

| Script | Does | Page |
|---|---|---|
| `update.py` | runs everything that is due; the only one that is started by hand | [updating.md](updating.md) |
| `words.py` | cuts names into pieces and compares them with lists | [documents.md](documents.md) |
| `documents.py` | finds a module's documents, opens archives | [documents.md](documents.md) |
| `boards.py`, `schematics.py`, `ibom.py`, `bom.py`, `gerbers.py` | each extracts one kind of document; `bom.py` also placement files and transcripts | [extraction.md](extraction.md) |
| `second_count.py` | the second count. It uses none of the scripts above it | [extraction.md](extraction.md) |
| `saved.py` | reads and writes the saved components | [saved-components.md](saved-components.md) |
| `values.py` | says whether two values are the same | [counting.md](counting.md) |
| `kinds.py` | says what kind of thing a component is | [counting.md](counting.md) |
| `counting.py` | decides which documents count | [counting.md](counting.md) |
| `results.py` | works out the results | [results.md](results.md) |
| `examples.py` | connects the examples in these pages with the scripts | [tests.md](tests.md) |

`update.py` does each repo in a process of its own, two at the same time unless told otherwise (`--jobs=4`). So an error in one repo can't harm another, and nothing remembered from one module reaches the next. Other options: `--ids=p1,p2`, `--repo=owner/name`, `--check`, `--download`.

## 3. The tables

| Table | Written by | Holds |
|---|---|---|
| `data/components/documents.tsv` | the program | every document |
| `data/components/saved/<owner>_<repo>.tsv` | the program | the saved components |
| `data/components/counting.tsv` | the program | which documents count, and why |
| `data/components/made.tsv` | the program | what everything was made from |
| `data/components/questions.tsv` | the program | what waits for a decision |
| `data/components/provisional.tsv` | the program; the outcome by a person or an agent | THT/SMD answers that would change |
| `data/components/decisions/*.tsv` | a person or an agent | the recorded decisions |
| `data/components/transcripts/*.tsv` | an agent | BOMs copied from PDFs and pictures |
| `spec/components/lists/*.tsv` | a person or an agent | the word lists |

The results go where the rest of the project looks for them: `data/modules.tsv` (THT/SMD answer), `data/part-observations.tsv` (parts table), `data/derived-boms/` and `data/bom-links.tsv` (generated BOMs), `data/cpl-rows.tsv`, `data/cpl-audit.tsv` and `data/cpl-shipped.tsv` (assembly grade).

## 4. The recorded decisions

One table for each kind of decision, in `data/components/decisions/`. All end with `reason`, `by` and `date`. A line without a reason is refused.

| Table | Columns before those three | Says |
|---|---|---|
| `documents.tsv` | `module`, `repo`, `path`, `decision`: `counts` or `doesn't count` | which documents count |
| `contents.tsv` | `repo`, `path`, `fingerprint`, `what`, `answer`. `what` is `encoding`, `heading row`, `column` or `is a` | how to understand a document |
| `kinds.tsv` | `field`, `text`, `kind` | what kind of thing a component is, by its footprint, value or part number |
| `answers.tsv` | `module`, `answer`, `rests on` | a THT/SMD answer |
| `transcripts.tsv` | `repo`, `path`, `fingerprint`, `page`, `lines` | where a transcript comes from |

**Examples (invented):**

| Table | Line | Reason |
|---|---|---|
| `documents.tsv` | p9001, somebody/filter, `test/filter-big.kicad_pcb`, doesn't count | the README calls it an experiment |
| `contents.tsv` | somebody/filter, `bom.csv`, (fingerprint), column, `Where = reference` | its cells hold R1, R2 and C4 |
| `kinds.tsv` | footprint, `parts:KX-7`, panel hardware | it is a slide switch, says the maker's datasheet link |
| `answers.tsv` | p9002, THT, rests on `build guide.pdf` | the photos show only parts with wires |

When two lines contradict each other, the program stops and names both.

## 5. What the program takes from the rest of the project

| From | What it needs (to check that it gives this) |
|---|---|
| `data/modules.tsv` | which modules there are, with repo and folder |
| `data/inventory.tsv` | the commit each repo is pinned to |
| `data/repofile.py` | the files of a repo at a commit, with their fingerprints; the bytes of a file; no file that is addressed to AI agents |
| `data/sheets.py` | the cells of a spreadsheet, and an error when it can't be opened |

If one of them behaves differently one day, this program is affected.
