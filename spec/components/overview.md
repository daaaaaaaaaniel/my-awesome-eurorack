# Components: overview of the specification

**Status, 2026-12-23:** draft for d to read. Nothing has been built. The scripts in `data/` that do this work today stay in use until d agrees to switch.

This specification describes a program that saves which components each module's files name, and the results that are worked out from that.
It comes from GitHub issue 31. This page is the overview. Each part of the program gets its own page, listed at the end.

**The goal of the specification:** a new agent can rebuild the program from these pages alone and get the same results.

## Why

Today several scripts open the same files, each with its own code for finding the components. A mistake corrected in one script stays in the others,
their results drift apart, and which ones are up to date depends on what an agent was asked to do. The new program opens each file once, saves the
components it names, and works out everything else from what is saved.

## Words used here

| Word | Meaning |
|---|---|
| **document** | a file made by the module's maker that names components, or shows how they are soldered: a board, schematic, BOM, placement file or gerbers |
| **component** | one thing a document lists, with its reference (R11), value (470R) and footprint (the shape it is soldered to) |
| **extraction** | the step in which our program opens a document and saves its components. It is a script; no person or agent reads or interprets anything |
| **saved components** | what the extraction saved, kept apart for each document |
| **result** | one of the four things below that are worked out from the saved components |

The four results. They are separate, and each can be updated without the others:

1. the **THT/SMD answer** of a module (THT, SMD, both or blank)
2. the **parts table**: what every document of a module says about its components
3. the **generated BOMs**, for modules whose maker publishes none
4. the **assembly grade**: whether a factory could solder the module's SMD components from the files

## How it works

1. **Find the documents.** The program lists the files in a module's folder that can name components. An automatic backup is left out when the current file is there.
2. **Extract.** It opens each document once and saves every component in it, including the things a later step may ignore, such as holes and logos.
   It doesn't judge anything here.
3. **Decide which documents count.** A module can have older versions, copies, or a neighbour's board in its folder. Rules decide which documents count,
   and choices made by hand come before the rules. The reason is saved for each document.
4. **Work out the results.** Each result has its own page with its rules. No result opens a maker's file.

Steps 1 and 2 depend only on the files, and steps 3 and 4 only on our rules. So a changed rule never makes the program open the files again.

## What is saved

**For each document:** the repo, path and commit it comes from, a fingerprint of its contents, what kind of document it is, the fingerprint of the script that
extracted it, how many components it holds, and whether something went wrong.

**For each component, as the document writes it:**

- its reference, value and footprint
- its solder pads, counted by kind: flat, drilled with copper, drilled without copper
- the side of the board it is on
- its marks, such as 'do not fit' or 'not in the BOM'
- whether it is linked to the schematic
- every other field the designer filled in, such as a part number or supplier
- the quantity, when a BOM gives a number instead of references

This list is provisional (d, 2026-12-23: 'a good place to begin for a prototype'). Before an old script is replaced, everything it measures is compared with this list.

- **Nothing is merged or corrected.** Two documents that disagree are both saved as they are.
- **A blank means that the document doesn't say.** It never means zero, and never that something went wrong; that is saved with the document.
- **Gerbers name no components.** For them, the program saves facts about pads and drilled holes.

### Example: Performance VCO (p222)

The board file and the BOM disagree about R11, and the two chips U1 and U2 are swapped. Both stay as they are:

| Document | Reference | Value | Footprint | Pads |
|---|---|---|---|---|
| `LMNC VCO - v1.2.brd` | R11 | 470R | rcl:0207/10 | 2 drilled |
| `LMNC VCO - v1.2.brd` | U1 | TL072CP | TL072CP:DIP254P762X508-8 | 8 drilled |
| `LMNC VCO - v1.2.brd` | U2 | TL074CN | TL074CN:DIP254P762X508-14 | 14 drilled |
| `Performance VCO BOM.xlsx` | R11 | 470K | | |
| `Performance VCO BOM.xlsx` | U1 | TL074 | | |
| `Performance VCO BOM.xlsx` | U2 | TL072 | | |

### Differences between documents come later

The first version doesn't calculate them. The saved components already hold what is needed (reference, value and source), so it can be added
without opening a file again. Extraction comes first because every comparison depends on it being right.

## Which documents each result uses

| Result | Documents |
|---|---|
| THT/SMD answer | the first of these that settles it: KiCad board, EasyEDA, Eagle board, interactive BOM, BOM, gerbers |
| Parts table | all documents that name components; older versions and copies are marked |
| Generated BOMs | KiCad: the schematic, checked against the board. Eagle and EasyEDA: the board, checked against the schematic |
| Assembly grade | the KiCad boards that count, and the maker's own placement files with their BOMs |

The order for the THT/SMD answer and the exceptions are the ones in `CLAUDE.md` today. They move to the page about that result.

## What is updated, and when

**Only what depends on the change is updated.** Each result remembers which documents and which rules it was worked out from. When one of those has changed, that
result is worked out again; the others are left alone.

| What changed | Extracted again | Worked out again |
|---|---|---|
| The maker corrects a BOM | that BOM | the parts table; the THT/SMD answer or the assembly grade only if it uses that BOM |
| The maker corrects a KiCad schematic | that schematic | the parts table and the generated BOM |
| The maker changes a board | that board | every result that uses the board |
| We change the rules for THT/SMD | nothing | the THT/SMD answers |
| We change the script that extracts Eagle boards | all Eagle boards | the results of modules whose saved components came out different |
| A new module | its documents | its results |

