# Component program: specification of the alpha

**This page describes the alpha,** the first version of the program. Its rules are a first version too, and some of them are still wrong. Building the alpha shows which ones. Then this page is corrected, and the beta is built from the corrected page. [phases.md](phases.md) describes the versions and has a list of 'Known shortcomings'.

# Overview

The program goes through the makers' repos. It opens each file once, saves the components that the file names, and makes four results for each module.

**Words used on this page**

| Word | Meaning |
|---|---|
| module | one thing that somebody builds, with a row of its own in the main table (`eurorack-open-source.csv`) |
| component | one thing that a file lists or draws for a module, such as a resistor or a jack. Things that are only drawn like one, such as a hole, are sorted out in step 3 |
| saved components | what step 2 saved from the makers' files: one line for each component of each file |
| reference, value | the component's name in the file (`R11`), and what it is (`470R`) |
| package | the shape of the component itself, such as `0805` or `DIP-8` |
| footprint | the shape on the board that the component is soldered to. It is usually named after the package |
| flat pad, drilled pad | the metal spot where a component is soldered: on the surface of the board, or around a hole |
| `part`, `chip`, `transistor`, `panel hardware`, `accessory` | kinds of components. The table in step 3 says what each one is. The parts table has all kinds, not only the kind `part` |
| drawing | a board or a schematic, made with a program such as KiCad |
| placement file | a table that says where each component sits on the board, for a machine that places them. Also called CPL, as in the grade `cpl-ready` |
| paste layer, mask layer | the gerbers that show where solder paste goes, and where the protective lacquer is left open |
| place | the folder or the files in a repo that belong to a module |
| recorded commit | the state of a repo that we use |
| fingerprint | a short code made from the contents of one or more files. It changes when they change |
| word list | a file in `lists/` that says what endings, headings or names mean |

**The four steps**

| Step | What happens | Script |
|---|---|---|
| 1. Find | list the files of a repo | `find.py` |
| 2. Extract | open each file once and save its components | `extract.py` |
| 3. Build the parts table | join the components to their modules, and say what each one is | `parts_table.py` |
| 4. Work out | make the other three results from the parts table | `results.py` |

```
makers' files → saved components → parts table → THT/SMD answer
                                               → generated BOMs
                                               → assembly grade
```

**Each step reads only what earlier steps saved.** The three results on the right don't read each other.

- **Parts table:** the components of all modules in one table.
- **THT/SMD answer:** `THT`, `SMD`, `both` or blank, for each module.
- **Generated BOM:** a BOM made by us, when the maker published none that the program can use.
- **Assembly grade:** could a factory solder the module's SMD components from the maker's files?

Files that this page names without a folder are in `data/components/`. Everything that the program saves is kept in the repo, so that every computer has it, also components saved from an older version of a file (d, 2026-12-23).

**Three rules for everything**

1. **Save what the file says.** What is saved isn't changed, and what the file doesn't say stays blank. That doesn't mean that everything is saved: step 2 names the fields.
2. **Don't guess.** When the files don't settle a result, it stays blank, and the reason is saved with it. The program never waits for anybody.
3. **Do again only what changed.**

**The files that the program uses**

| Kind of file | Endings | What it is used for |
|---|---|---|
| Board | `.kicad_pcb` (KiCad), `.brd` (Eagle), `.json` (EasyEDA) | all four results |
| Interactive BOM (iBOM) | `.html`, made by KiCad's iBOM plug-in | parts table, THT/SMD answer |
| BOM | `.csv`, `.tsv`, `.xlsx`, `.xls`, `.ods`, `.txt`, `.md`, `.html` | parts table, THT/SMD answer, assembly grade |
| BOM in a PDF | `.pdf` that contains text | the same as any other BOM |
| Schematic | `.kicad_sch` and `.sch` (KiCad), `.sch` (Eagle), `.json` (EasyEDA) | parts table, THT/SMD answer, generated BOM |
| Placement file | `.csv`, `.pos`, `.txt`, `.xlsx`, `.xls` | parts table, assembly grade |
| Gerbers | `.gbr`, `.gtl`, `.drl` and similar | THT/SMD answer |
| Any other PDF, and every picture | `.pdf`, `.jpg`, `.png` and similar | not used |
| Drawing from another program | Altium, DipTrace, Fritzing and others | not yet used |

