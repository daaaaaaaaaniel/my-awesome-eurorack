# Component program: specification of the alpha

**This page describes the alpha,** the first version of the program. Its rules are a first version too, and some of them are still wrong. Building the alpha shows which ones. Then this page is corrected, and the beta is built from the corrected page. [phases.md](phases.md) describes the versions and has a list of 'Known shortcomings'.

# Overview

The program works with local repos: our copies of the files from the makers' repos. For each local repo, the program first reads all the documents, and then works out the results for each module. There are four results: the parts table, the THT/SMD answer, the generated BOMs and the assembly grade.

## What is made from what

```
documents → saved components → parts table → THT/SMD answer
                                           → generated BOMs
                                           → assembly grade
```

Each step reads only what earlier steps saved, never a later result.

| What is saved | Made from | Not affected by |
|---|---|---|
| **Saved components:** one line for each component of each document | the documents and the word lists | which module a document belongs to |
| **Parts table:** the components of all modules, and what each one is | the saved components, the list of each module's folder or files, and the word lists | components that were only moved on the board |
| **THT/SMD answer, generated BOMs, assembly grade** | the parts table, plus what the gerbers show and which files couldn't be opened | each other |

When something changes, only what is made from it is made again. One local repo never affects another.

## The four steps

| Step | For each | What happens | Script |
|---|---|---|---|
| 1. Find | local repo | find its documents | `find.py` |
| 2. Extract | document | read it and save its components | `extract.py` |
| 3. Build the parts table | module | bring together the components of its documents, and say what each one is | `parts_table.py` |
| 4. Work out | module | make the other three results from the parts table | `results.py` |

- **Several local repos are worked on at a time.** An error in one doesn't affect the others, and that one keeps its earlier results. After an interruption, the finished ones stay finished.
- **A document is read once for all modules that use it,** and only again when it changes.

The three results of step 4:

- **THT/SMD answer:** `THT`, `SMD`, `both` or blank, for each module.
- **Generated BOM:** a BOM made by us, when the maker published none that the program can use.
- **Assembly grade:** could a factory solder the module's SMD components from the maker's documents?

Files that this page names without a folder are in `data/components/`. Everything that the program saves is kept in our repo, so that every computer has it, also components saved from an older version of a document (d, 2026-12-23).

## Three rules for everything

1. **Save what the document says.** What is saved isn't changed, and what the document doesn't say stays blank. That doesn't mean that everything is saved: step 2 names the fields.
2. **Don't guess.** When the documents don't settle a result, it stays blank, and the reason is saved with it. The program never waits for anybody.
3. **Do again only what changed.**

## The documents that the program uses

Documents always come from makers. What the program makes is never called a document, but by its name, such as the parts table.

| Document | Endings | What it is used for |
|---|---|---|
| Board | `.kicad_pcb` (KiCad), `.brd` (Eagle), `.json` (EasyEDA) | all four results |
| Interactive BOM (iBOM) | `.html`, made by KiCad's iBOM plug-in | parts table, THT/SMD answer |
| BOM | `.csv`, `.tsv`, `.xlsx`, `.xls`, `.ods`, `.txt`, `.md`, `.html` | parts table, THT/SMD answer, assembly grade |
| BOM in a PDF | `.pdf` that contains text | the same as any other BOM |
| Schematic | `.kicad_sch` and `.sch` (KiCad), `.sch` (Eagle), `.json` (EasyEDA) | parts table, THT/SMD answer, generated BOM |
| Placement file | `.csv`, `.pos`, `.txt`, `.xlsx`, `.xls` | parts table, assembly grade |
| Gerbers | `.gbr`, `.gtl`, `.drl` and similar | THT/SMD answer |
| Board or schematic from another program | Altium, DipTrace, Fritzing and others | not yet used |

Pictures and all other PDFs aren't used, even when they show a schematic or a BOM.

## Words used on this page

| Word | Meaning |
|---|---|
| local repo | our copies of the files from one maker's repo |
| document | source material from the maker that names components or shows how they are soldered. Mostly one file. The sheets of one schematic are one document, and so are the gerbers in one folder or one `.zip` |
| module | one thing that somebody builds. Its documents are in a folder of a local repo, or are named one by one |
| component | one thing that a document lists or draws for a module, such as a resistor or a jack. Things that are only drawn like one, such as a hole, are sorted out in step 3 |
| reference, value | the component's name in the document (`R11`), and what it is (`470R`) |
| package | the shape of the component itself, such as `0805` or `DIP-8` |
| footprint | the shape on the board that the component is soldered to. It is usually named after the package |
| flat pad, drilled pad | the metal spot where a component is soldered: on the surface of the board, or around a hole |
| `chip`, `transistor`, `panel hardware`, `accessory`, `other` | kinds of components. The table in step 3 says what each one is |
| placement file | a document that says where each component sits on the board, for a machine that places them. Also called CPL, as in the grade `cpl-ready` |
| paste layer, mask layer | the gerbers that show where solder paste goes, and where the protective lacquer is left open |
| fingerprint | a short code made from the contents of one or more files. It changes when they change |
| word list | a file in `lists/` that says what endings, headings or names mean |

