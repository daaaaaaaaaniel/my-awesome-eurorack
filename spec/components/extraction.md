# Step 2: extraction

This page says how each kind of document is opened and what is taken from it. The fields are explained in [saved-components.md](saved-components.md), the other words in [overview.md](overview.md).

The tables that say where something is in a file rest on general knowledge of these formats. They are **to check** against real files before the script for that kind is written.

## 1. What must be true when this step is done

1. Every entry of a document was dealt with: saved, or left out by a rule on this page.
2. Each field holds what the document says there, and nothing from anywhere else.
3. Where a document can be understood in more than one way, somebody was asked. The script didn't choose.
4. The result doesn't depend on which other documents were extracted before.

## 2. What could go wrong

| What could go wrong | What prevents it |
|---|---|
| An entry has a form that the script doesn't expect, and is skipped | every document is counted a second time (section 9) |
| A drawing program changes its file format | the same: the counts differ, or no entry is found although the file isn't empty |
| Text is read in the wrong encoding, and values become nonsense | a file whose encoding isn't certain raises a question (section 3) |
| A column of a BOM is taken for something else | the heading and the cells both have to fit; otherwise it is a question (section 6) |
| Half of a document is missing, such as a sub-sheet | the state is `question` and the problem names the missing file |
| A web page or settings file is taken for a BOM | it needs a heading row with the right meanings (section 6) |

## 3. Rules for every document

- **Record, don't judge.** Holes, logos and test pads are saved too. What they are is decided in step 3, where the rule can be changed without opening the file again.
- **Never fill in.** A field that isn't given stays blank.
- **When the contents don't fit the ending,** the contents decide, if the program knows them. Otherwise the state is `not opened`, and the problem says what the file looks like.
- **Encoding:** UTF-8, or UTF-16 when the file begins with the mark for it. Anything else is a question ('which encoding?'), because every wrong guess gives readable but wrong text.
- **A file that opens but has no entries** is `empty` only when its form is known and complete. A file that stops in the middle is `not opened`.

## 4. Boards

**One component for each footprint placed on the board.**

| Field | KiCad (`.kicad_pcb`) | Eagle (`.brd`, XML) | EasyEDA (`.json`, a board has `docType` 3) |
|---|---|---|---|
| one entry is | a `footprint` block, before KiCad 6 a `module` block | an `element` | a record that begins with `LIB~` |
| `footprint` | the text after `footprint` or `module`, in full | `library:package` | the attribute `package` |
| `ref` | property `Reference`, before KiCad 7 the text marked `reference` | `name` | the text marked `P` |
| `value` | property `Value`, or the text marked `value` | `value` | the attribute `Value`, else the text marked `N` |
| `flat` | pads of the type `smd` on a copper layer. One only on the paste or mask layer is an opening for solder, not a pad | `smd` in the package | pads on the top or bottom layer without a hole |
| `drilled` | pads `thru_hole` | `pad` in the package | pads on all layers with a hole |
| `bare_holes` | pads `np_thru_hole` | `hole` in the package | holes without copper |
| `contacts` | pads `connect` | can't be told: blank | can't be told: blank |
| `side` | the layer of the footprint | `bottom` when the rotation is mirrored (`M`) | the side of its flat pads; blank when it has none |
| `mounting` | the mark `smd` or `through_hole` | can't be told: blank | can't be told: blank |
| `marks` | `dnp`, `exclude_from_bom`, `exclude_from_pos_files`, `board_only`; before KiCad 6 `virtual`, which means not in the BOM and not in the placement file | `populate="no"` → not fitted | none known |
| `linked` | `yes` when it names its place in the schematic | can't be told: blank | can't be told: blank |
| `other` | every other property | every attribute | every other attribute |