# Step 1: Find

- **The program works repo by repo,** several at a time. An error in one repo doesn't stop the others, and that repo keeps its earlier results. After an interruption, the finished repos stay finished.
- **It lists the files that belong to at least one module** of the repo, including files inside `.zip` files. Step 3 says which files belong to a module. The alpha leaves out modules that don't come from a GitHub repo (d, 2026-12-23).
- **`lists/file-types.tsv`** says for each file ending whether the program opens the file, can't open it yet, or ignores it. The program reports endings that aren't in the list.
- **The program only uses files that are on the computer.** It names the missing ones, with their size. Getting files and backing them up isn't part of this program (d, 2026-12-23).
- **Files addressed to AI agents** are never opened, also not inside a `.zip` file (d, 2026-12-22).

**The list of files is saved and used again.** It is in `files.tsv`, with one line for each file, also for files that are missing or can't be opened. The list of a repo is only made again when something it was made from changes: the repo's recorded commit, the places of its modules, `data/skips.tsv`, `lists/file-types.tsv` or the script. Even then only new and changed files are opened, because the repo's own file list has a fingerprint for each file. A `.zip` file is opened once to see which files are in it.

Two things to know:

- **The program doesn't look for changes on GitHub.** It sees a maker's change when a newer commit has been recorded for the repo.
- **Missing files are looked for on the computer again in every run.**

**When a maker deletes something** (d, 2026-12-23):

- **A single file:** its components no longer count.
- **A whole repo, or all files of a module:** the module's results stay. The program goes on with the last recorded commit that had the files.

# Step 2: Extract

The saved components of a repo are in `saved/<owner>_<repo>.tsv`. Their lines don't say which module they belong to. A line has these fields:

| Field | Example | Note |
|---|---|---|
| `file` | `main.kicad_pcb` | the path of the file |
| `reference` | `R11` | |
| `value` | `470R` | |
| `footprint` | `Resistor_SMD:R_0805` | |
| `flat_pads`, `drilled_pads` | `2`, `0` | the number of pads of each type. Blank when the file doesn't show pads |
| `side` | `top` | |
| `x`, `y`, `unit` | `101.6`, `55.2`, `mm` | the position on the board, as the file says it, measured from the file's own zero point |
| `rotation` | `90` | in degrees, as the file says it |
| `mounting` | `SMD` | `SMD` or `THT`, only when the file says so in words |
| `marks` | `not fitted` | also `not in BOM`, `not in placement file`, `board only` |
| `quantity` | `4` | from a BOM line without references |
| `manufacturer`, `part_number` | `Yageo`, `RC0805FR-07470RL` | |
| `lcsc`, `mouser`, `digikey`, `tayda`, `other_order_number` | `C17710` | the order number of each shop |
| `description`, `tolerance`, `voltage`, `power` | `film resistor`, `1%`, `50V`, `1/4W` | |

**Only these fields are saved** (d, 2026-12-23), because the maker's file stays available for everything else. That also holds for the extra fields that makers add to components in drawings. Position, rotation, description, tolerance, voltage and power aren't used for the four results. They are saved for the full version.

**What isn't recognised is noted, not copied.** The note stands in `files.tsv`, once for each file, for example: 'not recognised: `Shelf`, `Checked by`; 3 lines not read'. When such notes show a useful column in many BOMs, it is added to `lists/field-names.tsv`, and the files are opened again.

- **The contents show what kind of file it is,** not its name. Boards and schematics say so at their beginning. A web page that contains `pcbdata` is an iBOM. A table with columns for the reference and for the position is a placement file. Any other table with a reference column, or with BOM in its file name, is a BOM.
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

**Every file that names components is counted twice.** In a drawing or an iBOM, the second count is a plain search for the word that begins a component in this kind of file. In a table, it is the number of filled rows below the heading row, or of all filled rows when there is none: each of them was either read or counted as not read. When the two counts differ, something was missed, and the file is treated like one that can't be opened. A wrongly read value isn't noticed this way: an agent compares samples with the makers' files whenever step 2 changes.

