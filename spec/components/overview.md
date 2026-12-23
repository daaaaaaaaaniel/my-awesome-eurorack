# Components: overview of the specification

**Status, 2026-12-23:** second draft, for d to read. Nothing has been built. The scripts in `data/` that do this work today stay in use until d agrees to switch.

This specification describes a program that saves which components each module's files name, and the results that are worked out from that.
It comes from GitHub issue 31. This file is the overview. What the first version does, and what comes later, is in [phases.md](phases.md).

**The goal of the specification:** a new agent can rebuild the program from it alone and get the same results.

## Why

Today several scripts open the same files, each with its own code for finding the components. A mistake corrected in one script stays in the others,
their results drift apart, and which ones are up to date depends on what an agent was asked to do. The new program opens each file once, saves the
components it names, and works out everything else from what is saved.

## Words used here

| Word | Meaning |
|---|---|
| **component** | one thing a document lists, with its reference (R11), value (470R) and footprint, the shape it is soldered to (0603) |
| **document** | a file made by the module's maker that names components or shows how they are soldered. The kinds are in the next table |
| **extraction** | the step in which our program opens a document and saves its components. It is a script; no person or agent interprets anything |
| **saved components** | what the extraction saved, kept apart for each document |
| **result** | something worked out from the saved components: the THT/SMD answer, the parts table, a generated BOM or the assembly grade |
| **exception** | a line in a small table in which a person or an agent has recorded, with the reason, that a rule chooses wrong for one module |
| **page** | one file of this specification, such as this one. The list is at the end |

**Kinds of document,** with real files. Paths start at the top of the maker's repo:

| Kind | Example |
|---|---|
| board | `v1.0/KiCAD/Passive LPG 1U/Passive LPG 1U.kicad_pcb` (KiCad, p205), `LMNC VCO - v1.2.brd` (Eagle, p222) |
| schematic | `v1.0/KiCAD/Passive LPG 1U/Passive LPG 1U.kicad_sch` and `v1.0/Schematics/Passive LPG 1U_schematics_v1.0.pdf` (p205) |
| BOM | `Performance VCO BOM.xlsx` (p222), `v1.0/Gerber_for_JLCPCB/Main/bom.csv` (p205) |
| interactive BOM | `KiCad_Project/bom/mHz_oscillator.html` (p226) |
| placement file: where a machine puts each component | `v1.0/Gerber_for_JLCPCB/Main/positions.csv` (p205) |
| gerbers: the drawings a factory makes the bare board from | `v1.0/Gerber_for_JLCPCB/Main/Passive_LPG_1U_main.zip` (p205) |

A KiCad project file (`.kicad_pro`) holds only settings and names no components, so it isn't a document here.

**The results.** They are separate, and each can be updated without the others:

- **THT/SMD answer:** THT, SMD, both or blank, one for each module.
- **Parts table:** the saved components of every module in one table, from all its documents: boards, schematics and the BOMs the maker published.
- **Generated BOM:** a BOM that we make from a module's board or schematic, because its maker published none. A BOM the maker published is never called that.
- **Assembly grade:** whether a factory could solder the module's SMD components from the files.

## How it works

1. **Find the documents.** The program lists the files that belong to a module and can name components. An automatic backup is left out when the current file is there.
2. **Extract.** It opens each document once and saves every component in it, including things a later step may ignore, such as holes and logos.
   It records only what it finds, in one standard form, and calculates nothing from it.
3. **Decide which documents count.** A folder can hold older versions, copies, or another module's board. Rules decide which documents count for the module, and the reason
   is saved. Where a rule chooses wrong, an exception takes its place.
4. **Work out the results,** each by its own rules. No result opens a maker's file.

**Example of an exception:** the folder of Utils & Output (p540) holds seven boards. The rules would choose an experimental version, because it is the largest. The maker's README
names the two that belong to the module, so those two are recorded as an exception, with the README as the reason.

Steps 1 and 2 depend only on the files, steps 3 and 4 only on our rules. So a changed rule never makes the program open the files again.

### The program a file was made with doesn't matter after step 2

KiCad, Eagle and EasyEDA files are written differently, so each needs its own extraction. After that, a board is a board and a schematic is a schematic: the same rules apply
to all three (d, 2026-12-23). Something that only one of them can record is saved when it is there, and blank for the others. A rule that treats them differently needs
a reason, written beside the rule. There is none at the moment.

## What is saved

**For each document:**

- the repo, path and commit it comes from
- what kind of document it is
- a fingerprint of its contents, and one of the script that extracted it (a short code that changes when the contents change)
- whether something went wrong
- **its components,** and how many there are

**For each of those components, as the document writes it:**

- its reference, value and footprint
- its solder pads, counted by kind: flat, drilled with copper, drilled without copper
- the side of the board it is on
- its marks, such as 'do not fit' or 'not in the BOM'
- whether it is linked to the schematic
- every other field the designer filled in, such as a part number or supplier
- the quantity, when a BOM gives a number instead of references

**This list may not be complete.** Today's scripts may record things about a component that aren't in it. Before a script is replaced, everything it records is looked up here,
and what is missing is added, or left out with a reason.

