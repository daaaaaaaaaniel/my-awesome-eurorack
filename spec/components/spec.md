# Component program: specification

# Overview

The program goes through the makers' repos. It opens each file once, saves the components that the file names, and works out four results for each module from the saved components.

| Step | What happens | Script |
|---|---|---|
| 1. Find | list the files of a repo | `find.py` |
| 2. Extract | open each file once and save its components | `extract.py` |
| 3. Choose | decide which files and components belong to each module | `choose.py` |
| 4. Work out | make the four results | `results.py` |

Files that this page names without a folder are in `data/components/`.

**The four results**

- **THT/SMD answer:** `THT`, `SMD`, `both` or blank, for each module.
- **Parts table:** all saved components of all modules in one table.
- **Generated BOM:** a BOM made by us, when the maker published none that the program can use.
- **Assembly grade:** could a factory solder the module's SMD parts from the maker's files?

**Three rules for everything**

1. **Save what the file says.** Don't correct it and don't judge it.
2. **Don't guess.** When the files don't settle a result, it stays blank, and the reason is saved with it. The program never waits for anybody.
3. **Do again only what changed.**

**The files that the program uses**

| Document | File types | What it is used for | Prototype |
|---|---|---|---|
| Board | KiCad, Eagle, EasyEDA | all four results | yes |
| Interactive BOM (iBOM) | web page made by KiCad's iBOM plug-in | THT/SMD answer, parts table | yes |
| BOM | spreadsheet, `.csv`, text, web page | THT/SMD answer, parts table, assembly grade | yes |
| BOM in a PDF | `.pdf` that contains text | the same as any other BOM | no |
| Schematic | KiCad, Eagle, EasyEDA | THT/SMD answer, parts table, generated BOM | no |
| Placement file | `.csv`, `.pos`, spreadsheet | parts table, assembly grade | no |
| Gerbers | gerber and drill files | THT/SMD answer | no |
| Any other PDF, and every picture | `.pdf`, `.jpg`, `.png` ... | not used | no |

[phases.md](phases.md) says what is built when.

# Step 1: Find

- **The program works repo by repo,** several at a time. An error in one repo doesn't stop the others.
- **It lists the files that belong to at least one module** of the repo, including files inside `.zip` files. Step 3 says which files belong to a module.
- **`lists/file-types.tsv`** says which file endings are opened. The program reports endings that aren't in the file.
- **Files addressed to AI agents** are never opened (d, 2026-12-22). `data/repofile.py` knows them.
- **Nothing is downloaded** without d's yes. The program names the files that are missing, with their size.

# Step 2: Extract

Each component becomes one line in `saved/<owner>_<repo>.tsv`. The line doesn't say which module it belongs to.

| Field | Example | Note |
|---|---|---|
| `document` | `main.kicad_pcb` | the path of the file |
| `reference` | `R11` | |
| `value` | `470R` | |
| `footprint` | `Resistor_SMD:R_0805` | the shape that the component is soldered to |
| `flat_pads`, `drilled_pads` | `2`, `0` | the number of pads of each type. Blank when the file doesn't show pads |
| `side` | `top` | |
| `mounting` | `SMD` | only when the file says so in words |
| `marks` | `not fitted` | also `not in BOM`, `not in placement file`, `board only` |
| `quantity` | `4` | from a BOM line without references |
| `other` | `Tolerance=1%` | everything else that the file says about the component, under the maker's own name |

- **The contents show what a file is,** not its name. Boards and schematics say so at their beginning. A web page that contains `pcbdata` is an iBOM. A table with columns for the reference and for the position is a placement file. Any other table with a reference column, or with BOM in its file name, is a BOM.
- **A blank** means that the file doesn't say.
- **A BOM line with several references** becomes one line for each. `R1-R4` means R1, R2, R3 and R4.
- **The reference column of a BOM** is recognised by its cells, whatever its heading says: more than half of them look like `R1` or `R1, R2`. The other columns are recognised by their headings, with `lists/field-names.tsv`. The heading row is the row with the most known headings.
- **A column that isn't recognised** goes to `other`. A BOM without a recognised column for references or quantities settles no result, and neither does a line without both.
- **Gerbers** name no components. The program only saves whether the board can have flat pads: `no` when every opening in the paste layer, or in the mask layer, lies on a drilled hole.

**Boards, schematics and iBOMs are counted twice.** The second count is a plain search for the word that begins a component in this type of file. When the two counts differ, something was missed, and the file is treated like one that can't be opened. A wrongly read value isn't noticed this way: an agent compares samples with the makers' files whenever step 2 changes.

