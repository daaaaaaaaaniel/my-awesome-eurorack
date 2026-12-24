# Component program: specification

# Overview

The program opens each file of a module once, saves the components that the file names, and works out four results from the saved components.

| Step | What happens |
|---|---|
| 1. Find | list the module's files |
| 2. Extract | open each file and save its components |
| 3. Choose | decide which files count for the module |
| 4. Work out | make the four results |

**The four results**

- **THT/SMD answer:** `THT`, `SMD`, `both` or blank, for each module.
- **Parts table:** all saved components of all modules in one table.
- **Generated BOM:** a BOM made by us, for a module whose maker published none that the program can open.
- **Assembly grade:** could a factory solder the module's SMD parts from the maker's files?

**Three rules for everything**

1. **Save what the file says.** Don't correct it and don't judge it.
2. **Don't guess.** The program decides only plain cases. For anything else it asks a question, and a person or an agent answers it once.
3. **Do again only what changed.**

**The files that the program uses**

| Document | File types | What it is used for | Prototype |
|---|---|---|---|
| Board | KiCad, Eagle, EasyEDA | all four results | yes |
| Interactive BOM (iBOM) | web page made by KiCad's iBOM plug-in | THT/SMD answer, parts table | yes |
| BOM | spreadsheet, `.csv`, text, web page | THT/SMD answer, parts table, assembly grade | yes |
| Schematic | KiCad, Eagle, EasyEDA | THT/SMD answer, parts table, generated BOM | no |
| Placement file | `.csv`, `.pos`, spreadsheet | parts table, assembly grade | no |
| Gerbers | gerber and drill files | THT/SMD answer | no |
| Anything in a PDF or picture | `.pdf`, `.jpg`, `.png` ... | not used | no |

[phases.md](phases.md) says what is built when.

# Questions and decisions

The program writes its open questions to `data/components/questions.tsv`. A person or an agent writes the answers to `data/components/decisions.tsv`, each with a reason, a name and a date. The program follows every decision and never changes one. While a question is open, the results that need the answer stay as they are.

| Question | Asked when |
|---|---|
| Does this file count for the module? | step 3 can't tell |
| What does this column mean? | a file is named as a BOM, but the program finds no column with references or quantities |
| Why do the counts differ? | the two counts in step 2 aren't equal |

A decision can also give a module's THT/SMD answer directly, for example when only a PDF shows it.

# Step 1: Find

- **A module's files** are all files in the module's folder, including subfolders and `.zip` files. Folders of other modules and folders in `data/skips.tsv` are left out.
- **`lists/file-types.tsv`** says which file endings are opened. The program reports endings that aren't in the file.
- **Backups** are only opened when the module has no other board or schematic (d, 2026-09-28). A backup has `backup`, `autosave` or `-bak` in its path.
- **Two files with the same contents** are treated as one.
- **Files addressed to AI agents** are never opened (d, 2026-12-22). `data/repofile.py` knows them.
- **Nothing is downloaded** without d's yes. The program reports what is missing on the computer, with the size.

# Step 2: Extract

Each component becomes one line in `data/components/saved/<owner>_<repo>.tsv`:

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

- **A blank** means that the file doesn't say.
- **A BOM line with several references** becomes one line for each. `R1-R4` means R1, R2, R3 and R4.
- **Columns of a BOM** are recognised by their headings, with `lists/field-names.tsv`. A column with an unknown heading goes to `other`.
- **A placement file** is a table with columns for the reference and for the position.
- **Gerbers** name no components. The program only saves whether the board can have flat pads: `no` when every opening in the paste layer, or in the mask layer, lies on a drilled hole.

`data/components/documents.tsv` has one line for each file: its path, the kind of document, a fingerprint (a short code that changes when the file changes), both counts, and what went wrong.

**Every file is counted twice.** The second count is a plain search for the word that begins a component in this type of file. When the two counts differ, the program asks.

**Easy to get wrong:**

- KiCad: makers can rename the copper layers, so the names come from the board's own layer table.
- KiCad: the sheets of one schematic are separate files. One sheet can be used several times, each time with other references.
- Schematics: a chip drawn in several units (`U1A`, `U1B`, `U1.1`) is one component. Signs for supply voltages and ground aren't components.
- File endings: `.sch` and `.brd` belong to several programs. The contents show which one.

### Examples: `references(cell)`

| cell | result |
|---|---|
| `R1, R2` | R1 R2 |
| `R1-R4` | R1 R2 R3 R4 |
| `C7_1; C7_2` | C7_1 C7_2 |
| `red knob` | |

# Step 3: Choose