# Step 1: Find

- **In each local repo, the program finds the files that can be documents** of at least one module, including files inside `.zip` files. Step 3 says which files belong to a module. The alpha leaves out modules whose documents don't come from a maker's repo (d, 2026-12-23).
- **The ending shows whether a file can be a document.** `lists/file-types.tsv` says for each ending whether the program opens the file, can't open it yet, or ignores it. The program reports endings that aren't in the list.
- **Files addressed to AI agents** are never opened, also not inside a `.zip` file (d, 2026-12-22).
- **Getting files and backing them up** isn't part of this program (d, 2026-12-23). [phases.md](phases.md) says what it needs from the scripts that get them.

**The files that can be documents are listed in `files.tsv`,** and this list is used again. It has one line for each of them, also for those that are missing or can't be opened. Files that turn out not to be documents stay in the list, so that they aren't opened again in every run. The list of a local repo is only made again when something it was made from changes: the files, `places.tsv`, `data/skips.tsv`, `lists/file-types.tsv` or the script. Even then only new and changed files are opened, because every file has a fingerprint. A `.zip` file is opened once to see which files are in it.

**When a file is gone** (d, 2026-12-23):

| Case | What the program does |
|---|---|
| The maker removed a file | Junk: nothing, and it isn't noted anywhere. A document: its components no longer count |
| The maker still has the document, but we have no copy | It is noted as missing, because it could change a result |

The scripts that get the files name those without a copy. The program can't open a missing file, so it goes by the ending: a `.kicad_pcb` or a `.csv` can be a document, a `.jpg` can't. A missing document is treated like one that can't be opened, and it is looked for again in every run.

# Step 2: Extract

## Saved components

The saved components of a local repo are in `saved/<owner>_<repo>.tsv`. Their lines don't say which module they belong to. A line has these fields:

| Field | Example | Note |
|---|---|---|
| `document` | `main.kicad_pcb` | the path of the document. For a schematic with several sheets, the path of the first one, which names the others |
| `reference` | `R11` | |
| `value` | `470R` | |
| `footprint` | `Resistor_SMD:R_0805` | |
| `flat_pads`, `drilled_pads` | `2`, `0` | the number of pads of each type. Blank when the document doesn't show pads |
| `side` | `top` | |
| `x`, `y`, `unit` | `101.6`, `55.2`, `mm` | the position on the board, as the document says it, measured from the document's own zero point |
| `rotation` | `90` | in degrees, as the document says it |
| `mounting` | `SMD` | `SMD` or `THT`, only when the document says so in words |
| `marks` | `not fitted` | also `not in BOM`, `not in placement file`, `board only` |
| `quantity` | `4` | from a BOM line without references |
| `manufacturer`, `part_number` | `Yageo`, `RC0805FR-07470RL` | |
| `lcsc`, `mouser`, `digikey`, `tayda`, `other_order_number` | `C17710` | the order number of each shop |
| `description`, `tolerance`, `voltage`, `power` | `film resistor`, `1%`, `50V`, `1/4W` | |

**Only these fields are saved** (d, 2026-12-23), because the maker's document stays available for everything else. That also holds for the extra fields that makers add to components in boards and schematics. Position, rotation, description, tolerance, voltage and power aren't used for the four results. They are saved for the full version.

**What isn't recognised is noted, not copied.** The note stands in `files.tsv`, once for each document, for example: 'not recognised: `Shelf`, `Checked by`; 3 lines not read'. When such notes show a useful column in many BOMs, it is added to `lists/field-names.tsv`, and the documents are read again.

## How the documents are read