**When a file can't be opened,** the components saved from it earlier stay. The other files go on.

`documents.tsv` has one line for each file: its path, the kind of document, a fingerprint (a short code that changes when the file changes), both counts, and what went wrong.

**Easy to get wrong:**

- KiCad: makers can rename the copper layers, so the names come from the board's own layer table.
- KiCad: the sheets of one schematic are separate files. One sheet can be used several times, each time with other references.
- Schematics: a chip drawn in several units (`U1A`, `U1B`, `U1.1`) is one component. Signs for supply voltages and ground aren't components.
- `.sch` and `.brd` files can come from several programs.
- Every sheet of a spreadsheet is a table of its own.

### Examples: `references(cell)`

| cell | result |
|---|---|
| `R1, R2` | R1 R2 |
| `R1-R4` | R1 R2 R3 R4 |
| `C7_1; C7_2` | C7_1 C7_2 |
| `red knob` | |

# Step 3: Choose

**Every module has a place in its repo:** a folder, or files when several modules share a folder. The module list (`data/modules.tsv`) names the place.

- **A folder** stands for everything in it, except the places of other modules and the folders in `data/skips.tsv`.
- **A file can be the place of several modules,** for example when they are built on the same board. Then everything in the file belongs to each of them.
- **When two modules have the same folder as their place,** nothing shows which file belongs to which module, so their results stay blank.

**A module is everything that has to be soldered to build it once.** So:

- **All documents of one kind are put together,** because a module can be built from several boards.
- **Backups** are only used when the module has no other board or schematic (d, 2026-09-28). A backup has `backup`, `autosave` or `-bak` in its path.
- **Only the newest version is used** (d, 2026-09-26). Two documents are versions when their names differ only in the version, such as `Mixer v1` and `Mixer v2`. A version is a number after `v` or `rev`. A name without one is the oldest.
- **A component that is in two documents is counted once.** It is the same component when its reference and its value are the same; without a reference it is never the same. So a copy of a board adds nothing. Two boards can each have their own R1 with 10k; then one is missing from the count, but not from the parts table or the generated BOMs.
- **When one of the two documents shows this component as SMD and the other as THT,** its mounting is unknown.

For example, a module uses the components of `main.kicad_pcb` and `control.kicad_pcb`. When the maker adds `main v2.kicad_pcb`, that one replaces `main.kicad_pcb`.

# Step 4: Work out

## What kind of thing is a component?

The program looks up the component's words in `lists/component-words.tsv`, first in the footprint's name (without its library), then in the value. When neither has a known word, the letters of the reference decide, with `lists/reference-letters.tsv`. When several words fit, the one that stands higher in the file decides. When nothing fits, the component is unknown.

Only whole words fit. A name is cut into words at every sign and between letters and digits: `R0805` holds the word `0805`, and `C120641` doesn't hold `1206`.

| Kind | What it is |
|---|---|
| `part` | resistor, capacitor, SMD chip and so on |
| `chip` | THT chip in a DIP or SIP package, or its socket |
| `transistor` | THT transistor or regulator, such as TO-92 |
| `panel hardware` | jack, pot, switch, LED, display, connector, pin header |
| `accessory` | knob, screw, heatsink, ready-made plug-in board |
| `not a component` | hole, logo, test point, wire pad, anything with fewer than two pads |

**SMD or THT:** a component with a flat pad is SMD, one with only drilled pads is THT. When the file shows no pads, `lists/component-words.tsv` or the field `mounting` says it. For example, `0805` is SMD and `axial` is THT.

### Examples: `kind(footprint, value, reference, flat_pads, drilled_pads)`

| footprint | value | reference | flat_pads | drilled_pads | result |
|---|---|---|---|---|---|
| `usb:R_0805` | 10k | R1 | 2 | 0 | part SMD |
| `parts:DIP-8_Socket` | TL072 | U1 | 0 | 8 | chip THT |
| `parts:TO-92` | 2N3904 | Q1 | 0 | 3 | transistor THT |
| `parts:PinHeader_1x05` | | J1 | 0 | 5 | panel hardware THT |
| `boards:TEENSY_DIL28` | | U2 | 0 | 28 | accessory THT |
| `0603` | 10nF | C1 | | | part SMD |
| | 10k | R4 | | | part |

## THT/SMD answer

