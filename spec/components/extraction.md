# Step 2: extraction

This step opens each document once and saves what the document says. The saved fields are described on [saved-components.md](saved-components.md). A saved field that a section of this page doesn't name stays blank.

**What must be true at the end.** If a rule below breaks one of these, the rule is wrong:

1. Every entry of a document is saved, or is left out by a rule on this page.
2. Each saved field holds what the document says in that place. Nothing is filled in, corrected or judged. Holes and logos are saved too.
3. Where a document can be understood in more than one way, somebody was asked.

# Every document

## What kind of document is it?

**Code:** `extraction.kind`

The contents of the file decide. 'Heading row' is explained at `bom.heading_row`.

| When | Kind of document | Why |
|---|---|---|
| a recorded decision names the kind of the file | the kind in the decision | |
| the file is a transcript | BOM | |
| the file begins with `(kicad_pcb`; or is XML with `<eagle` and `<board>`; or is JSON whose `docType`, at the top or in `head`, is 3 | board | these are the forms of KiCad, Eagle and EasyEDA |
| the file begins with `(kicad_sch` or `EESchema`; or is XML with `<eagle` and `<schematic>`; or is JSON whose `docType`, at the top or in `head`, is 1 or 5 | schematic | these are the forms of KiCad, Eagle and EasyEDA |
| the file is a web page with `pcbdata` | interactive BOM | |
| the file holds `%FS`, or a line `M48` | gerbers | gerber files state their number format with `%FS`, and drill files begin with `M48` |
| the file has a table with a heading row and with columns for `reference`, `x` and `y` | placement file | |
| the file has a table with a heading row | BOM | |
| the file has the treatment `drawing` | not known; the state is `can't be opened` | the file comes from a drawing program, but in a form this program doesn't know, such as an old version |
| the file's name holds `bom`, `bill of materials` or `parts list` | BOM, with the question 'which column is what?' | the maker says that the file is a BOM |
| anything else | none; the state is `no document` | most tables and texts are about something else |

## Text

**Code:** `extraction.text`

| When | Encoding | Why |
|---|---|---|
| a recorded decision names the encoding of the file | the encoding in the decision | |
| the file begins with the UTF-16 mark (byte order mark) | UTF-16 | |
| the whole file is valid UTF-8 | UTF-8 | |
| anything else | question: 'which encoding?' The kind of document stays not known | a wrong encoding gives readable but wrong text |

## Names: states of a document

| Name | Meaning |
|---|---|
| `extracted` | every entry of the document was dealt with |
| `empty` | the document is complete and holds no components, such as a board that nobody has drawn yet |
| `question` | somebody has to answer a question about the document first. The components found so far are saved |
| `can't be opened` | the file is damaged, locked, or in a form the program doesn't know |
| `not there` | the file couldn't be fetched |
| `no document` | the file was opened and names no components |

A file that isn't opened has the name of its [treatment](documents.md#names-what-may-happen-to-a-file) as its state.

## The state of a document

**Code:** `extraction.state`

