# Step 4: the results

This page describes the four results, one after the other. A result uses the saved components, `counting.tsv` and the kinds of component. No result opens a maker's file.

**What must be true of every result.** If a rule below breaks one of these, the rule is wrong:

1. The result can be traced to the documents from which it was made.
2. When the documents don't settle a result, the result says so. A blank is right and a guess is wrong, because somebody orders parts by the result.
3. The same saved components always give the same result.

# What each result does with a component

**Code:** `results.USE`

The marks of a component are looked up first, then its kind. In the table, `no` means that the result leaves the component out, and `perhaps` means that nobody knows whether the component is soldered: the result must be the same with and without it. `flat` means: yes, if the component has a flat pad. `apart` means that the
component stands at the end of the BOM, apart from the rest.

| Kind or mark | THT/SMD answer | Parts table | Generated BOM | Assembly grade |
|---|---|---|---|---|
| `SMD part` | as SMD part | yes | yes | yes |
| `THT chip` | as chip | yes | yes | no |
| `THT transistor` | as transistor | yes | yes | no |
| `THT part` | as THT part | yes | yes | no |
| `unknown` | can be an SMD part, THT part or transistor; with the reference U or IC also a chip | yes | yes | no |
| `unsure` | with a flat pad: can be panel hardware or an SMD part. Without: can be panel hardware or a THT part | yes | yes | flat |
| `panel hardware` | as panel hardware | yes | yes | flat |
| `display` | as panel hardware | yes | yes | flat |
| `plug-in board` | no | yes | yes | no |
| `mechanical` | no | yes | yes | no |
| `wire pad` | no | no | apart | no |
| `test pad` | no | no | no | no |
| `not a component` | no | no | no | no |
| `not fitted` | perhaps | yes | apart | no |
| `not in BOM` | perhaps | yes | no | no |
| `not in placement file` | yes | yes | yes | no |
| `board only` | perhaps | yes | no | no |
| `not in schematic` | perhaps | yes | yes | yes |

**Why:**

- *Panel hardware* is counted by itself in the THT/SMD answer. Nearly every module has panel hardware, so panel hardware doesn't tell a builder how one module differs from another (d).
- *A plug-in board* goes on with pin headers, whatever its own pads look like (d, 2026-12-22).
- *A wire pad* shows that something is wired there and may have to be bought, but not what.
- *`not fitted`* can mean 'not needed', or 'the factory leaves this out, and the builder solders it'. Some makers mark all jacks and pots that way.
- *The parts table* shows every component that somebody could look for, whatever its marks are.

# The THT/SMD answer

d, 2026-09-26: `THT` tells a builder that no tools for SMD soldering are needed. `both` says that there is SMD soldering and a real amount of THT soldering. `SMD` says that there is very little THT soldering. **Blank** means that the documents don't settle the answer.

## Which documents are asked

**Code:** `answer.documents`

The kinds of document are asked in this order: **board, interactive BOM, BOM, schematic, gerbers**. A board and an interactive BOM show the pads, and the interactive BOM may be older than the board. A BOM says what is bought, a schematic what was planned. Gerbers name no components.

| When | Then | Why |
|---|---|---|
| a document of this kind has the state `question` or `not there`, or `question` in the column `counts` of `counting.tsv` | the answer isn't settled, and no later kind is asked | this document may be usable soon, and a weaker kind of document could give another answer |
| documents of this kind count, and `answer.answer` or `answer.gerbers` settles the answer | the answer is settled | the first kind that settles the answer isn't necessarily the best (d, 2026-12-23); the plans are in [phases.md](phases.md) |
| this kind is the last one | the answer isn't settled | |
| anything else | the next kind is asked | |

## What the components say

**Code:** `answer.answer`

The rule counts the components of the documents that `answer.documents` chose. In the table, 'soldered part' means an SMD part, THT part, chip or transistor. **SMD is needed** when the documents have an SMD part, or panel hardware with a flat pad.

| When | Answer | Why |
|---|---|---|
| SMD is needed, and there is a chip | both | one chip has many pins to solder (d, 2026-09-26) |
| SMD is needed, and there are more than 5 THT parts | both | up to 5 THT parts are little work beside the SMD parts (d, 2026-09-26). Transistors aren't counted here, because they are quick to solder |
| SMD is needed, and there is a soldered part | SMD | |
| SMD is needed | not settled, and a question is raised | only panel hardware has flat pads. That can be a large jack that anybody can solder, or a tiny LED |
| there is a soldered part | THT | |
| there is panel hardware, the document is a board or interactive BOM, and no other document that counts for the module names a soldered part | THT | the board shows that nothing has to be soldered flat (d, 2026-09-26). But when another document names a soldered part, the board only carries the controls of a circuit that is drawn elsewhere |
| anything else | not settled | |