- **A footprint without a name, a reference or a value** is saved with blanks. A nameless hole is still a hole.
- **Eagle keeps the drawing of a package apart from the element.** When it can't be found, or two libraries could be meant, the pads stay blank and the state is `question`.
- **EasyEDA gives numbers of its own** to things without a reference (`gge123`). They aren't references: blank.
- Files of older or other forms (Eagle before version 6, EasyEDA's professional edition) are `not opened`.

## 5. Schematics

**One component for each reference,** not for each symbol: a chip can be drawn as several units (U1A, U1B). It has the fields of its first unit; a field that is blank there is taken from the next unit.

- **Pads aren't shown** in a schematic: those four fields are blank. `footprint` is the one the designer chose, if any.
- **Supply symbols are left out,** the signs for +12V and ground, and so are drawing frames. They stand for a connection, not for a thing. In KiCad their reference begins with `#`; in Eagle their device has no package.
- **Without a number** (`R?`): saved as written. Each is a component of its own, because they can't be told apart.

| | KiCad (`.kicad_sch`, before KiCad 6 `.sch`) | Eagle (`.sch`, XML) | EasyEDA (`.json`, `docType` 1 or 5) |
|---|---|---|---|
| one entry is | a placed symbol; before KiCad 6 a `$Comp` block | a `part` | a record that begins with `LIB~` |
| `symbol` | the library name of the symbol | `library:deviceset` and device | the attribute `spiceSymbolName` |
| marks | `in_bom no`, `dnp yes`. `on_board no` goes to `other` | `populate="no"` | none known |
| several files | sub-sheets are files of their own | one file | one file with several sheets |

- **Sub-sheets belong to the schematic that calls them up.** The document is the file that no other schematic of the module calls up. If all are called up by another, it is a question.
- **A sub-sheet that is used three times** gives its components three times, each time with the references that the file records for that use.
- **Eagle's design blocks** (`modules`) can be used several times as well. The program doesn't follow them yet: the state is `question`.
- A schematic that is only a PDF or a picture isn't extracted.

## 6. BOMs

Makers write BOMs freely, so a script can only be sure in part. This section says how it gets as far as it can, and when it asks.

### Find the table

1. **The file becomes rows and cells.** Text: the separator is the one of tab, `;`, `,` and `|` that gives the same number of cells in the most rows. Spreadsheet: what a cell shows, not its formula. Web page: its tables.
   Text page (`.md`, `.txt`): its tables, if it has any.
2. **Each sheet and each table is looked at by itself.** When several are BOMs, each is a document.
3. **The heading row** is the first row in which at least two cells have a known meaning, and one of these is the reference or the quantity. Reason: a list that has neither can't say how many of
   something are needed, so it isn't a BOM.
4. **With columns for the reference and for both positions** it is a placement file (section 7), otherwise a BOM.
5. **When there is no heading row,** it is `no document`. But when its name holds `bom`, `bill of materials` or `parts list`, the maker says that it is a BOM, and the state is `question`: 'which column is what?'

### Recognise the columns

`lists/headings.tsv` gives headings and their meanings: `reference`, `quantity`, `value`, `footprint`, `mounting`, `not fitted`, `fitted`, `side`, `x` and `y`. A heading is compared piece by piece ([documents.md](documents.md), section 8), without
anything in brackets, and has to be the same as the entry, not only hold it. 'Resale value' isn't 'Value'.

1. **Some headings can mean several things.** 'Component' can stand above references or above names. The list gives such headings rank 2 or 3. They only count when no column of a lower rank has that meaning.
2. **The reference column must also hold references:** in at least half of its filled cells there is nothing else. Reason: 'Reference' can also stand for a shop's order number. Half is enough because screws and knobs have no reference.
3. **When two columns have the same meaning and rank** and differ, it is a question.
4. **Any other heading is no problem.** Its cells are saved in `other` under the maker's heading.

**A recorded decision goes before all this.** It says for this document which row holds the headings and what a column means.

**A reference** is one to eight letters or `_`, a number, and at most one letter: R11, U1A, LED_3.

### Examples: `bom.columns(headings)` (invented)

Headings and results are separated by ` ; `. Only the headings are looked at here, as if the cells always fitted and no two columns differed. `other` is saved under its own heading.

| headings | result |
|---|---|
| `Designator ; Qty ; Value ; Package ; Shop` | reference ; quantity ; value ; footprint ; other |
| `Ref(s) ; Quantity ; Comment` | reference ; quantity ; value |
| `Ref ; Value ; Comment` | reference ; value ; other |
| `Component ; Reference` | value ; reference |
| `Designator ; Mid X ; Mid Y ; Layer` | reference ; x ; y ; side |
| `What ; How many ; Where` | other ; other ; other |

### Take the rows

1. **A row is a BOM line when it has a reference or a quantity.** Other filled rows, such as 'Resistors' above a group, are left out. The program lists them, so that somebody can see that nothing was lost.
2. **References** are separated by commas, semicolons, slashes or spaces. **A range** (`R1-R4`) stands for all in it when both ends have the same letters and the second number is higher. Otherwise the `-` only separates two references. Other text in the cell goes to `other`.
3. **Each reference becomes one component** with the fields of its line. A line without references becomes one component that stands for its quantity.
4. **Quantity:** the first whole number in the cell, so that `2x` and `2 pcs` are 2.
5. **Not fitted:** when a column `not fitted` holds a word for yes, a column `fitted` a word for no, or the value itself says so. `lists/words-in-cells.tsv` has these words.
6. **Mounting** and **side:** the words are in the same list. A word that isn't there goes to `other`.
7. **The heading row may come again** further down: it is left out. A different heading row begins a new table in the same document.

### Examples: `bom.references(cell)` (invented)

References in the result are separated by a space.

| cell | result |
|---|---|
| `R1,R2` | R1 R2 |
| `R1-R4` | R1 R2 R3 R4 |
| `R1-C4` | R1 C4 |
| `C1; C2 C5` | C1 C2 C5 |
| `R1/R2 (matched)` | R1 R2 |
| `red knob` | |

### When a script can't open it: transcripts

An agent copies the BOM of a PDF, a picture or a page of prose into `data/components/transcripts/<doc>.tsv`.

- The headings are ours (`reference`, `quantity`, `value`, `footprint`, `mounting`), and the maker's own for everything else.
- **Word for word.** Nothing is corrected, completed or explained. What can't be read is written as `[unreadable]`.
- **Before copying,** the agent counts the lines in the original. That number is recorded and is the second count.
- The document keeps the path and fingerprint of the original. A transcript is a copy of one version: when the original changes, it isn't used any more, and a question is raised.

## 7. Placement files and interactive BOMs

**Placement file:** a table as in section 6. A `.pos` file is separated by spaces, and its headings follow a `#`. One component for each row with a reference. Value, footprint and side are saved when there is a
column for them. The files for top and bottom are two documents.

**Interactive BOM:** a web page that KiCad's plug-in InteractiveHtmlBom writes. It holds the data of the whole board under the name `pcbdata`, as text or compressed (LZ-String, Base64). Any other web page is looked at as in section 6.

| Field | Taken from |
|---|---|
| one entry is | one of `footprints` (older: `modules`) |
| `ref`, `side` | `ref`; `layer` F or B |
| `flat`, `drilled` | its pads of the type `smd` and `th` |
| `bare_holes`, `contacts` | can't be told: blank |
| `value`, `footprint`, `other` | the fields of its BOM part, under the names given in the page's settings |
| `marks` | in the list `skipped` → not in BOM |

## 8. Gerbers

All gerber files in one folder or archive are one document. They draw the bare board and name no components, so only facts are saved:

| Fact | Meaning |
|---|---|
| `paste_layers`, `paste_openings`, `paste_on_holes` | layers that show where solder paste is printed, the openings on them, and how many of those lie on a drilled hole |
| `mask_layers`, `mask_openings`, `mask_on_holes` | the same for the layers that show where the copper is left uncovered |
| `drill_files`, `component_holes` | files with holes, and holes of 0.6 to 1.6 mm |

**Why these:** a flat pad needs an opening without a hole under it. So these numbers can show that a board has no flat pads, and that is the only thing gerbers can tell about components.

- **An opening lies on a hole** when their centres are less than 0.2 mm apart. The two files round their numbers differently; a flat pad is never that close to a hole of its own. For a slot, the centre is its middle.
- **0.6 to 1.6 mm** fits the wires of common parts. Smaller holes connect layers, larger ones are for screws. (To check.)
- Which layer a file shows is told by its ending, by its name, or by what it says about itself. `lists/gerber-layers.tsv` has the endings and words. A layer that can't be told is named in `problem`.
- Units and number format are those the file states. When it states none, the state is `not opened`: a wrong scale would put every opening beside its hole.

## 9. The second count

Each document is counted again, in a way that shares nothing with the extraction. The number has to be the same as `entries`.

| Document | What is counted |
|---|---|
| KiCad board | the word `(footprint` or `(module`, followed by a space or a new line |
| Eagle board | the word `<element`, followed by a space |
| KiCad schematic | the word `(lib_id`; before KiCad 6 `$Comp`. Once in each sheet file |
| Eagle schematic | the word `<part`, followed by a space |
| EasyEDA | `LIB~` at the beginning of a record |
| interactive BOM | `"ref":` in the unpacked data |
| BOM, placement file | the filled rows below the heading row |
| transcript | the lines the agent counted in the original |
| gerbers | none |

When the numbers differ, what was found is saved, the state is `question`, and the problem gives both numbers.

## 10. What can still go wrong after this

- **Both counts miss the same thing,** for example a form that uses neither word. Then only a comparison with the module's other documents shows it.
- **A column is recognised wrongly although heading and cells fit,** for example 'Value' above prices. A person looking at a sample can see it ([tests.md](tests.md), section 3).
- **An agent makes a mistake in a transcript.** The count finds a missing line, not a wrong digit.