| When | State | Why |
|---|---|---|
| the treatment of the file says that the file isn't opened | the name of the treatment | |
| the file couldn't be fetched | `not there` | a missing file must not look like an empty one |
| `extraction.kind` gives `no document` or `can't be opened` | the state from `extraction.kind` | |
| the file can't be opened, or its contents stop in the middle | `can't be opened` | |
| a rule on this page raised a question about the file | `question` | |
| `second_count.count` gives another number than the extraction | `question`: 'why do the counts differ?' | the extraction missed something |
| another file that belongs to the document is missing, such as a sub-sheet | `question`: 'where is the missing file?' | only a part of the document would be used |
| the document has no entries | `empty` | |
| anything else | `extracted` | |

# Boards

**Code:** `boards.extract`

One component for each footprint that is placed on the board. The first column names the saved field.

| Field | KiCad (`(kicad_pcb`) | Eagle (XML) | EasyEDA (JSON) |
|---|---|---|---|
| one entry is | a `footprint` block, before KiCad 6 a `module` block, directly under the board | an `element` | a record that begins with `LIB~` |
| `footprint` | the text after `footprint` or `module` | `library:package` | the attribute `package` |
| `ref` | property `Reference`, in older versions the text marked `reference` | `name` | the text marked `P`, except EasyEDA's own numbers (`gge12`) |
| `value` | property `Value`, in older versions the text marked `value` | `value` | the attribute `Value`, else the text marked `N` |
| `flat` | pads `smd` on a copper layer. The copper layers are those that the board's own `layers` block calls `signal`, `power`, `mixed` or `jumper`: makers rename them. `*.Cu` means all of them. A pad on no copper layer is only an opening for solder | `smd` in the package | pads on layer 1 or 2 without a hole |
| `drilled` | pads `thru_hole` | `pad` in the package | pads with a hole and copper |
| `bare_holes` | pads `np_thru_hole` | `hole` in the package | holes without copper |
| `contacts` | pads `connect` | blank | blank |
| `side` | the layer of the footprint | `bottom` when `rot` begins with `M`, else `top` | the side of the flat pads; blank when the component has no flat pads |
| `mounting` | the mark `smd` or `through_hole` | blank | blank |
| `marks` | by the table 'What KiCad says' | blank | blank |
| `other` | every other property | every `attribute` | every other attribute |

| What KiCad says | Saved mark |
|---|---|
| `dnp` | `not fitted` |
| `exclude_from_bom` | `not in BOM` |
| `exclude_from_pos_files` | `not in placement file` |
| `virtual` (before KiCad 6) | `not in BOM` and `not in placement file` |
| `board_only` | `board only` |
| the component names no place in a schematic (`path`), and more than half of the board's components with pads do | `not in schematic` |

- **Eagle:** a package is found by library and name. When the package is missing, or two packages with different pads have that library and name, the pad fields stay blank and a question is raised.
- **A footprint without a name, reference or value** is saved with blanks. A nameless hole is still a hole.

# Schematics

**Code:** `schematics.extract`

One component for each reference. A chip that is drawn as several units is one component: a field that is blank on the first unit is taken from the next unit. A schematic doesn't show pads.

| | KiCad (`(kicad_sch`, before KiCad 6 `EESchema`) | Eagle (XML) | EasyEDA (JSON) |
|---|---|---|---|
| one entry is | a placed `symbol`, not one of the library in the same file; before KiCad 6 a `$Comp` block | a `part` | a record that begins with `LIB~` |
| units of one chip | have the same reference | are one `part` | are called `U1.1`, `U1.2`; the reference is U1 |
| not a component | the reference begins with `#`: a sign for a supply, or a frame | the device has no package | there is no attribute `package` |
| `symbol` | `lib_id` | `library:deviceset` and device | the attribute `spiceSymbolName` |
| `footprint` | property `Footprint` | `library:package` of the device | the attribute `package` |
| `marks` | `in_bom no`: `not in BOM`. `dnp yes`: `not fitted` | blank | blank |
| other files | sub-sheets | none | none |

- **Sub-sheets belong to the schematic that calls them up.** The document is the one that no other schematic of the module calls up. A sub-sheet that is used three times gives its components three times, each with the reference that the schematic records for that use.
- **References without a number** (`R?`): each symbol is a component of its own, because the symbols can't be told apart.
- **Eagle's design blocks** (`moduleinst`) aren't followed. A schematic with one raises a question.

# Tables: BOMs and placement files

## Find the rows and cells

**Code:** `bom.table`

| When | Rows and cells | Why |
|---|---|---|
| the file is a spreadsheet | `data/sheets.py` gives them. A cell is what the spreadsheet shows, not its formula. Each sheet is a document of its own | |
| the file is a web page, or a text page (`.md`, `.txt`) with tables | the rows and cells of its tables. Each table is a document of its own | |
| the file's ending is `.pos` | cells are separated by spaces. A `#` at the beginning of a row is dropped | KiCad writes this form |
| anything else | cells are separated by whichever of tab, `;`, `,` and `\|` gives the same number of cells in the most rows | |

## Names: meanings of a column

| Name | The cells hold | Saved in |
|---|---|---|
| `reference` | references | `ref` |
| `quantity` | how many | `quantity` |
| `value` | the value or the name of the component | `value` |
| `footprint` | the shape | `footprint` |
| `mounting` | SMD or THT | `mounting` |
| `not fitted` | `yes` when the component isn't soldered on | the mark `not fitted`, for `yes` |
| `fitted` | `no` when the component isn't soldered on | the mark `not fitted`, for `no` |
| `side` | the side of the board | `side` |
| `x`, `y` | the place on the board | nowhere |

## The heading row

**Code:** `bom.heading_row`

The heading row is the first row of the table in which at least two cells have a meaning by `lists/headings.tsv`, one of them `reference` or `quantity`. A recorded decision can name another row.

**Why:** a table that says neither which components nor how many isn't a BOM.

## What a column means

**Code:** `bom.columns`

Anything in brackets is dropped from a heading. Then the heading is looked up in `lists/headings.tsv`, which gives it a meaning and a rank. A heading that can mean several things is there several times, with a different rank for each meaning: 'Component' can stand above references (rank 2) or above names (rank 3). The meanings are
tried in the order of their ranks.

| When | The column | Why |
|---|---|---|
| a recorded decision gives the meaning of the column | has the meaning in the decision | |
| the heading isn't in `lists/headings.tsv`, or all its meanings were refused | has no meaning. Its cells are saved in `other` under the maker's heading | |
| the meaning to be tried is `reference`, and fewer than half of the column's filled cells hold a reference | is refused this meaning; the heading's next meaning is tried | 'Reference' can also stand above a shop's order numbers. Screws have no reference, so half is enough |
| the meaning to be tried belongs already to a column with a lower rank | is refused this meaning; the heading's next meaning is tried | |
| another column has the same meaning with the same rank, and its cells differ | has no meaning, and a question is raised | |
| anything else | has the meaning to be tried | |

### Examples: `bom.columns(headings)` (invented)

As if the cells always fitted.

| headings | result |
|---|---|
| `Designator ; Qty ; Value ; Package ; Shop` | reference ; quantity ; value ; footprint ; other |
| `Ref(s) ; Quantity ; Comment` | reference ; quantity ; value |
| `Ref ; Value ; Comment` | reference ; value ; other |
| `Component ; Reference` | value ; reference |
| `Designator ; Mid X ; Mid Y ; Layer` | reference ; x ; y ; side |
| `What ; How many ; Where` | other ; other ; other |

## Names: meanings of a cell

| Name | Used in the columns |
|---|---|
| `yes`, `no` | `not fitted`, `fitted` |
| `not fitted value` | `value`. The component gets the mark `not fitted`, because some makers write 'DNP' where the value belongs |
| `SMD`, `THT` | `mounting` |
| `top`, `bottom` | `side` |

`lists/words-in-cells.tsv` gives the words for each meaning. A cell in the columns `not fitted`, `fitted`, `mounting` and `side` with any other word is saved in `other`.

## The rows below

**Code:** `bom.rows`

| When | The row | Why |
|---|---|---|
| the row has the same cells as the heading row | is left out | long BOMs repeat their headings |
| the row is a heading row with other cells | begins a new document | |
| the reference cell holds one or more references | is a BOM line. Each reference becomes one component with the fields of the row | |
| the quantity cell holds a number | is a BOM line. The row becomes one component without a reference | such as four knobs |
| anything else | is left out, and the report names the row | such as 'Resistors' above a group |

The quantity is the first whole number in the quantity cell. For example, `2x` and `2 pcs` are 2.

## References

**Code:** `bom.references`

A reference is one to eight letters or `_`, then a number, then at most one letter or `_` with a number: R11, U1A, C7_1. References in a cell are separated by commas, semicolons, slashes or spaces. Any other text in the cell is saved in `other` under the maker's heading.

| When a `-` stands between two references | It means | Why |
|---|---|---|
| the second number is higher, and the second reference has the same letters or none | all references from the first to the second | |
| anything else | only these two references | |

### Examples: `bom.references(cell)` (invented)

| cell | result |
|---|---|
| `R1,R2` | R1 R2 |
| `R1-R4` | R1 R2 R3 R4 |
| `R1-C4` | R1 C4 |
| `C7_1, C7_2` | C7_1 C7_2 |
| `C1; C2 C5` | C1 C2 C5 |
| `R1/R2 (matched)` | R1 R2 |
| `red knob` | |

## Transcripts

**Code:** `bom.transcript`

An agent copies the BOM of a PDF, a picture or a page of prose into `data/components/transcripts/<doc>.tsv`, and records the transcript as a decision in `transcripts.tsv`. `<doc>` is the number of the original. The transcript is then a BOM like any other, saved with the path and fingerprint of the original.

- The headings are the names from 'Names: meanings of a column'. A column without one of these meanings keeps the maker's heading.
- **Word for word.** Nothing is corrected, completed or explained. What can't be read is written as `[unreadable]`.
- **The agent counts the lines in the original first,** before copying.

# Interactive BOMs

**Code:** `ibom.extract`

KiCad's plug-in InteractiveHtmlBom writes a web page with the data of the whole board under the name `pcbdata`, as text or packed (LZ-String, Base64).

| Field | Taken from |
|---|---|
| one entry is | one of `footprints`, in older pages of `modules` |
| `ref` | `ref` |
| `side` | `layer`: F or B |
| `flat`, `drilled` | the number of pads of the type `smd` and `th` |
| `value`, `footprint`, `other` | `bom.fields`, under the names in the page's `config`. In older pages the rows of `bom.both`: quantity, value, footprint, references |
| `marks` | `not in BOM` when `bom.skipped` names the component |

# Gerbers

**Code:** `gerbers.extract`

All gerber files in one folder or archive are one document. Gerbers draw the bare board and name no components, so only these facts are saved:

| Fact | Meaning |
|---|---|
| `paste_layers`, `mask_layers`, `drill_files` | how many files of each layer |
| `paste_openings`, `mask_openings` | how many openings the files of this layer show |
| `paste_on_holes`, `mask_on_holes` | how many of these openings lie on a drilled hole: the centre of the opening and the centre of the hole are less than 0.2 mm apart. **Why 0.2:** the files round their numbers differently, and a flat pad is never that close to a hole |
| `component_holes` | how many holes have a diameter of 0.6 to 1.6 mm. Smaller holes connect layers, larger holes are for screws |

**Why these facts:** a flat pad needs an opening without a hole under it. So the facts can show that a board has no flat pads.

## Names: layers

| Name | A file of this layer shows |
|---|---|
| `paste` | where solder paste is printed |
| `mask` | where the copper is left uncovered |
| `drill` | the holes |

`lists/gerber-layers.tsv` gives the file endings and words for each layer. Files of other layers aren't used. A gerber or drill file that doesn't state its unit has the state `can't be opened`. **Why:** a wrong scale would put every opening beside its hole.

# The second count

**Code:** `second_count.count`

Each document is counted a second time, by a script that uses no part of the other scripts. The second count gives the number of entries that the document has.

| Document | What is counted |
|---|---|
| KiCad board | `(footprint` or `(module`, followed by a space or a new line |
| Eagle board | `<element`, followed by a space or a new line |
| KiCad schematic | `(lib_id`; before KiCad 6 `$Comp`. Once in each sheet file |
| Eagle schematic | `<part`, followed by a space or a new line |
| EasyEDA | `"LIB~` |
| interactive BOM | `"ref": "` in the unpacked data, with or without the space |
| BOM, placement file | the filled rows below the heading row |
| transcript | the number of lines the agent recorded |
| gerbers | nothing, because gerbers have no entries |

# What this step doesn't notice

- A form of entry that both counts miss.
- A column whose heading and cells both fit a meaning, although the maker meant something else, such as 'Value' above prices.
- A wrong digit in a transcript.
- Eagle's and KiCad's variants of one board, with different components fitted. Only the board as drawn is saved.