The answer comes from one kind of document. The program tries them in this order: board, iBOM, BOM, schematic, gerbers. The first kind that names more than panel hardware settles the answer. When no kind does, the panel hardware settles it, with the same table: only drilled jacks and pots give `THT` (d, 2026-09-26).

| When | Answer |
|---|---|
| something is SMD, and there is a THT chip or more than 5 THT parts | `both` |
| something is SMD | `SMD` |
| something is soldered, and nothing is SMD | `THT` |

- **Transistors and panel hardware** never count as THT parts (d, 2026-09-26). But an SMD LED does make a module `SMD`.
- **Accessories and things that aren't components** are left out.
- **What isn't certain:** unknown components, unknown mountings, and components marked `not fitted`, `not in BOM` or `board only`, because the builder may have to solder them. The answer only stands when it would be the same in every case. Otherwise it is blank, and the reason names the components.
- **Panel hardware with an unknown mounting** is left out. Most BOMs name a jack without saying more.
- **Gerbers** can only give the answer `THT`, when the board can't have flat pads.
- **When a board and a BOM disagree,** the board settles the answer. The parts table shows what each of them says.

**What is saved:** `answers.tsv` has the answer of each module, the files it comes from, and the reason for a blank. The main table is built from it. `documents.tsv` has the numbers for each file: SMD parts, THT parts, THT chips, THT transistors and panel hardware. There is no total for the module. The sentence that people read as evidence is made from these fields, and no program reads it.

### Examples: `answer(components)`

| components | result | Remark |
|---|---|---|
| `56 part THT, 3 chip THT, 17 panel hardware THT` | THT | |
| `42 part SMD, 5 part THT` | SMD | |
| `42 part SMD, 6 part THT` | both | |
| `42 part SMD, 1 chip THT` | both | |
| `42 part SMD, 12 transistor THT` | SMD | |
| `3 part THT, 2 panel hardware SMD` | SMD | two tiny LEDs |
| `10 part THT, 3 part` | | the three could be SMD |
| `42 part SMD, 2 part THT, 3 part` | SMD | at most five THT parts |

## Parts table

`data/part-observations.tsv`. One line for each group of equal components of one document, with its module and the fields of step 2. All documents are in the table, also older versions, and each line says whether step 3 uses its document. Order numbers go into the column of their shop, with `lists/field-names.tsv`.

## Generated BOM

`data/derived-boms/`, for every module without a BOM that the program can use.

- Each board that step 3 uses gets its own BOM, so an older version gets none. Without a board, each schematic does.
- When a board has a reference that its schematic doesn't have, or the other way round, two BOMs are made, one from each. Both carry a warning, in a field of its own, that names these references (d, 2026-09-28).
- A BOM lists everything that has to be bought, also panel hardware and accessories. Components marked `not fitted` stand at the end.
- Each BOM names the file it was made from, and its link says that we made it.

## Assembly grade

Only SMD components are judged. When the maker provides a placement file for the board, only those in the file are judged.

| When | Grade |
|---|---|
| there is nothing to judge | `no-smd` |
| there is no placement file, and one can't be made from the board, because references are missing or occur twice, or because a KiCad board doesn't mark an SMD part as SMD | `needs-cleanup` |
| a component has no part number | `cpl-ready` |
| anything else | `parts-identified` |

- Part numbers of every shop and manufacturer are equal (d, 2026-09-28).
- SMD parts on the back of the board are no problem (d, 2026-09-28).
- A module with several boards gets the lowest grade.

`grades.tsv` has one line for each board: the grade, the number of SMD parts, how many of them have a part number and from which shop, and what is missing.

# Keeping everything up to date

- `python3 data/components/update.py` does all four steps from start to end. Building the main table starts it.
- Everything that the program makes has a fingerprint of what it was made from. When the fingerprint changes, that one thing is made again.
- A file is only opened again when the file itself changes, or a script or word list that step 2 uses for it. A module's new place only changes results.
- For example, when a maker changes a BOM, only this BOM is opened again. Its lines in the parts table are replaced, and an answer that came from the board stays.
- New answers are written on a branch. Before they are merged into `main`, an agent explains every difference: is it an improvement or a mistake? (d, 2026-12-23)
- A mistake is corrected in a rule or a word list.

# How this page is used

- This page is changed first, then the code.
- Examples aren't rules. `python3 spec/components/spec_test.py` tries them on the program.
- The files in `lists/` belong to this page.
- After a change, an agent reads the whole page to find contradictions.