- **Nothing is merged or corrected.** Two documents that disagree are both saved as they are.
- **A blank means that the document doesn't say.** It never means zero, and never that something went wrong; that is saved with the document.
- **Gerbers name no components.** For them, the program saves facts about pads and drilled holes.

### Example: Performance VCO (p222)

The board and the BOM disagree about R11, and the two chips U1 and U2 are swapped. Both stay as they are:

| Document | Reference | Value | Footprint | Pads |
|---|---|---|---|---|
| `LMNC VCO - v1.2.brd` | R11 | 470R | rcl:0207/10 | 2 drilled |
| `LMNC VCO - v1.2.brd` | U1 | TL072CP | TL072CP:DIP254P762X508-8 | 8 drilled |
| `LMNC VCO - v1.2.brd` | U2 | TL074CN | TL074CN:DIP254P762X508-14 | 14 drilled |
| `Performance VCO BOM.xlsx` | R11 | 470K | | |
| `Performance VCO BOM.xlsx` | U1 | TL074 | | |
| `Performance VCO BOM.xlsx` | U2 | TL072 | | |

Comparing documents, for example a BOM with a board, is a calculation on the saved components. It is postponed until the extraction works, and needs no
file to be opened again.

## Which documents each result uses

Only documents that count for the module (step 3) are used, except in the parts table, which shows them all.

| Result | Documents |
|---|---|
| THT/SMD answer | one kind of document, the first in this order that settles it: board, interactive BOM, BOM, a schematic that gives the footprint of every component, gerbers |
| Parts table | all documents that name components; older versions and copies are marked |
| Generated BOM | the board, because it shows what is soldered. Where board and schematic agree, the fields that only the schematic has are added, such as part numbers. Where they disagree, two BOMs are made, one from each, with a warning. Without a board: the schematic |
| Assembly grade | the boards, and the files meant for a factory: gerbers, placement files and the BOMs that go with them |

- **THT/SMD answer:** the first document that settles it isn't necessarily the best one (d, 2026-12-23). The first version keeps this simple order. A better way is in
  [phases.md](phases.md).
- **Assembly grade:** files for a factory are often together in a folder named after their purpose, such as `production/`, `jlcpcb/` or `Gerber_for_JLCPCB/`. The name of a folder helps to find
  them and to see which belong together. What a file is, is decided by its contents.

## What is updated, and when

**The rule: when a document changes, the results that use it are worked out again. Nothing else is.** The same goes for a change in our own scripts and rules: only what depends
on them is done again.

These examples explain the rule and add nothing to it:

| What changed | Extracted again | Worked out again |
|---|---|---|
| The maker corrects a BOM | that BOM | the parts table; the THT/SMD answer or the assembly grade only if it uses that BOM |
| The maker corrects a schematic | that schematic | the parts table, and the generated BOM if there is one |
| We change the rules for THT/SMD | nothing | the THT/SMD answers |
| We change the script that extracts Eagle boards | all Eagle boards | the results of modules whose saved components came out different |

- **How a change is noticed:** by the fingerprints. Nobody has to raise a version number. A maker's new commit usually changes a few files; the others keep their
  fingerprint and aren't opened.
- **What starts it:** building the table (`data/generate.py`) first checks for changes. An agent doesn't have to remember it. The program doesn't watch GitHub: it uses
  the commit recorded in `data/inventory.tsv`.

## When a THT/SMD answer would change

The new answer is **provisional** until the difference has been explained. Until then the program keeps both answers, and the table and the website show the current one:

1. The program lists the module, both answers and what caused the difference.
2. An agent opens the maker's document and finds out which answer is right under the rules. If the rules don't settle it, the question goes to d.
3. The outcome is recorded with its reason. **An improvement:** the new answer replaces the old one. **A mistake:** the old answer stays, the script is corrected, and
   the case becomes a test.

When the two answers are the same, there is nothing to investigate.

For some modules, a person or an agent has given the answer after looking at something the program can't extract. For Vortex Generator (p28) it is a BOM in a PDF. The
program's answer is compared with theirs in the same way, but never replaces it.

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
- The pages describe the version that is being built. Plans for later are only in [phases.md](phases.md), so that nobody takes a plan for a rule.
- If the code does something that these pages don't say, that is a mistake.
- Each page has tables with real examples. A test reads the examples from the page itself and tries them on the code.

## The pages of this specification

All in `spec/components/`.

| Page | Covers | Status |
|---|---|---|
| `overview.md` | this file | second draft |
| [`phases.md`](phases.md) | what the first version does, what comes later, and the order of the work | draft |
| `documents.md` | how the documents of a module are found; backups, zips, files outside the module's folder | not written |
| `extraction.md` | one section for each kind of document | not written |
| `saved-components.md` | every field, what it means, what a blank means; where it is saved | not written |
| `counting.md` | which documents count: versions, copies, shared folders, exceptions; which components are soldered parts, panel hardware or neither | not written |
| `results.md` | one section for each result | not written |
| `updating.md` | fingerprints, what starts an update, provisional answers and where they are kept | not written |
| `tests.md` | the examples, the second count, and the list of what the old scripts record | not written |
| `files.md` | which script and which table does what | not written |
