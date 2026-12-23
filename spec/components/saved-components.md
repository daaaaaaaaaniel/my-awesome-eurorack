# Step 2: what is saved

This page explains the form in which the extraction saves what it finds. How each kind of document is extracted is in [extraction.md](extraction.md). The words are explained in [overview.md](overview.md).

## 1. What must be true

1. Everything a document says about a component can be found again in what is saved, or this page says why it is left out.
2. Nothing is saved that the document doesn't say.
3. For every saved component it can be seen which document it comes from.
4. Not known, nothing there, and something went wrong look different.
5. The same document always gives the same bytes. Otherwise nobody can see what really changed.

## 2. What could go wrong

| What could go wrong | What prevents it |
|---|---|
| A blank is read as zero, or as 'the maker has none' | this page says for each field what a blank means; failures are saved with the document (section 5) |
| A field that we didn't foresee is lost | everything without a field of its own goes to `other` under the maker's name for it (section 8) |
| Somebody 'improves' a value while saving it | values are kept as written (section 6). Comparing them is done later |
| One line of a BOM stands for four components, and they are counted as one | the line is split by reference, and its number and quantity are kept (section 6) |
| Two people update different modules and their work collides | one file for each repo (section 3) |

## 3. Where it is saved

| File | Holds |
|---|---|
| `data/components/documents.tsv` | one line for every file that was opened or should have been |
| `data/components/saved/<owner>_<repo>.tsv` | the components of all documents of one repo, one line for each component |

- **In the repository,** so that every copy of the project has them, and git shows exactly which components a change affected.
- **One line for each component,** not for each group of equal ones. Putting them together is a calculation, and each result needs another one.
- **Form:** text in UTF-8, fields separated by tabs, a heading line, lines ending in a line feed. A field that holds a double quote is put in quotes, and its quotes are doubled.
- **Order:** documents by repo and path; components in the order in which the document has them.
- **The time of the run isn't saved,** as it would make every run look like a change.

## 4. Fields of a document

| Field | Meaning | Blank means |
|---|---|---|
| `doc` | the document's own number: the first 10 characters of the SHA-1 of `<repo>/<path>`. It is worked out, not handed out, so two people never give the same number to different documents | never blank |
| `repo`, `path` | where it is. `!` marks a file inside an archive, `#` a sheet of a spreadsheet. For gerbers: the folder or archive | never blank |
| `also_opened` | other files that are part of it, such as the sub-sheets of a schematic, separated by ` ; ` | there are none |
| `commit` | the commit it was extracted from. It stays when a newer commit has the same contents | never blank |
| `fingerprint` | of its contents; for several files, of all their fingerprints in the order of their paths | the file couldn't be fetched |
| `kind` | `board`, `schematic`, `interactive BOM`, `BOM`, `placement file` or `gerbers` | not known, or no document |
| `made_with` | the program it was made with. For people; a rule may only use it with a stated reason | the document doesn't say |
| `state` | see section 5 | never blank |
| `problem` | what went wrong or is unclear, in words | nothing |
| `entries` | how many entries of the file the extraction dealt with | it wasn't extracted |
| `second_count` | how many there should be by the second count ([extraction.md](extraction.md), section 9) | there is none for this kind |
| `components` | how many components were saved | it wasn't extracted |
| `facts` | gerbers only ([extraction.md](extraction.md), section 8) | not gerbers |
| `script` | the fingerprint of everything that decides how it is extracted: script, lists, and recorded decisions about it | never blank |

### Examples: `documents.doc_number(repo, path)` (invented)

| repo | path | result |
|---|---|---|
| `somebody/filter` | `filter.kicad_pcb` | `9ce4dc8817` |
| `somebody/filter` | `production.zip!bom/filter.csv` | `5191cc7466` |

## 5. States of a document

| State | Meaning | May a result use it? |
|---|---|---|
| `extracted` | everything in it was dealt with | yes |
| `empty` | it was understood and holds no components, such as a board nobody has drawn yet | there is nothing to use |
| `question` | it can be understood in more than one way, or the second count differs. What was found is saved | not until the question is answered |
| `not opened` | it should have been, but couldn't: missing, damaged, a password, an unknown form | no |
| `no document` | its contents show that it names no components | no |

