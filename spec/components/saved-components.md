# Step 2: what is saved

This page describes the files with the saved components: what each field means, and what a blank means.

**What must be true.** If a rule below breaks one of these, the rule is wrong:

1. Everything a document says about a component can be found again, or this page says why it is left out.
2. 'The document doesn't say' and 'something went wrong' look different.
3. The same document always gives the same bytes. Otherwise nobody can see what really changed.

# The files

**Code:** `saved.write`

| File | Holds |
|---|---|
| `data/components/documents.tsv` | one line for every file of a module, except those that are treated as `no document`, `picture` or `for AI agents` |
| `data/components/saved/<owner>_<repo>.tsv` | one line for each component of all documents of a repo |

- **One line for each component,** not for each group of equal ones: putting them together is a calculation, and each result needs another one.
- **Form:** UTF-8, fields separated by tabs, a heading line, lines ending in a line feed. A field with a double quote is put in quotes, and its quotes are doubled.
- **Order:** documents by repo and path; components in the order of the document.
- **The time of the run isn't saved.** It would make every run look like a change.

# Fields of a document

**Code:** `saved.DOCUMENT_FIELDS`

| Field | Meaning | Blank means |
|---|---|---|
| `doc` | the document's own number, by the next rule | never blank |
| `repo`, `path` | where the document is. `!` marks a file in an archive, `#` a sheet or table inside a file. For gerbers, the folder or archive | never blank |
| `also_opened` | other files that are part of the document, such as sub-sheets, separated by ` ; ` | the document has no other files |
| `commit` | the commit from which the document was extracted. The field stays when a newer commit has the same contents | never blank |
| `fingerprint` | the fingerprint of the document's contents. For a document of several files: the fingerprint of all their fingerprints, in the order of their paths | the document was never fetched |
| `kind` | the kind of document | not known, or no document |
| `made_with` | the program with which the document was drawn: `KiCad`, `Eagle` or `EasyEDA` | another program, or not known |
| `state` | one of the [states](extraction.md#names-states-of-a-document) | never blank |
| `problem` | the question, or what went wrong, in words | nothing |
| `entries` | how many entries the extraction saved or left out by a rule | the document wasn't extracted |
| `second_count` | how many entries the document has by `second_count.count` | this kind of document has no second count |
| `facts` | the facts of gerbers, as `name=number`, separated by spaces | not gerbers |
| `script` | the fingerprint of the scripts, word lists and decisions that were used ([updating.md](updating.md#what-everything-is-made-from)) | never blank |

## The number of a document

**Code:** `saved.doc_number`

The number is the first 10 characters of the SHA-1 of `<repo>/<path>`. **Why:** the number is worked out, not handed out, so two people never give one number to different documents.

### Examples: `saved.doc_number(repo, path)` (invented)

| repo | path | result |
|---|---|---|
| `somebody/filter` | `filter.kicad_pcb` | `9ce4dc8817` |
| `somebody/filter` | `production.zip!bom/filter.csv` | `5191cc7466` |

# Fields of a component

**Code:** `saved.COMPONENT_FIELDS`

| Field | Meaning | Blank means |
|---|---|---|
| `doc` | the number of the document that names the component | never blank |
| `ref` | the reference: `R11` | none is given |
| `value` | the value: `470R` | none is given |
| `footprint` | the shape to which the component is soldered, as `library:name`. In a BOM: the cell of the column `footprint` | none is given |
| `symbol` | the drawing that a schematic uses for the component. The symbol can say what the component is when the value doesn't | not a schematic, or none is given |
| `flat` | number of flat pads. An SMD part is soldered on these | the document doesn't show pads. `0` means that the document shows pads and this component has none |
| `drilled` | number of pads with a hole. A THT part is soldered in these | as for `flat` |
| `bare_holes` | number of holes without copper, such as for a screw | as for `flat` |
| `contacts` | number of flat contacts that aren't soldered, such as the edge of a plug-in board | as for `flat` |
| `side` | `top` or `bottom` | the document doesn't say |
| `mounting` | `SMD` or `THT`, when the document says so in words | the document doesn't say |
| `marks` | the maker's marks, separated by `, ` | none |
| `bom_line` | the number of its line in the BOM. Components of one line share it | not a BOM |
| `quantity` | the quantity of the whole BOM line, repeated on each component of the line | none is written |
| `other` | all other fields | none |

**Not saved: the place of the component on the board, and its rotation.** No result needs them, and each drawing program measures from another point.

## Names: marks

| Name | Meaning |
|---|---|
| `not fitted` | the maker says that the component isn't soldered on |
| `not in BOM` | left out of the BOM on purpose |
| `not in placement file` | left out of the placement file on purpose |
| `board only` | the component belongs only to the board, on purpose |
| `not in schematic` | the board was made from a schematic, and the component isn't in the schematic. Such a component can be an aid that the maker drew on the board, for example a printed size guide |

## How a text is saved

**Code:** `saved.clean`

A text is saved as the document writes it. Only what nobody can see is changed: spaces at both ends are removed, and a tab, a line break or several spaces in a row become one space.

## The field `other`

**Code:** `saved.write_other`

`other` holds the remaining fields of a component as `name=value`, separated by ` | `. `name` is the maker's own name for the field. `|` in a name or value is written `\|`, `=` in a name `\=`, and `\` as `\\`, so that the original can be put together again.

| When | The field is | Why |
|---|---|---|
| the field is empty | left out | an empty field says nothing |
| the field's name is in `lists/program-fields.tsv` | left out | a drawing program filled in the field for its own use |
| anything else | saved | nobody knows yet which fields will matter |

### Examples: `saved.write_other(fields)` (invented)

`fields` are written here as `name: value`, separated by ` ; `. In a table of these pages, `\|` stands for one `|`.

| fields | result |
|---|---|
| `Shop: 12-34` | `Shop=12-34` |
| `MPN: AB123 ; Shop: 12-34` | `MPN=AB123 \| Shop=12-34` |
| `MPN: ; Note: 5% or better` | `Note=5% or better` |

# Example: Performance VCO (p222)

The board and the BOM disagree about R11, and U1 and U2 are swapped. Both are saved as they are:

| Document | `ref` | `value` | `footprint` | `flat` | `drilled` |
|---|---|---|---|---|---|
| `LMNC VCO - v1.2.brd` | R11 | 470R | rcl:0207/10 | 0 | 2 |
| `LMNC VCO - v1.2.brd` | U1 | TL072CP | TL072CP:DIP254P762X508-8 | 0 | 8 |
| `LMNC VCO - v1.2.brd` | U2 | TL074CN | TL074CN:DIP254P762X508-14 | 0 | 14 |
| `Performance VCO BOM.xlsx` | R11 | 470K | | | |
| `Performance VCO BOM.xlsx` | U1 | TL074 | | | |
| `Performance VCO BOM.xlsx` | U2 | TL072 | | | |