**When a component can be several things,** the answer is worked out for each possibility. When the answers differ, the answer isn't settled, and `comp_basis` names the components that caused it.

### Examples: `answer.answer(document, components, elsewhere)` (invented)

`elsewhere` says whether another document names a soldered part. `-` means not settled.

| document | components | elsewhere | result | Remark |
|---|---|---|---|---|
| board | `3 THT chip ; 56 THT part ; 2 THT transistor ; 17 panel hardware` | no | THT | |
| board | `42 SMD part ; 4 THT part ; 31 panel hardware` | no | SMD | |
| board | `40 SMD part ; 5 THT part` | no | SMD | |
| board | `40 SMD part ; 6 THT part` | no | both | |
| board | `40 SMD part ; 1 THT chip` | no | both | |
| board | `40 SMD part ; 12 THT transistor` | no | SMD | |
| board | `3 THT part ; 2 flat panel hardware` | no | SMD | two tiny LEDs need SMD soldering |
| board | `4 panel hardware` | no | THT | a board with only jacks |
| board | `4 panel hardware` | yes | - | the circuit is elsewhere |
| board | `2 flat panel hardware ; 4 panel hardware` | no | - | |
| BOM | `10 THT part ; 3 unknown` | no | - | the three could be SMD parts |
| BOM | `40 SMD part ; 2 THT part ; 3 unknown` | no | SMD | |
| BOM | `40 SMD part ; 2 THT part ; 4 unknown` | no | - | there could be six THT parts |
| BOM | `40 SMD part ; 1 unknown chip` | no | - | |
| BOM | `40 SMD part ; 2 THT chip ; 9 unknown ; 3 unsure` | no | both | nothing can change that |
| board | `30 THT part ; 60 perhaps SMD part` | no | - | a printed size guide, or real parts |

## What gerbers say

**Code:** `answer.gerbers`

| When | Answer | Why |
|---|---|---|
| `component_holes` and `paste_layers` are more than 0, and `paste_on_holes` equals `paste_openings` | THT | the board has no flat pad |
| `component_holes` and `mask_layers` are more than 0, and `mask_on_holes` equals `mask_openings` | THT | the board has no flat pad |
| anything else | not settled | an opening beside a hole can also be a test pad or a logo |

## What is written

**Code:** `answer.write`

The answer is written in three columns of `data/modules.tsv`. An answer in a recorded decision goes before the program's own answer.

`components` holds the answer, or a blank when the answer isn't settled. `comp_conf` says how sure the answer is:

| When the answer | `comp_conf` | Why |
|---|---|---|
| comes from a recorded decision, or was settled by a BOM | `Stated` | a person wrote it down |
| was settled by another kind of document | `Strong` | the drawing shows it |
| isn't settled, and a document counts for the module | `Weak` | |
| anything else | `Deferred` | there is nothing to go by yet |

`comp_basis` is the evidence, one line of text:

| When | `comp_basis` |
|---|---|
| a recorded decision gives the answer | the reason in the decision |
| a board, interactive BOM, BOM or schematic settled the answer | the text described under 'The numbers in `comp_basis`' |
| gerbers settled the answer | `gerbers (files=<number>: <file names>): <n> component holes, every opening lies on a hole` |
| the module has a document that counts, or a question | `not settled: `, and then for each kind of document that was asked the components or questions that prevented an answer |
| anything else | `no document names components` |

**The numbers in `comp_basis`.** The website reads the numbers and file names from this text:

`<source> (files=<number>: <file names, separated by commas>): smd=<n> tht_passive=<n> tht_to=<n> tht_ic=<n> (panel excluded) smd_ic=<n> panel=<n>; not counted: <file name> (<reason>), ...`

| In this text | stands for |
|---|---|
| `<source>` | `kicad footprints`, `eagle packages` or `easyeda pcb json` for a board, by the field `made_with`; `ibom pads`; `BOM`; `schematic` |
| `smd`, `tht_passive`, `tht_to`, `tht_ic`, `panel` | the SMD parts, THT parts, transistors, chips and panel hardware |
| `smd_ic` | the SMD parts with the reference U or IC |

# The parts table

The parts table shows which modules use a certain part, and what each document says about that part. The file is `data/part-observations.tsv`.

## The lines

**Code:** `parts_table.lines`

- **All extracted documents are in the parts table,** also documents that don't count, because an older version is still evidence about a part. Components of different documents are never put together.
- **One line for each group of equal components of one document.** Components are equal when all saved fields but `ref` are the same.
- **References are in natural order:** R2 before R10.