## 6. Fields of a component

**Everything is saved as the document writes it.** Only spaces are changed, because nobody can see them: those at both ends are removed, and a tab, a line break or several spaces in a row become one space.

| Field | Meaning | Blank means | Why it is saved |
|---|---|---|---|
| `doc` | the document it is in | never blank | point 3 above |
| `ref` | the reference: `R11` | none is given | it connects the same component in different documents |
| `value` | the value: `470R` | none is given | what to buy |
| `footprint` | the shape it is soldered to, as `library:name`; in a BOM what its column for that says | none is given | how it is soldered |
| `symbol` | schematic: the drawing used for it, as `library:name` | not a schematic, or none given | it can say what the component is when the value doesn't |
| `flat` | number of flat pads | the document doesn't show pads. `0` means that it does and there are none | an SMD part is soldered on these |
| `drilled` | number of pads with a hole and copper | as for `flat` | a THT part is soldered in these |
| `bare_holes` | number of holes without copper | as for `flat` | it tells a hole for a screw from a component |
| `contacts` | number of flat contacts that aren't soldered, such as the edge of a plug-in board | as for `flat` | so that they aren't taken for flat pads |
| `side` | `top` or `bottom` | the document doesn't say | a factory needs it |
| `mounting` | `SMD` or `THT`, when the document says so in words | it doesn't say. It is never worked out from the pads | for documents without pads |
| `marks` | see section 7, separated by `, ` | none | the maker's own word on whether it is needed |
| `linked` | `yes` or `no`: does the board say that it belongs to a component in the schematic? | this kind of file can't say it | a component that only exists on the board can be an aid the maker drew there, such as a printed size guide |
| `bom_line` | the number of its line in the BOM. Components from one line share it | not a BOM | to see what the maker wrote together |
| `quantity` | the quantity written on that line. It is for the whole line and is repeated on each of its components | none is written | to see whether it fits the references |
| `other` | all other fields, see section 8 | none | point 1 above |

**How many components a line stands for.** One, when it has a reference. A BOM line without references is saved once and stands for its `quantity`, or for 1 when there is none. When the references and the quantity of a line disagree, both are
saved and the references count, because they can be compared with the board.

**Left out: where on the board it is, and how it is turned.** No result needs it, and each program measures from another point. If it is needed later, extracting everything again takes minutes.

### Example (invented)

The BOM line `R1, R2 | 2 | 10k | 0805 | Shop: 12-34` becomes two lines:

| `ref` | `value` | `footprint` | `flat` | `drilled` | `bom_line` | `quantity` | `other` |
|---|---|---|---|---|---|---|---|
| R1 | 10k | 0805 | | | 1 | 2 | Shop=12-34 |
| R2 | 10k | 0805 | | | 1 | 2 | Shop=12-34 |

## 7. Marks

| Mark | Meaning |
|---|---|
| `not fitted` | the maker says that it isn't soldered on |
| `not in BOM` | left out of the BOM on purpose |
| `not in placement file` | left out of the placement file on purpose |
| `board only` | it belongs to the board and is in no schematic, on purpose |

A mark never leads to a component being left out here. Each result says what it does with marks.

## 8. Other fields

Saved in `other` as `name=value`, separated by ` | `. The name is the maker's own.

- `|` in a name or value is written `\|`, `=` in a name `\=`, and `\` as `\\`, so that the original can always be put together again.
- An empty field is left out: it says nothing.
- A field that a drawing program fills in for its own use is left out, such as search words for its library. `lists/program-fields.tsv` has their names.

### Examples: `saved.write_other(fields)` (invented)

`fields` are written here as `name: value`, separated by ` ; `. In these tables, `\|` stands for one `|`, because a plain one would end the column.

| fields | result |
|---|---|
| `Shop: 12-34` | `Shop=12-34` |
| `MPN: AB123 ; Shop: 12-34` | `MPN=AB123 \| Shop=12-34` |
| `MPN: ; Note: 5% or better` | `Note=5% or better` |

## 9. What can still go wrong after this

- **The maker's document is wrong.** We save the mistake faithfully. It shows when documents are compared with each other.
- **A field in `other` turns out to be important** and every maker calls it something else. It is then given a field of its own, first here, and everything is extracted again.