- **The contents show what kind of document a file is,** not its name. Boards and schematics say so at their beginning. A web page that contains `pcbdata` is an iBOM. A table with columns for the reference and for the position is a placement file. Any other table with a reference column, or with BOM in its file name, is a BOM. An opened file that is none of these isn't a document. Gerbers, and boards and schematics from other programs, are recognised by their endings.
- **A BOM line with several references** becomes one line for each. `R1-R4` means R1, R2, R3 and R4.
- **A BOM line without references** counts as many components as its quantity says.
- **A row without a reference and without a quantity** isn't a component, for example the heading 'Resistors'. It counts as not read. So a BOM without a recognised column for either gives no components.
- **Gerbers** name no components. The program only saves whether the board can have flat pads: `no` when every opening in the paste layer, or in the mask layer, lies on a drilled hole.

**Which column is which?** A column is what most of its cells look like. When that doesn't settle it, the heading decides, with `lists/field-names.tsv` (d, 2026-12-23).

| Column | What its cells look like |
|---|---|
| reference | letters and at most three digits, nearly all different: `R1`, `C4` |
| value | a number with a prefix, or with the unit Ω, F, H or Hz: `10k`, `4k7`, `100nF` |
| footprint | one word with a known package name from `lists/component-words.tsv`: `0805`, `SOT-23`, `DIP-8` |
| quantity | a whole number that matches the number of references in the same line |
| tolerance, voltage, power | `1%`, `50V`, `1/4W` |

- **All other columns need a heading,** such as description, manufacturer, part number and order numbers. The heading also decides when two columns look the same.
- **When the look and a known heading contradict each other,** the column is noted as not recognised.
- **The heading row** is the row with the most known headings. When no row has any, there is no heading row, and every row is read.

**Every document that names components is counted twice.** In a board, a schematic or an iBOM, the second count is a plain search for the word that begins a component in this kind of document. In a table, it is the number of filled rows below the heading row, or of all filled rows when there is none: each of them was either read or counted as not read. When the two counts differ, something was missed, and the document is treated like one that can't be opened. A wrongly read value isn't noticed this way: an agent compares samples with the makers' documents whenever step 2 changes.

**When a document can't be opened,** the saved components from earlier stay. When they come from an older version of the document, every result that rests on them says so.

For each file, `files.tsv` has the path, the fingerprint, which kind of document it is or that it isn't one, both counts, what wasn't recognised, and what went wrong. For a board, it also has the zero point that the board names for placement files. For a document of several files, all this stands in the line of the first one, and the other lines name that file.

**Easy to get wrong:**

- KiCad: makers can rename the copper layers, so the names come from the board's own layer table.
- KiCad: the sheets of one schematic are separate files. One sheet can be used several times, each time with other references.
- Schematics: a chip drawn in several units (`U1A`, `U1B`, `U1.1`) is one component. Signs for supply voltages and ground aren't components.
- Every sheet of a spreadsheet is a table of its own.

### Examples: `references(cell)`

| cell | result |
|---|---|
| `R1, R2` | R1 R2 |
| `R1-R4` | R1 R2 R3 R4 |
| `C7_1; C7_2` | C7_1 C7_2 |
| `red knob` | |

# Step 3: Build the parts table

## Which files belong to a module?

**`places.tsv` names each module's folder or files,** or both. Files are named when several modules share a folder, or when a file of the module lies outside its folder.

- **A folder** stands for everything in it. The folders and files inside it that `places.tsv` names for other modules don't belong to it, and neither do the folders in `data/skips.tsv`.
- **A document can belong to several modules,** for example a board with three circuits. Nothing shows which component belongs to which module, so the parts table has all of them under each module.

**What counts is everything that has to be soldered to build the module once.** So:

- **All documents of one kind are put together,** because a module can be built from several boards.
- **A maker's backup copies** are only used when the module has no other board or schematic (d, 2026-09-28). A backup copy has `backup`, `autosave` or `-bak` in its path.
- **Two documents with the same contents** count as one.
- **Only the newest version is used** (d, 2026-09-26). Two documents are versions when their paths differ only in version numbers, such as `v1/main` and `v2/main`, or `main` and `main v2`. A version number stands after `v` or `rev`. A path without one is the oldest, because makers start to number with the second version.

`module-files.tsv` has one line for each document of a module, and for each file that may be one but couldn't be opened: the kind of document, whether it is used, what the gerbers show, and what went wrong.

## What kind of thing is a component?

The program looks up the component's words in `lists/component-words.tsv`, first in the footprint's name (without its library, which stands before the colon), then in the value. When neither has a word that names a kind, the letters of the reference decide, with `lists/reference-letters.tsv`. When several words fit, the one that stands higher in the word list decides. A word that doesn't show the kind, such as `SOT-23`, `0805` or `THT`, only says SMD or THT, and the search for the kind goes on. When nothing names a kind, the component is unknown.