## Names: columns of the parts table

| Name | Holds |
|---|---|
| `row_id`, `repo`, `sha` | the module, its repo and the commit |
| `source_type` | `kicad`, `eagle` or `easyeda-pcb` for a board; `kicad-sch`, `eagle-sch` or `easyeda-sch` for a schematic; `ibom`; `bom`; `placement` |
| `source_file` | the document |
| `board` | for a board: the document itself. For any other document: the board that counts for the module, if exactly one does |
| `refs`, `qty` | the references, and how many components |
| `value` | the value. When the value is blank: the name of the symbol, because a symbol's name often says what the component is |
| `footprint` | the footprint |
| `mount`, `pads` | `smd` when there is a flat pad, else `tht`; and the number of flat and drilled pads. Blank when the document shows none |
| `manufacturer`, `mpn` | the company that makes the part, and the company's number for the part |
| `lcsc`, `mouser`, `digikey`, `tayda` | the order number at LCSC, Mouser, Digi-Key or Tayda |
| `other_supplier` | any other order number, with the name of its field |
| `not_fitted` | the marks |
| `superseded` | blank when the document counts, else the reason why not |

## Which number goes in which column

**Code:** `parts_table.supplier`

The rule looks at one field that was saved in `other`. `BOM_` at the beginning of a field's name is ignored, because EasyEDA adds it.

| When | Column | Why |
|---|---|---|
| the text of the field is one of the words for `yes` or `no` in `lists/words-in-cells.tsv`, or has neither letters nor digits | none | the text isn't an order number |
| the field is called 'Supplier part', and the same component has a field 'Supplier' that names a shop | the column of the shop in the field 'Supplier' | |
| `lists/supplier-fields.tsv` has the field's name | the column in `lists/supplier-fields.tsv` | a number goes under a shop only when its field names that shop |
| anything else | none | |

# Generated BOMs

Generated BOMs are for builders who want to order the parts of a module whose maker published no usable BOM.

## Which modules get one

**Code:** `generated_boms.modules`

| When | Generated BOM | Why |
|---|---|---|
| a BOM of the maker counts for the module | none. A BOM generated earlier is removed together with its link | the maker's BOM is better than ours |
| neither a board nor a schematic counts for the module | none | |
| anything else | one. When the maker has a BOM that no script can open, such as a PDF, both are linked | our BOM never replaces the maker's (d, 2026-12-22) |

## From which document

**Code:** `generated_boms.sources`

| When | It is made from | Why |
|---|---|---|
| no board counts for the module | the schematic | |
| the board has no schematic of its own | the board | a board shows what is soldered |
| `generated_boms.agree` finds no difference between the board and its own schematic | the board. Each component also gets the fields that only the schematic has, such as part numbers | |
| anything else | two BOMs are made, one from the board and one from the schematic. Both links carry a warning that names the differences | nobody knows which of the two is right |

A schematic is **the board's own** when the board and the schematic have the same name without the ending, or when only one board and one schematic count for the module. When several boards count, the BOM lists them one after the other.

## Do board and schematic agree?

**Code:** `generated_boms.agree`