**When a file can't be opened,** or is missing on the computer, the saved components from earlier stay. When they come from an older version of the file, every result that rests on them says so.

For each file, `files.tsv` has the path, the fingerprint, the kind of file, both counts, what wasn't recognised, and what went wrong. For a board, it also has the zero point that the board names for placement files.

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

**`places.tsv` names the place of every module:** a folder, files, or both. Files are named when several modules share a folder, or when a file of the module lies outside its folder.

- **A folder** stands for everything in it. The folders and files inside it that are places of other modules don't belong to it, and neither do the folders in `data/skips.tsv`.
- **A file can belong to several modules,** for example a board with three circuits. Nothing shows which component belongs to which module, so the parts table has all of them under each module.

**What counts is everything that has to be soldered to build the module once.** So:

- **All files of one kind are put together,** because a module can be built from several boards.
- **A maker's backup copies** are only used when the module has no other board or schematic (d, 2026-09-28). A backup copy has `backup`, `autosave` or `-bak` in its path.
- **Two files with the same contents** count as one.
- **Only the newest version is used** (d, 2026-09-26). Two files are versions when their paths differ only in version numbers, such as `v1/main` and `v2/main`, or `main` and `main v2`. A version number stands after `v` or `rev`. A path without one is the oldest, because makers start to number with the second version.

`module-files.tsv` has one line for each file of a module: its kind, whether it is used, what the gerbers show, and what went wrong when the file was opened.

## What kind of thing is a component?

The program looks up the component's words in `lists/component-words.tsv`, first in the footprint's name (without its library, which stands before the colon), then in the value. When neither has a known word, the letters of the reference decide, with `lists/reference-letters.tsv`. When several words fit, the one that stands higher in the file decides. When nothing fits, the component is unknown.

Only whole words fit. A name is cut into words at every sign and between letters and digits: `R0805` holds the word `0805`, and `C120641` doesn't hold `1206`. A word of three digits only counts in a footprint: there, `805` is the package `0805`, because spreadsheets drop zeros at the beginning. In a value, it is a number.

| Kind | What it is |
|---|---|
| `part` | resistor, capacitor, SMD chip and so on |
| `chip` | THT chip in a DIP or SIP package, or its socket |
| `transistor` | THT transistor or regulator, such as TO-92 |
| `panel hardware` | jack, pot, switch, LED, display, connector, pin header |
| `accessory` | knob, screw, heatsink, ready-made plug-in board |
| `not a component` | hole, logo, test point, wire pad, anything with fewer than two pads |

**SMD or THT:** a component with a flat pad is SMD, one with only drilled pads is THT. When the file shows no pads, `lists/component-words.tsv` or the field `mounting` says it. For example, `0805` is SMD, and `axial` and `jack` are THT. An LED can be either, so this stays unknown.

### Examples: `kind(footprint, value, reference, flat_pads, drilled_pads)`

| footprint | value | reference | flat_pads | drilled_pads | result |
|---|---|---|---|---|---|
| `usb:R_0805` | 10k | R1 | 2 | 0 | part SMD |
| `parts:DIP-8_Socket` | TL072 | U1 | 0 | 8 | chip THT |
| `parts:TO-92` | 2N3904 | Q1 | 0 | 3 | transistor THT |
| `parts:PinHeader_1x05` | | J1 | 0 | 5 | panel hardware THT |
| `boards:TEENSY_DIL28` | | U2 | 0 | 28 | accessory THT |
| `0603` | 10nF | C1 | | | part SMD |
| `805` | 10nF | C2 | | | part SMD |
| `207` | 10k | R6 | | | part THT |
| | 402 | R5 | | | part |
| | 10k | R4 | | | part |
| | LED 3mm red | D1 | | | panel hardware |

## What is in the parts table?

`parts-table.tsv` has one line for each group of equal components of one file and module. A line has:

