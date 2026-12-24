# Crutches: patterns that fill gaps in the specification

[spec.md](spec.md) says what counts, and why. Its rules are 'symbol-agnostic' (d, 2026-12-24). Where the alpha needs specific symbols, words or limits to recognise something, this page gives it a simple pattern. For example, `spec.md` says that only the newest version counts, and this page says how the alpha recognises a version. The patterns are 'simple solutions that are not necessarily correct but are workable and repeatable and unambiguous' (d, 2026-12-24).

- **How long this page is needed:** only during the alpha and the time before the beta (d, 2026-12-24).
- **What each entry says:** the gap that it fills, the pattern, and what the pattern gets wrong. All other shortcomings are in [phases.md](phases.md).

Capitals never matter in these patterns.

# Step 1: Find the documents

## Files that only look like documents

**Gap:** the program ignores [files that an operating system or another program has left behind](spec.md#which-files-does-the-program-look-at). It has to recognise them.

**Pattern:** macOS leaves everything in a folder called `__MACOSX`, and files whose names begin with `._`. Excel leaves files whose names begin with `~$`.

**What it gets wrong:** the leftovers of other programs count as documents. If the program can't open one of them, it looks like an unreadable document.

## iBOMs and BOMs

**Gap:** the program has to recognise [the data of a board inside a web page, and a file name that says 'BOM'](spec.md#how-does-the-program-recognise-a-document).

**Pattern:**

- **An iBOM** is an `.html` file that contains the word `pcbdata`.
- **A file name says that the file is a BOM** if it contains the letters `BOM`.

**What it gets wrong:** a BOM without references isn't recognised if its file has another name, such as `parts.csv`.

# Step 2: Extract the components

## Marks in boards, schematics and iBOMs

**Gap:** makers can [mark a component](spec.md#how-does-the-program-read-boards-schematics-and-iboms), for example as not fitted. Each file format has its own words for this.

**Pattern:**

| In the file | Mark |
|---|---|
| `dnp` in KiCad, `populate="no"` in Eagle | `not fitted` |
| `exclude_from_bom` or `in_bom no` in KiCad | `not in BOM` |
| on the list `skipped` in an iBOM | `not in BOM` |
| `exclude_from_pos_files` in KiCad | `not in placement file` |
| `board_only` in KiCad | `board only` |

A mark only counts if it is switched on. `(dnp no)` means that the component is fitted.

**What it gets wrong:** a mark that a maker writes in another way, for example as a sentence in a text field, isn't recognised.

## Encoding of a text file

**Gap:** a text file [doesn't always show its encoding](spec.md#how-does-the-program-read-boms-and-placement-files).

**Pattern:** if the file begins with the mark for UTF-16, it is read as UTF-16. Otherwise, it is read as UTF-8, and if that isn't possible, as Windows-1252.

**What it gets wrong:** in a file with another encoding, for example from China or Japan, descriptions are garbled, and so are symbols such as `Ω` and `µ`.

## Columns in a PDF or a text file

**Gap:** the program [reads BOMs in PDFs](spec.md#how-does-the-program-read-boms-and-placement-files), but a PDF only contains text at certain places on a page. It doesn't say where a column begins. The same is true of text files that separate their columns only with spaces, such as KiCad's `.pos` files.

**Pattern:**

1. The program turns a PDF into text with `pdftotext -layout`, which keeps the distances between the words. It uses a text file as it is.
2. In each line, two or more spaces separate two cells.
3. The line with the most cells shows where the columns are. If several lines have equally many, the first of them counts.
4. If another line has the same number of cells, they fill the columns in order. If it has fewer, each cell goes into the column that is nearest to it. If a cell touches several columns, it goes into the one with which it shares the most space, and if that is equal, into the left one. If two cells end up in the same column, they are joined with a space.

**What it gets wrong:**

- If only one space separates two columns, they become one. The program then doesn't recognise it, and names it in the extraction report.
- If a long cell goes over several lines, each line becomes a row of its own. Some components are then there without their value or package, or are counted twice.
- If a PDF contains several different tables, their columns get mixed up.

## Where a table begins and ends

**Gap:** the program has to find [the row with the headings, and the end of a table](spec.md#how-does-the-program-read-boms-and-placement-files).

**Pattern:**

- **Headings:** the row that contains the most known headings. If several rows contain equally many, the first of them counts. If no row contains any, the table has no headings.
- **Beginning:** the row below the headings, or the first row if there are none.
- **End:** an `.html` or `.md` file shows by itself where each table ends. Every other file, and each sheet of a spreadsheet, counts as one table, even with empty rows in between.

**What it gets wrong:**

- When a table has no headings, a row that happens to contain a word from `field-names.tsv` is taken for the headings.
- If a sheet contains several tables with different columns, they get mixed up.

## Forms of values and quantities

**Gap:** the program recognises values [by their prefix or unit, and only in the rows for resistors, capacitors and inductors](spec.md#how-does-the-program-read-boms-and-placement-files). It needs to know how makers write them.

**Pattern:**

- **Prefixes:** p, n, u, µ, m, k, M and G.
- **Units:** Ω, which can also be written as `R` or `ohm`, F, H and Hz.
- **Units of tolerance, voltage and power:** %, V and W.
- **Decimal point:** a point or a comma. The prefix or the unit can also stand in its place, as in `4k7`.
- **Rows for resistors, capacitors and inductors:** those whose references have the letters `R`, `C` or `L`, and no other letters.
- **Quantities:** an `x` can stand beside the number, as in `x16` or `2x`.

**What it gets wrong:** a cell that contains more than the value, such as `10k 1%`, doesn't have this form. If most cells are like this, the program can only recognise the column by its heading.

## Limits for the columns of a table

**Gap:** the program recognises a column [by the form of its cells](spec.md#how-does-the-program-read-boms-and-placement-files). It uses a form if most cells have it, and in a column of references, hardly any reference occurs twice. A reference is letters and a number, but the names of many parts look the same. Nobody knows yet which limits are right.

**Pattern:**

- **'Most cells'** means more than half of them.
- **'Hardly any'** means at most one in ten references of the column. If `R1` is there twice, that is one repeat.
- **The number in a reference** has at most three digits. This only matters for recognising the column.

**What it gets wrong:**

- A short BOM in which one reference is there twice isn't recognised, because that is already more than one in ten.
- A BOM whose references mostly have four digits, such as `R1001`, isn't recognised.
- Names of parts such as `TL072` or `BC547` look like references. A column with mostly such names can be taken for the references, or isn't recognised. So a BOM that names only chips loses its values, even if the heading is 'Value'.
- If nearly half of the cells in a column have another form, the program still uses the column, and nothing points to the other cells.

## References in a row of a BOM

**Gap:** the program [counts the references in a row](spec.md#how-many-components-does-a-row-of-a-bom-stand-for). But makers also write notes into this column, or use names such as `DOWN-TRIG` that don't look like references.

**Pattern:**

1. The program removes stars, and everything in brackets.
2. It splits the rest into words, at commas, semicolons and spaces.
3. If a word is a range, such as `R1-R4` or `P_ATN1-P_ATN4`, it stands for all references in this range. Both ends need the same letters, and spaces around the hyphen don't matter.
4. If the quantity says that there are exactly as many components as words, all words are references. As long as the program is still looking for the column with the quantities, it leaves out this point.
5. Otherwise, only those words are references that have letters, then a number, and sometimes an addition, such as `R1001`, `C7_1` or `U14R`.

In boards, schematics, iBOMs and placement files, every reference stays as it is.

**What it gets wrong:**

- In a BOM without quantities, names such as `DOWN-TRIG` don't count.
- If a note in this column names a part, such as `TL072`, it counts as a reference.
- `R1-4` isn't a range, because names of parts look the same, such as `LED3-10`. The program then uses the quantity.

### Examples: `references(cell, quantity)`

| cell | quantity | result | Remark |
|---|---|---|---|
| `R1, R2` | 2 | R1 R2 | |
| `R1-R4` | | R1 R2 R3 R4 | |
| `C7_1; C7_2` | 2 | C7_1 C7_2 | |
| `D7, D8 (see R11)` | 2 | D7 D8 | |
| `DOWN-TRIG, OUT, U14R` | 3 | DOWN-TRIG OUT U14R | |
| `DOWN-TRIG, OUT, U14R` | | U14R | nothing confirms the other two |
| `R1, R2, R3` | 4 | R1 R2 R3 | both numbers are possible |
| `red knob` | 1 | | |
| `Resistors` | | | a title |

## Gerbers: layers and holes

**Gap:** the program checks whether [every opening lies on a drilled hole, and whether there are holes for components](spec.md#what-does-the-program-read-from-gerbers). For this, it has to know which file is which layer, how close is close enough, and which holes are for components. And it has to know which files belong to the same board.

**Pattern:**

- **Which files belong together:** all gerbers in one archive, also in its subfolders. Outside of archives, all in one folder. If the same layer is there more than once in an archive, each of its folders counts by itself. If it is there more than once in one folder, the gerbers show nothing.
- **Which layer a file is:** the program uses the first of these that says it.
  1. The file itself, if it has a line with `FileFunction`.
  2. The extension: `.gtp` is the paste layer of the front and `.gbp` that of the back, `.gts` is the mask layer of the front and `.gbs` that of the back.
  3. The file name. `paste` means a paste layer. `mask` means a mask layer, if the name doesn't contain `paste` too. `top`, `front` or a single `F` means the front. `bottom`, `bot`, `back` or a single `B` means the back.
- **Which files show the holes:** those with the extensions `.drl`, `.xln`, `.exc` and `.drd`.
- **When an opening lies on a hole:** if their middles are less than 0.2 mm apart.
- **Which holes are for components:** those with a diameter from 0.6 to 1.6 mm. Smaller ones only connect two layers, and larger ones are for screws, or in a front panel for jacks and pots.

**What it gets wrong:**

- Files from older versions of Eagle have other extensions, such as `.stc` for a mask layer. Some programs write the holes into a `.txt` file. Such gerbers don't lead to an answer.
- Some openings don't belong to a component, for example test points. A board that has them doesn't get the answer `THT`, even if it has no SMD components.

# Step 3: Build the parts table

The first four patterns help with [choosing the documents of a module](spec.md#which-documents-does-the-program-use-for-a-module).

## Solder stencils and front panels

**Gap:** the program leaves out solder stencils and the gerbers of front panels, but their contents don't show what they are. d, 2026-12-24, about going by the file name: 'yes that seems like the simplest solution'.

**Pattern:** spaces and punctuation marks don't matter here, so `front_plate` is the same as `frontplate`.

- **Solder stencils:** a board whose file name contains `stencil`, or gerbers whose name contains it.
- **Front panels:** gerbers whose name contains `panel`, `faceplate` or `frontplate`. The words `panelized` and `panelised` don't count, because they mean a sheet with several copies of a board.
- **What the name of gerbers is:** if all gerbers of an archive [belong together](#gerbers-layers-and-holes), the name of the archive, whatever its subfolders are called. Otherwise, the name of the folder that they are directly in. If this name is only `gerber` or `gerbers`, the name of the folder or archive above it counts. Those further up don't count, because a folder such as `panel_and_expanders` can also hold real boards. Gerbers are also left out if every single file has the word in its name.

The program never leaves out the board file of a front panel because of its name. Some makers put components on such a board, so its components decide.

**What it gets wrong:**

- A front panel with another name isn't recognised. That only matters if the panel has holes of the size for components. If the module has no other document that the program can use, its answer is then wrongly `THT`.
- The gerbers of a real board are left out if their name contains `panel` for another reason, for example `touch_panel_filter`. If the module has other gerbers, its answer can then be wrongly `THT`. Otherwise, it stays blank.

### Examples: `left_out(document)`

| document | result | Remark |
|---|---|---|
| `vca-stencil.kicad_pcb` | yes | |
| `front-panel.kicad_pcb` | no | its components decide |
| `gerbers/vca-panel.zip` | yes | also if the gerbers are in a subfolder such as `CAM/GerberFiles/` |
| `boards.zip!panel/` | yes | the folders of this archive count by themselves |
| `boards.zip!main/` | no | |
| `Panel/gerbers/` | yes | gerbers in a folder |
| `panel_and_expanders/main/` | no | |
| `vca_panelized.zip` | no | several copies of a real board |
| `touch_panel_filter/` | yes | wrong, this is a real board |

## Backups

**Gap:** the program leaves out a maker's backup if the module has the original too. It has to recognise both.

**Pattern:**

- **A backup** has `backup`, `autosave` or `-bak` in its path.
- **The original** isn't a backup and has the same file name, apart from these words and from version numbers.

**What it gets wrong:**

- When a maker has renamed a board, a backup with the old name counts as a further board.
- When a module has several backups of a board, but not the original, each of them counts as a board, unless they have version numbers.
- A new module whose board looks like a backup of a board that we have isn't reported, so nobody notices it.

## Versions

**Gap:** the program uses only the newest version of a document. It has to recognise versions, and which one is the newest.

**Pattern:**

- **What a version number is:** a number behind `v` or `rev`, such as `v2`, `rev3` or `v1.2`. Spaces and punctuation marks can stand in between, as in `Rev 2` or `rev_2`. A letter behind the number belongs to it, as in `v1b`. The `v` or `rev` stands at the beginning of a name, or behind a space or a punctuation mark. Only a dot joins two numbers, so `v2_170` is version 2 of something called `170`.
- **Which documents are versions of each other:** those whose paths are the same if we take out the version numbers with their `v` or `rev`, and the spaces and punctuation marks next to them.
- **Which version is the newest:** the one with the highest number. `v1.10` is newer than `v1.9`, `v1a` is newer than `v1`, and `v1.0` is the same as `v1`. If two documents have the same newest version, both stay. If a path has several version numbers, the first one that differs decides. A path without a version number is the oldest version, because makers usually start to number with the second one.

**What it gets wrong:**

- Old versions that are marked in another way, for example by a date, count as further boards.
- Two boards that differ only in the version number can be different circuits. Then one of them is left out.
- When two folders number the same two boards in opposite order, both boards count as old, and the module has no board.
- A new module whose board looks like an old version of a board that we have isn't reported, so nobody notices it.

### Examples: `newest(paths)`

| paths | result | Remark |
|---|---|---|
| `v1/main, v2/main` | v2/main | |
| `main, main_v2` | main_v2 | |
| `main_v1.9, main_v1.10` | main_v1.10 | |
| `main_rev3a, main_rev3b` | main_rev3b | |
| `main_v1, main_v1a` | main_v1a | |
| `Rev 2 BOM, Rev 2.02 BOM, Rev 2.023 BOM` | Rev 2.023 BOM | |
| `psu_v2_170, psu_v2_250` | psu_v2_170, psu_v2_250 | two different documents |
| `mav1, mav2` | mav1, mav2 | no version numbers |

## The same board in two files

**Gap:** the program leaves out a board if its components are already on a larger board of the module. But the two files are rarely exactly the same, for example because the maker has changed a few values in one of them.

**Pattern:** the program begins with the board that has the most components, and keeps it. Then it goes on to the next smaller board, and compares it with each larger one that it has kept. It leaves the smaller board out if both of these are true for one of them:

- At least nine in ten of its components are on the larger board, with the same reference and the same footprint.
- At least half of its components also have the same value there. No value on both boards counts as the same value.

The name of the library in a footprint doesn't matter, and each component on the larger board counts only once.

If two boards have equally many components, one that isn't new counts as the larger one. If that doesn't settle it, the one whose path comes first in the alphabet does. Things of the kind `not a component` don't count.

The limits come from a comparison of 198 modules with several boards. Boards that were drawn twice shared more than nine in ten components, and different boards fewer.

**What it gets wrong:**

- If the two files name the references, values or footprints differently, both boards count. That is usually the case if they come from two programs, such as KiCad and Eagle.
- The larger board stays, also if it is an experiment or an old version, and the smaller one is the real board. If the smaller one is new, nothing reports it.
- A board with very few components can have the same ones as a larger board by chance. Then it is left out, although the builder needs it.

### Examples: `boards_used(boards)`

| boards | result | Remark |
|---|---|---|
| `whole: R1-R20, left: R1-R10, right: R11-R20` | whole | |
| `main: R1-R20, main-new: R1-R19 C1` | main | equally many components |
| `main: R1-R20, control: R1-R10 C1-C5` | control, main | two different boards |

A reference that is on two of the boards has the same footprint and the same value on both.

## Names of libraries in footprints

**Gap:** the program ignores [the name of the library in a footprint](spec.md#how-does-the-program-find-a-word-in-a-name). It has to know which part of the footprint that is.

**Pattern:** everything before the first colon, as in KiCad. In `Resistor_SMD:R_0805`, this is `Resistor_SMD`.

**What it gets wrong:** if another program writes the library in another way, its name counts as a part of the footprint, and a word in it can mislead.

## Boards and their placement files

**Gap:** a placement file belongs to [the board whose components it names](spec.md#which-board-does-a-placement-file-belong-to). But a file and its board are rarely exactly the same, for example because the maker has changed the board since then. Nobody knows yet how much has to be the same.

**Pattern:** a placement file belongs to the board that has the most of its components, if that is more than half of them. Otherwise, the placement file of a board that we don't have would end up with another board.

**What it gets wrong:**

- When a module has two similar boards, a placement file can be given to the wrong one.
- When a board has changed a lot since its placement file was made, the file belongs to none.

# Step 4: Work out the results

## Placeholders for references

**Gap:** a component that only has a placeholder [counts as a component without a reference](spec.md#assembly-grade). The program has to recognise placeholders.

**Pattern:** a reference is a placeholder if it contains `*` or `?`, such as `REF**` or `R?`.

**What it gets wrong:** other placeholders count as references. If several components have the same one, the grade is still right, because it is the same for components with equal references.