- **A module has one document of a kind:** the document counts.
- **A module has several documents of a kind:** the program asks, as soon as a result needs them. The decision says for each document whether it counts. All documents that count are added up, because a module can be built from several boards.
- **Several modules share a folder:** the program asks, for each module.
- **A new file appears later:** the program asks again.
- **A document without components,** such as the drawing of a front panel, never counts and is never asked about.

**Why ask, and not compare names or versions:** `v2` can be a newer version or a different circuit. Whoever adds a module looks at its files anyway.

# Step 4: Work out

## What kind of thing is a component?

The program looks up the component's words in `lists/component-words.tsv`, first in the footprint's name (without its library), then in the value. When neither has a known word, the letters of the reference decide, with `lists/reference-letters.tsv`. When several words fit, the one that stands higher in the file decides.

Only whole words fit. A name is cut into words at every sign and between letters and digits: `R0805` holds the word `0805`, and `C120641` doesn't hold `1206`.

| Kind | What it is |
|---|---|
| `part` | resistor, capacitor, SMD chip and so on |
| `chip` | THT chip in a DIP or SIP package, or its socket |
| `transistor` | THT transistor or regulator, such as TO-92 |
| `panel hardware` | jack, pot, switch, LED, display, connector, pin header |
| `accessory` | knob, screw, heatsink, ready-made plug-in board |
| `wire pad` | anything with exactly one pad |
| `not a component` | hole, logo, test point, anything without pads |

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

The answer comes from the documents that count. The kinds of document are asked in this order until one gives an answer: board, iBOM, BOM, schematic, gerbers.

| When | Answer |
|---|---|
| something is SMD, and there is a THT chip or more than 5 THT parts | `both` |
| something is SMD | `SMD` |
| something is soldered, and nothing is SMD | `THT` |

- **Transistors and panel hardware** never count as THT parts (d, 2026-09-26). But an SMD LED does make a module `SMD`.
- **Accessories, wire pads and things that aren't components** are left out.
- **Unknown components:** the answer only stands when it would be the same whatever they are. Otherwise it is blank, and the program reports the components.
- **A board with only panel hardware** gives no answer when another document of the module names parts.
- **Gerbers** can only give the answer `THT`.

The answer goes to `data/modules.tsv`: `components`, `comp_conf` and the evidence in `comp_basis`. The website reads the numbers in `comp_basis`, so its form stays as it is.

**A changed answer is not shown at once** (d, 2026-12-23). The program writes it to `data/components/provisional.tsv`. An agent finds out whether it is an improvement or a mistake, and records the reason. Until then the current answer stays.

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

`data/part-observations.tsv`. One line for each group of equal components of one document. All documents are in the table, and each line says whether its document counts. Order numbers go into the column of their shop, with `lists/field-names.tsv`.

## Generated BOM

`data/derived-boms/<module>.tsv`, for every module without a BOM that the program can open.

- It is made from the board. Without a board, it is made from the schematic.
- When a board and its schematic differ, two BOMs are made, one from each. Both carry a warning that names the differences (d, 2026-09-28).
- It lists everything that has to be bought, also panel hardware and accessories. Wire pads and components marked `not fitted` stand at the end.
- A missing value stays blank. The link to the BOM says that we made it, and from which file.

## Assembly grade

Only components with flat pads are judged. When the maker provides a placement file for the board, only the components in that file are judged.

| When | Grade |
|---|---|
| there is nothing to judge | `no-smd` |
| there is no placement file, and one can't be made from the board, because references are missing or occur twice, or because a KiCad board doesn't mark an SMD part as SMD | `needs-cleanup` |
| a component has no part number | `cpl-ready` |
| anything else | `parts-identified` |

- Part numbers of every shop and manufacturer are equal (d, 2026-09-28).
- SMD parts on the back of the board are no problem (d, 2026-09-28).
- A module with several boards gets the lowest grade.

The grades go to `data/cpl-rows.tsv`, `data/cpl-audit.tsv` and `data/cpl-shipped.tsv`. Their columns stay as they are.

# Keeping everything up to date

- `python3 data/components/update.py` does all four steps. Building the main table starts it, so nobody has to remember it.
- For everything it makes, the program saves a fingerprint of what it was made from: files, scripts, word lists and decisions. When a fingerprint changes, that one thing is made again.
- For example, a changed BOM is extracted again and its lines in the parts table are replaced. The board isn't opened, and an answer that came from the board stays.
- When a file can't be opened, the components saved earlier stay, and the program reports the file. The other modules go on.

# How this page is used

- This page is changed first, then the code. Code that does something else is a mistake.
- Examples aren't rules. They show what a rule does, and `python3 spec/components/spec_test.py` tries them on the program.
- The files in `lists/` belong to this page. When the program doesn't know a word, the word is added there.
- After a change, an agent reads the whole page and looks for contradictions.