The rule compares the components with the same reference. Only components for which the [table of uses](#what-each-result-does-with-a-component) says `yes` for the generated BOM are compared.

| When | The components are | Why |
|---|---|---|
| only the board or only the schematic has a component with this reference | different | |
| both name a footprint, and the own names of the footprints differ | different | the library is ignored, because the same shape can be in several libraries |
| the board or the schematic gives no value | the same | |
| `values.same` says that the values are the same | the same | |
| the component is panel hardware | the same, and the BOM shows both values | makers write the purpose of a jack or pot where its value belongs |
| anything else | different | |

## What a generated BOM looks like

**Code:** `generated_boms.write`

- `data/derived-boms/<module>.tsv`, and for a second one `<module>-schematic.tsv`. Columns: `board`, `qty`, `references`, `value`, `footprint`, then every other field.
- One line for each group with the same value, footprint and other fields, in the order of the first reference. Wire pads come last.
- **Nothing from outside** the module's documents. A missing value stays blank.
- **Its link in `data/bom-links.tsv`** is of the kind `generated from board` or `generated from schematic`. The link's text names the documents and the commit, the number of parts, the number of missing values, and the warning, if there is one. **Why:** nobody should take a generated BOM for the maker's BOM.

# The assembly grade

The assembly grade says whether a factory could solder the SMD parts of a module with the maker's files, without anybody working on the files first. A factory needs the bare board, the place of each part, and a part number for each part. **A part number** is any text that `parts_table.supplier` puts into a column other than `manufacturer`.

## The files for a factory

**Code:** `grade.files`

The files for a factory are the module's gerbers, placement files and BOMs. When they are in one folder, or in folders inside one folder, they belong together, whatever that folder is called.

| When the placement file | It is | Why |
|---|---|---|
| has at least 90% of its references on a board that counts for the module | used for that board. The report and `cpl-shipped.tsv` give the number of references that aren't on the board | |
| belongs to a module without a board that counts | used by itself | |
| anything else | not used | the placement file was made for another version |

## Which parts are judged

**Code:** `grade.judged`

| When | Judged are | Why |
|---|---|---|
| a placement file is used for the board | the components in the placement file that have a flat pad on the board, or that the board or BOM calls SMD | the maker chose these components for the machine (d, 2026-09-28) |
| anything else | the components of the board for which the [table of uses](#what-each-result-does-with-a-component) says `yes` or `flat` for the assembly grade | |

## Problems

**Code:** `grade.problems`

A judged component has a problem in each of these cases:

- The component has no reference, or a reference without a number.
- Another component of the board has the same reference.
- The component is on a KiCad board and has only flat pads, and its field `mounting` isn't `SMD`. **Why only KiCad:** KiCad leaves such a component out when it writes a placement file. Eagle and EasyEDA go by the pads.

## Names: grades

| Name | Meaning |
|---|---|
| `parts-identified` | the files are complete |
| `cpl-ready` | the board can be soldered, but somebody has to find out which parts are meant |
| `needs-cleanup` | somebody has to work on the files first |
| `no-smd` | there is nothing for the factory to solder |

## The choice

**Code:** `grade.grade`

| When | Grade | Why |
|---|---|---|
| the module has neither a board that counts nor a placement file | blank | |
| no component is judged | `no-smd` | |
| the module has neither gerbers nor a board that counts | `needs-cleanup` | gerbers can be made from a board |
| no placement file is used, and a judged component has a problem | `needs-cleanup` | a placement file can only be made from a board without problems |
| a judged component has no part number | `cpl-ready` | |
| anything else | `parts-identified` | |

- **Every kind of part number is as good as any other** (d, 2026-09-28): a factory can order from any shop, or solder parts that somebody sends in.
- **SMD parts on the back are no problem** (d, 2026-09-28): the factory turns the board over.
- **When a module has several boards,** each board gets a grade. The module gets the lowest of these grades, because all boards are needed. From low to high: `needs-cleanup`, `cpl-ready`, `parts-identified`. Boards with `no-smd` are only used when all boards have `no-smd`.

### Examples: `grade.grade(judged, with_number, problems, gerbers, placement, board)` (invented)

| judged | with_number | problems | gerbers | placement | board | result |
|---|---|---|---|---|---|---|
| 0 | 0 | 0 | yes | no | yes | no-smd |
| 40 | 40 | 0 | yes | yes | yes | parts-identified |
| 40 | 40 | 0 | no | no | yes | parts-identified |
| 40 | 38 | 0 | yes | yes | yes | cpl-ready |
| 40 | 40 | 2 | no | no | yes | needs-cleanup |
| 40 | 40 | 2 | yes | yes | yes | parts-identified |
| 40 | 40 | 0 | no | yes | no | needs-cleanup |

## What is written

**Code:** `grade.write`

| File | One line for | Columns |
|---|---|---|
| `data/cpl-rows.tsv` | each module | `id`, `repo`, `module_name`, `grade`; `source` (`shipped` when `grade.judged` used a placement file, else `board`); `part_numbers` (`LCSC`, `MPN/SKU` or `mixed`); `board_grade` (the grade as if the module had no placement files); `shipped_grade` (the grade with the placement files; blank when the module has none); `shipped_refs_not_on_board` (the number from `grade.files`) |
| `data/cpl-audit.tsv` | each board | `id`, `repo`, `board`, `grade`, `smd`, `smd_with_pn`, `smd_with_lcsc`, `back_side_smd`, `kicad_version`, `issues`, `issue_footprints` |
| `data/cpl-shipped.tsv` | each module with placement files | `id`, `repo`, `placement_files`, `placed_refs`, `sides`, `bom_files`, `smd_with_lcsc`, `smd_with_pn`, `refs_not_on_board`, `grade`, `part_numbers` |

# What the results don't notice

- That a module's documents agree and are all wrong.
- A part that is missing in the kind of document that decided, such as a chip that is only in the BOM.
- That a part number is the wrong one, or can't be bought any more.