**Example:** the maker of Performance VCO corrects R11 in the BOM. That module's THT/SMD answer comes from the board, so it isn't touched, and neither the board nor any
schematic is opened. Only the BOM is extracted again, and its lines in the parts table are replaced.

- **How a change is noticed:** by the fingerprints of the documents and of our own scripts. Nobody has to raise a version number. A maker's new commit
  usually changes a few files; the others keep their fingerprint and aren't opened.
- **What starts it:** building the table (`data/generate.py`) first checks for changes. An agent doesn't have to remember it. The program doesn't watch GitHub: it uses
  the commit recorded in `data/inventory.tsv`.

## When a THT/SMD answer would change

The new answer is saved as **provisional**, beside the current one. The table and the website keep the current answer until the difference has been explained:

1. The program lists the module, both answers and what caused the difference.
2. An agent opens the maker's document and finds out which answer is right under the rules. If the rules don't settle it, the question goes to d.
3. The outcome is recorded with its reason. **An improvement:** the new answer replaces the old one. **A mistake:** the old answer stays, the script is corrected, and
   the case becomes a test.

When the two answers are the same, there is nothing to investigate. Answers given by hand are compared in the same way and are never replaced by the program.

## When something is missing or wrong

| What happens | What the program does |
|---|---|
| A document can't be fetched or opened | names it, keeps what was saved before, and never treats it as empty |
| A document opens but holds no components | saves that as a fact, with the document |
| A BOM gives no references | saves its lines with their quantities |
| Two documents contradict each other | saves both; each result uses the document its rule names |
| No document settles a result | leaves the result blank; it never guesses |
| The file is addressed to AI agents | never opens it |

## How we notice a mistake in the extraction

All results depend on the same extraction, so a component it misses would be missing everywhere. Therefore the program counts the components a second time, in a
much simpler way, and compares the two numbers. In a KiCad board file, for example, every component begins with `(footprint` or `(module`. The second count only
counts those words.

**Example, `usb-power.kicad_pcb` (bread-modular/big-modular):** the word is there 118 times, but today's code for the parts table finds 116 components. The two it skips are
mounting holes that have no footprint name. Here that does no harm, but without the second count nobody would know that anything was skipped.

In a sample on 2026-12-23, the two numbers were the same on all 555 Eagle boards and on 210 of 231 KiCad boards. In the three boards that were looked at, the
skipped ones had no footprint name. The new program saves those too.

## Keeping the specification and the code together

- The page of a part is finished before the code of that part is written. When the behavior has to change, the page changes first.
- If the code does something that these pages don't say, that is a mistake.
- Each page has tables with real examples. A test reads the examples from the page itself and tries them on the code.

## Order of the work

1. **First version:** find the documents, extract and save. Start with the board files (KiCad, Eagle, EasyEDA) of the 100 modules in `data/test-rows.tsv`, then the other kinds
   of document, then all modules. The rules stay as they are; the known faults in GitHub issue 4 are not part of it.
2. **Compare with the old scripts.** For every old script that is to be replaced: is everything it measures saved, and is each useful way of measuring it kept or
   left out on purpose? Differences are looked up in the maker's file.
3. **The results,** one at a time, each compared with today's.
4. **Updating** only what changed.
5. **Switching over,** when d agrees: the old scripts go, and `CLAUDE.md` describes how it really works. d sees that change before anything is pushed.

The old scripts to compare with in step 2, all in `data/`:

- *THT/SMD answer:* `components.sh`, `kicad_parts.py`, `eagle_parts.py`, `easyeda_parts.py`, `ibom_parts.py`, `bom_parts.py`, `gerber_nosmd.py`, `xl2tsv.py`, `html2tsv.py`, `zip_json.py`,
  `part_class.py`, `latest_files.py`, `board_backups.py`, `board_copies.py`, `rerun_rows.py`
- *Parts table:* `part_observations.py`
- *Generated BOMs:* `derive_bom.py`, `derive_board_bom.py`
- *Assembly grade:* `cpl_audit.py`, `cpl_check.py`, `cpl_shipped.py`

`panel_photos.py` and `design_licence_scan.py` also open board files, but for the panel's size and the licence text. They stay.

## To be decided later

- **Logos.** The first version saves them like everything else. Today's scripts leave them out by looking for 'logo' in the footprint's name. The exception is a BOM
  generated from a KiCad schematic, where the script doesn't look for it. After the first version, this is checked again and d decides how to count them.
- **Differences between documents:** who builds it, and how the website shows it.
- **Issue 4:** which of its faults to correct, once the new program gives the same or better answers.

## The pages of this specification

| Page | Covers | Status |
|---|---|---|
| Overview | this page | draft |
| 1. Finding the documents | which files are documents; backups, zips, files outside the module's folder | not written |
| 2. Extraction | one section for each kind of document | not written |
| 3. Saved components | every field, what it means, what a blank means; where it is saved | not written |
| 4. Which documents count | versions, copies, shared folders, choices by hand; which components are parts, panel hardware or neither | not written |
| 5. The results | one section for each of the four | not written |
| 6. Updating | fingerprints, what starts an update, provisional answers | not written |
| 7. Tests and comparison | the examples, the second count, the list of what the old scripts measure | not written |
| 8. Which file does what | the scripts and tables of the new program | not written |

Pages 1 and 3, and the section on boards of page 2, come first, because the first version needs them.