Only whole words fit. A name is cut into words at every sign and between letters and digits: `R0805` holds the word `0805`, and `C120641` doesn't hold `1206`. A word of three digits only counts in a footprint: there, `805` is the package `0805`, because spreadsheets drop zeros at the beginning. In a value, it is a number.

| Kind | What it is |
|---|---|
| `chip` | every chip, SMD or THT, or its socket |
| `transistor` | every transistor or regulator, SMD or THT |
| `panel hardware` | jack, pot, switch, LED, display, connector, pin header |
| `accessory` | knob, screw, heatsink, ready-made plug-in board |
| `not a component` | hole, logo, test point, wire pad, anything with fewer than two pads |
| `other` | everything else in the circuit, such as resistors, capacitors and diodes |

**SMD or THT:** a component with a flat pad is SMD, one with only drilled pads is THT. When the document shows no pads, `lists/component-words.tsv` or the field `mounting` says it. For example, `0805` is SMD, and `axial` and `jack` are THT. An LED can be either, so this stays unknown.

**A THT component is only a `chip` or a `transistor` when it has a THT package for one,** such as `DIP-8` or `TO-92`. Otherwise it is `other`, also with the letter `U` or `Q`.

### Examples: `kind(footprint, value, reference, flat_pads, drilled_pads)`

| footprint | value | reference | flat_pads | drilled_pads | result |
|---|---|---|---|---|---|
| `usb:R_0805` | 10k | R1 | 2 | 0 | other SMD |
| `parts:DIP-8_Socket` | TL072 | U1 | 0 | 8 | chip THT |
| `parts:TO-92` | 2N3904 | Q1 | 0 | 3 | transistor THT |
| `parts:PinHeader_1x05` | | J1 | 0 | 5 | panel hardware THT |
| `boards:TEENSY_DIL28` | | U2 | 0 | 28 | accessory THT |
| `0603` | 10nF | C1 | | | other SMD |
| `805` | 10nF | C2 | | | other SMD |
| `207` | 10k | R6 | | | other THT |
| `0805` | LED red | D2 | | | panel hardware SMD |
| | 402 | R5 | | | other |
| | 10k | R4 | | | other |
| | LED 3mm red | D1 | | | panel hardware |
| `parts:SOIC-8` | TL072 | U3 | 8 | 0 | chip SMD |
| `parts:SOT-23` | BC847 | Q2 | 3 | 0 | transistor SMD |
| `parts:SOT-23` | LMV321 | U6 | 5 | 0 | chip SMD |
| `parts:Converter_5V` | | U4 | 0 | 3 | other THT |
| | TL072 | U5 | | | chip |

## What is in the parts table?

`parts-table.tsv` has one line for each group of equal components of one document and module. A line has:

- the module, the document, the kind of document, and whether it is used. Older versions and unused backup copies are in the table too
- the fields of step 2, without position and rotation. Components are equal when all these fields except the reference are the same. The line names every reference, also one that occurs twice
- `kind`, and `soldered`: `SMD`, `THT` or unknown

# Step 4: Work out

Two things aren't in the parts table and come from `module-files.tsv`: what the gerbers show, and which files couldn't be opened.

## THT/SMD answer

The answer comes from one kind of document. The program tries them in this order: board, iBOM, BOM, schematic, gerbers. The first one that names more than panel hardware settles the answer. When none does, the panel hardware settles it, with the same table: only drilled jacks and pots give `THT` (d, 2026-09-26).

A board and an iBOM come first because they show how each component is soldered.

| When | Answer |
|---|---|
| something is SMD, and there is a THT `chip` or more than 5 THT components of the kind `other` | `both` |
| something is SMD | `SMD` |
| something is soldered, and nothing is SMD | `THT` |

- **THT transistors and THT panel hardware** never lead to `both` (d, 2026-09-26). But an SMD LED does make a module `SMD`.
- **Accessories and things that aren't components** are left out.
- **Gerbers** can only give the answer `THT`, when the board can't have flat pads.
- **When a board and a BOM disagree,** nothing is corrected. Both are saved as they are, and the parts table shows both. The THT/SMD answer follows the first kind in the order above, so the board.

**The answer only stands when it is the same in every case that the documents allow.** Otherwise it is blank, and the reason names what is open: the components, or the modules that share a document.