- the module, the file, the kind of file, and whether it is used. Older versions and unused backup copies are in the table too
- the fields of step 2, without position and rotation. Components are equal when all these fields except the reference are the same. The line names every reference, also one that occurs twice
- `kind`, and `soldered`: `SMD`, `THT` or unknown

# Step 4: Work out

The other three results are made from the parts table. Two things aren't in the parts table and come from `module-files.tsv`: what the gerbers show, and which files couldn't be opened.

## THT/SMD answer

The answer comes from one kind of file. The program tries them in this order: board, iBOM, BOM, schematic, gerbers. The first one that names more than panel hardware settles the answer. When none does, the panel hardware settles it, with the same table: only drilled jacks and pots give `THT` (d, 2026-09-26).

A board and an iBOM come first because they show how each component is soldered.

| When | Answer |
|---|---|
| something is SMD, and there is a THT chip or more than 5 THT parts | `both` |
| something is SMD | `SMD` |
| something is soldered, and nothing is SMD | `THT` |

- **Transistors and panel hardware** never count as THT parts (d, 2026-09-26). But an SMD LED does make a module `SMD`.
- **Accessories and things that aren't components** are left out.
- **Gerbers** can only give the answer `THT`, when the board can't have flat pads.
- **When a board and a BOM disagree,** nothing is corrected. Both are saved as they are, and the parts table shows both. The THT/SMD answer follows the first kind in the order above, so the board.

**The answer only stands when it is the same in every case that the files allow.** Otherwise it is blank, and the reason names what is open: the components, or the modules that share a file.

| What the files leave open | The cases |
|---|---|
| a component is unknown | it is a THT part, an SMD part or nothing that counts. Its pads, when they are known, rule some of these out |
| it is unknown whether a component is SMD or THT | it is SMD or THT. With the letters `U` or `IC` it can be a THT chip |
| a component is marked `not fitted`, `not in BOM` or `board only` | the builder solders it, or doesn't |
| two files of one kind have the same reference with the same value | it is one component that is drawn twice, or two. Spaces and capitals don't make values different |
| a file belongs to several modules | each of its components belongs to this module, or doesn't. At least one part or chip does |

**A file that couldn't be opened isn't forgotten.** When nothing is saved from it earlier, its kind of file settles nothing, and the next kind is tried. Panel hardware alone and gerbers only settle the answer when every board, schematic and BOM of the module could be opened, also the drawings from other programs.

**What is saved:** `answers.tsv` has the answer of each module, the files it comes from, and the reason for a blank. From the beta on, the main table is built from it. The numbers that people see as evidence, such as the number of SMD components in each file, are counted from the parts table.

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
| `10 part THT, 2 panel hardware` | | the two could be SMD LEDs |
| `42 part SMD, 2 part THT, 3 part` | SMD | at most five THT parts |

## Generated BOM

`generated-boms/`, for every module without a BOM that the program can use.

- Each board that is used gets its own BOM. Without a board, each schematic does.
- When a board and its schematic differ, two BOMs are made, one from each. They differ when a reference is missing in one of them, or has another value. Both BOMs carry a warning, in a field of its own, that names these references (d, 2026-09-28).
- A BOM lists what is in the drawing. Knobs, cables and often the panel are missing. Components marked `not fitted` stand at the end.
- Each BOM names the file it was made from, and its link says that we made it.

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
- A file is only opened again when the file itself changes, or a script or word list that step 2 uses for it. When a module gets another place, only files that were never opened before are opened.
- For example, when a maker changes a BOM, only this BOM is opened again and only its lines in the parts table change. An answer that came from the board stays.
- From the beta on, new answers are written on a branch. Before they are merged into `main`, an agent explains every difference: is it an improvement or a mistake? (d, 2026-12-23)
- The same files with the same scripts and word lists give the same results on every computer. Better scripts give better results, and that is intended (d, 2026-12-23).
- A mistake is corrected in a rule or a word list.

# How this page is used

- This page is changed first, then the code.
- When a result differs from today's, the maker's file shows which one is right.
- Examples aren't rules. `python3 spec/components/spec_test.py` tries them on the program.
- After a change, an agent reads the whole page to find contradictions.
