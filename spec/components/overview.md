# Components: overview of the specification

This specification describes a program that saves which components each module's files name, and works out results from that. It comes from GitHub issue 31. **Its goal:** a new agent can rebuild the
program from these pages alone and get the same results.

This page explains the words and the structure. It holds no rules, and where it seems to contradict another page, the other page is right. Where the work stands is in [phases.md](phases.md).

## What the program is for

- **Every file is opened once.** What it says is saved, and everything else is worked out from that.
- **Every result rests on the same saved components,** so two results can't disagree about what a file says.
- **Every result is up to date,** whatever an agent was asked to do.
- **Nothing is guessed.** What can't be told from a file is a question that somebody answers, and the answer is recorded.

## Words used on all pages

| Word | Meaning |
|---|---|
| **component** | one thing that a document lists, with its reference (R11), value (470R) and footprint, the shape it is soldered to (0603) |
| **document** | a file by the module's maker that names components or shows how they are soldered |
| **extraction** | the step in which a script opens a document and saves its components |
| **saved components** | what the extraction saved, kept apart for each document |
| **question** | something the scripts can't tell. Every open question is in `data/components/questions.tsv`; the program never guesses an answer |
| **recorded decision** | the answer of a person or an agent to such a question, written down with its reason. The scripts follow it |
| **transcript** | a BOM that an agent copied word for word from a PDF or a picture, because no script can open it usefully |
| **to count** | a document counts for a module when the module's results may be based on it. An older version of a board, for example, doesn't count |
| **result** | one of these four: the **THT/SMD answer** (THT, SMD, both or blank); the **parts table** (the saved components of all modules together); a **generated BOM** (made by us, because the maker published none that we can use); the **assembly grade** (could a factory solder the module from the maker's files?) |
| **word list** | a file in `spec/components/lists/` that says what words in names mean. The pages always call a word list by its file name |
| **report** | what the program prints at the end of a run |
| **fingerprint** | a short code calculated from a file's contents. When the contents change, the code changes |

**The kinds of document,** with real files:

| Kind | Example |
|---|---|
| board | `LMNC VCO - v1.2.brd` (p222) |
| schematic | `v1.0/KiCAD/Passive LPG 1U/Passive LPG 1U.kicad_sch` (p205) |
| interactive BOM: a web page with the board and its BOM | `KiCad_Project/bom/mHz_oscillator.html` (p226) |
| BOM | `Performance VCO BOM.xlsx` (p222), `Rev 2.023 BOM and Build.pdf` (p28) |
| placement file: where a machine puts each component | `v1.0/Gerber_for_JLCPCB/Main/positions.csv` (p205) |
| gerbers: the drawings a factory makes the bare board from | `v1.0/Gerber_for_JLCPCB/Main/Passive_LPG_1U_main.zip` (p205) |

## The four steps, and where each is described

| Step | What happens | Page | Scripts, in `data/components/` |
|---|---|---|---|
| 1. Find the documents | the program decides which files of a module are opened | [documents.md](documents.md) | `documents.py` |
| 2. Extract | each is opened once, and what it says is saved in one standard form | [extraction.md](extraction.md), [saved-components.md](saved-components.md) | `extraction.py`, `boards.py`, `schematics.py`, `ibom.py`, `bom.py`, `gerbers.py`, `second_count.py`, `saved.py` |
| 3. Decide which documents count | versions, copies and different boards are told apart by comparing their components. Each component gets a kind, such as 'panel hardware' | [counting.md](counting.md) | `counting.py`, `kinds.py` |
| 4. Work out the results | each by its own rules | [results.md](results.md) | `results.py`, `answer.py`, `parts_table.py`, `generated_boms.py`, `grade.py` |

| Used by all steps | Page | Scripts |
|---|---|---|
| comparing names and values, word lists, recorded decisions | [shared-rules.md](shared-rules.md) | `words.py`, `values.py`, `decisions.py` |
| when something is done again, and what happens when it fails | [updating.md](updating.md) | `update.py` |
| how we find mistakes in these pages and in the program | [tests.md](tests.md) | `examples.py`, and `spec/components/spec_test.py` |
| the plan for the work. It holds no rules | [phases.md](phases.md) | none |

**Why documents are sorted out both before and after they are opened:** for some files it is certain without opening them that they say nothing new. Other choices need the contents: whether `v2` is a new version of
`v1` or a different circuit can only be told by comparing their components.

**Why the program a board was drawn with doesn't matter after step 2:** KiCad, Eagle and EasyEDA files are written differently, so each needs its own extraction. After that, a board is a board (d, 2026-12-23). A rule that still
treats them differently has to say why.

## How these pages are written, and changed

The pages hold three kinds of information:

- **Rules** say what the program does. Only these are carried out.
- **Reasons** say why a rule is as it is. They stand beside it, in a column 'Why' or after the word 'Why', so that they are changed or removed together with it. 'd' with a date means that d, the project's owner, decided it.
- **Examples** show what a rule does. They add nothing to it. When an example and its rule disagree, the rule is right, and the example is corrected. 'Such as' and 'for example' in a sentence begin an example too. '(invented)' means that it isn't from a real document.

A changed rule should always lead to one place in the code, and no change should make two rules contradict each other (d, 2026-12-23). So:

1. **Each rule stands in one place.** Other pages link to it and don't repeat it.
2. **Below the heading of a rule stands 'Code:'** with the function that carries it out. One rule, one function.
3. **A table whose first column begins with 'When' is a choice.** The first row that applies decides. The last row is always 'anything else', so there is no case without an answer.
4. **Names are defined once,** in a table under a heading 'Names:'. Word lists and other tables use only those names.
5. **Exact names are used** (d, 2026-12-23): the name of the file, field, function or table that is meant, not 'the list', 'the other one' or 'it'. Each row of a choice names what it is about.
6. **The page is changed first,** then the code. Code that does something these pages don't say is a mistake.

How mistakes in the pages are found is in [tests.md](tests.md).