| What the documents leave open | The cases |
|---|---|
| a component is unknown | it is `other`, SMD or THT, or nothing that counts. Its pads or a known package show whether it is SMD or THT. With a known package, such as `0805`, it always counts |
| it is unknown whether a component is SMD or THT | it is SMD or THT. When it is THT, a chip or a transistor counts as `other`, but with the letters `U` or `IC` it can also be a THT `chip` |
| a component is marked `not fitted`, `not in BOM` or `board only` | the builder solders it, or doesn't |
| two documents of one kind have the same reference with the same value | it is one component that is drawn twice, or two. Spaces and capitals don't make values different |
| a document belongs to several modules | each of its components belongs to this module, or doesn't. At least one that isn't panel hardware, an accessory or a THT transistor does |

**A document that couldn't be opened isn't forgotten.** When nothing is saved from it earlier, its kind settles nothing, and the next kind is tried. The answer then names the document, because it could have changed the answer. A missing file whose ending fits several kinds, such as `.csv`, doesn't stop any kind; the answer only names it. Panel hardware alone and gerbers only settle the answer when every board, schematic and BOM of the module could be opened, also those from other programs.

**What is saved:** `answers.tsv` has the answer of each module, the documents it comes from, those that couldn't be opened but could have changed it, and the reason for a blank. From the beta on, the main table (`eurorack-open-source.csv`) is built from it. The numbers that people see as evidence, such as the number of SMD components in each document, are counted from the parts table.

### Examples: `answer(components)`

| components | result | Remark |
|---|---|---|
| `56 other THT, 3 chip THT, 17 panel hardware THT` | THT | |
| `42 other SMD, 5 other THT` | SMD | |
| `42 other SMD, 6 other THT` | both | |
| `42 other SMD, 1 chip THT` | both | |
| `42 other SMD, 12 transistor THT` | SMD | |
| `3 other THT, 2 panel hardware SMD` | SMD | two tiny LEDs |
| `10 other THT, 3 other` | | the three could be SMD |
| `10 other THT, 2 panel hardware` | | the two could be SMD LEDs |
| `42 other SMD, 2 other THT, 3 other` | SMD | at most five THT components of the kind `other` |
| `42 other SMD, 1 chip` | | the chip could be THT |
| `42 other SMD, 1 transistor` | SMD | |

## Generated BOM

`generated-boms/`, for every module without a BOM that the program can use.

- Each board that is used gets its own BOM. Without a board, each schematic does.
- When a board and its schematic differ, two BOMs are made, one from each. They differ when a reference is missing in one of them, or has another value. Both BOMs carry a warning, in a field of its own, that names these references (d, 2026-09-28).
- A BOM lists what is in the board or the schematic. Knobs, cables and often the panel are missing. Components marked `not fitted` stand at the end.
- Each BOM names the document it was made from, and its link says that we made it.

## Assembly grade

Only SMD components are judged. When the maker provides a placement file for the board, only those in the file are judged. A placement file belongs to the board that has the most of its components.

| When | Grade |
|---|---|
| there is nothing to judge | `no-smd` |
| there is no placement file, and one can't be made from the board, because references are missing or occur twice, or because a KiCad board doesn't mark an SMD component as SMD | `needs-cleanup` |
| a component has no part number | `cpl-ready` |
| anything else | `parts-identified` |

- Part numbers of every shop and manufacturer are equal (d, 2026-09-28).
- SMD components on the back of the board are no problem (d, 2026-09-28).
- A module with several boards gets the lowest grade.

`grades.tsv` has one line for each board: the grade, the number of SMD components, how many of them have a part number and from which shop, and what is missing.

# Keeping everything up to date

- `python3 data/components/update.py` does all four steps from start to end. From the beta on, building the main table starts it.
- Everything that the program makes has a fingerprint of what it was made from. When the fingerprint changes, that one thing is made again.
- A document is only read again when it changes itself, or a script or word list that step 2 uses for it. When a module gets another folder or other files, only files that were never opened before are opened.
- For example, when a maker changes a BOM, only this BOM is read again and only its lines in the parts table change. An answer that came from the board stays.
- From the beta on, new answers are written on a branch. Before they are merged into `main`, an agent explains every difference: is it an improvement or a mistake? (d, 2026-12-23)
- The same documents with the same scripts and word lists give the same results on every computer. Better scripts give better results, and that is intended (d, 2026-12-23).
- A mistake is corrected in a rule or a word list.

# How this page is used

- This page is changed first, then the code.
- When a result differs from today's, the maker's document shows which one is right.
- Examples aren't rules. `python3 spec/components/spec_test.py` tries them on the program.
- After a change, an agent reads the whole page to find contradictions.
