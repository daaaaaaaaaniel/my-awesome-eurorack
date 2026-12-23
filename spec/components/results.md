# Step 4: the results

Each result has a section of its own. All use the saved components, the documents that count, and the kinds of [counting.md](counting.md). None opens a maker's file. The words are explained in
[overview.md](overview.md).

**What must be true of every result:**

1. It can be traced to the documents it was made from.
2. It says so when it can't tell. A blank is right; a guess is wrong, because somebody orders parts by it.
3. The same saved components always give the same result.

# A. The THT/SMD answer

## A1. What it is for

d, 2026-09-26: `THT` tells a builder that no tools for SMD soldering are needed. `both` says that there is SMD soldering and a real amount of THT soldering. `SMD` says that there is very little THT soldering. **Blank** means that it
can't be told.

| What could go wrong | What prevents it |
|---|---|
| A builder without SMD tools buys a module marked THT and finds one tiny part | one flat pad anywhere is enough to rule out THT, also on panel hardware (A3) |
| The answer rests on a document that says little, while a better one is there | the kinds of document are asked in the order of how directly they show the soldering (A2) |
| The better document couldn't be opened, and nobody notices | then the program doesn't go on to a weaker one (A2) |
| A few components can't be recognised, and the answer is given as if they weren't there | it only stands if they couldn't change it (A4) |

## A2. Which documents

1. The kinds are asked in this order: **board, interactive BOM, BOM, schematic, gerbers**. The first one that settles the answer decides. All documents of that kind that count are taken together.
2. **Why this order:** a board and an interactive BOM show the pads. The interactive BOM comes second, because it is made from a board and may be older. A BOM says what is bought. A schematic says what was planned. Gerbers name no
   components.
3. **When a document of an earlier kind is `not opened` or waits for an answer to a question, later kinds aren't asked.** The answer stays as it was, or blank if there was none.

The first document that settles it isn't necessarily the best one (d, 2026-12-23). Something better is planned in [phases.md](phases.md).

## A3. The answer

Counted over these documents: **chips** (THT chip), **THT parts** (THT part), **transistors** (THT transistor), **SMD parts**, and **panel hardware**, flat and other. Everything else is ignored, also plug-in boards (d, 2026-12-22):
they go on pin headers, whatever their own pads look like.

**SMD is present** when there is an SMD part or flat panel hardware. The first line that applies decides:

| | When | Answer |
|---|---|---|
| 1 | SMD is present, with at least one chip | both |
| 2 | SMD is present, with more than 5 THT parts | both |
| 3 | SMD is present, with at least one soldered part | SMD |
| 4 | SMD is present, but only in panel hardware, and there are no soldered parts | not settled |
| 5 | SMD isn't present, and there is at least one soldered part | THT |
| 6 | only panel hardware, none of it flat, on a board or interactive BOM | THT, unless a later kind of document names a soldered part |
| 7 | anything else | not settled |

- **Why 5, and why one chip is enough** (d, 2026-09-26): a handful of THT parts is little work beside the SMD parts. A chip alone has many pins.
- **Why transistors don't decide** (d, 2026-09-26): they are quick to solder.
- **Why line 4 isn't settled:** flat panel hardware can be a large jack that anybody can solder, or a tiny LED. A question is raised.
- **Why line 6 is an answer** (d, 2026-09-26): the board shows that there is nothing to solder flat. The condition is there because the board may only carry the controls of a circuit that is drawn elsewhere.

**Gerbers** settle it in one case. There are component holes, and either there is a paste layer and every paste opening lies on a hole, or there is a mask layer and every mask opening does. Then the board has no flat pads, and the answer is
`THT`. Otherwise they settle nothing: an opening beside a hole can also be a test pad or a logo.

## A4. Components that can't be told

The answer stands only when it is the same **whatever they are**. Each can be:

| Kind | Can be |
|---|---|
| `unknown` | an SMD part or a THT part; with the reference U or IC also a chip |
| `unsure`, flat | an SMD part or flat panel hardware |
| `unsure`, not flat | a THT part or other panel hardware |

If two possibilities give different answers, this kind of document doesn't settle it, and the next is asked. When none settles it, the program lists the components that stood in the way.

### Examples: `results.answer(chips, tht, transistors, smd, flat_panel, panel, unknown, unknown_chips, unsure_flat, unsure)` (invented)

`panel` is panel hardware that isn't flat, `unknown_chips` are unknown parts with the reference U or IC, `unsure` are unsure ones that aren't flat. The document is a board, and no later kind names a soldered part. `-` means not settled.

| chips | tht | transistors | smd | flat_panel | panel | unknown | unknown_chips | unsure_flat | unsure | result | Why |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 3 | 56 | 2 | 0 | 0 | 17 | 0 | 0 | 0 | 0 | THT | |
| 0 | 4 | 0 | 42 | 0 | 31 | 0 | 0 | 0 | 0 | SMD | four THT parts are little work |
| 0 | 5 | 0 | 40 | 0 | 10 | 0 | 0 | 0 | 0 | SMD | |
| 0 | 6 | 0 | 40 | 0 | 10 | 0 | 0 | 0 | 0 | both | |
| 1 | 0 | 0 | 40 | 0 | 10 | 0 | 0 | 0 | 0 | both | one chip is enough |
| 0 | 0 | 12 | 40 | 0 | 10 | 0 | 0 | 0 | 0 | SMD | transistors don't decide |
| 0 | 3 | 0 | 0 | 2 | 10 | 0 | 0 | 0 | 0 | SMD | the flat parts are LEDs, but they need SMD soldering |
| 0 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | 0 | 0 | THT | a board with only jacks |
| 0 | 0 | 0 | 0 | 2 | 4 | 0 | 0 | 0 | 0 | - | |
| 0 | 10 | 0 | 0 | 0 | 4 | 3 | 0 | 0 | 0 | - | the three could be SMD parts |
| 0 | 2 | 0 | 40 | 0 | 4 | 3 | 0 | 0 | 0 | SMD | at most five THT parts |
| 0 | 2 | 0 | 40 | 0 | 4 | 4 | 0 | 0 | 0 | - | there could be six |
| 0 | 2 | 0 | 40 | 0 | 4 | 0 | 1 | 0 | 0 | - | it could be a chip |
| 2 | 0 | 0 | 40 | 0 | 4 | 9 | 0 | 0 | 3 | both | nothing can change that |

## A5. What is written

- In `data/modules.tsv`: the answer in `components`, how sure it is in `comp_conf`, and the evidence in `comp_basis`.
- `comp_conf` is `Stated` when a BOM says it, `Strong` when pads, footprints or gerbers show it. Without an answer it is `Weak` when there were documents that didn't settle it, and `Deferred` when there were none.
- **The evidence** is one line of text for people: the kind of document, the files that counted, the numbers of A3, and every document of that kind that didn't count, with its reason. No part of this program reads it back; it has its own
  tables. Its exact form is **to check**, because the website takes numbers and file names from it.

**An answer given by a person or an agent** is a recorded decision and goes before the program's answer. The program works out its own all the same, and lists the modules where the two differ.

# B. The parts table

**What it is for:** to find out which modules use a certain part, and what each document says about it.

| What could go wrong | What prevents it |
|---|---|
| A part can't be found, because the module's documents weren't taken in | the table is made for every module each time something changes; modules without any line are listed with the reason |
| A part of an old version is taken for a part of the module | every line says whether its document counts |
| A shop's number stands under the wrong shop | a number only goes under a shop that its field names |

1. **All extracted documents are in it,** not only those that count: an older version is still evidence about a part. Each document stays apart.
2. **Left out** are things that aren't components, and wire and test pads. Nobody looks for them.
3. **One line for each group of equal components of one document.** They are equal when everything but the reference is the same. All references are listed, in natural order: R2 before R10.

| Column | Contents |
|---|---|
| module, repo, commit | where it belongs |
| document, its kind, and the board it belongs to | the board is the document itself; for another document it is the module's counted board, if there is exactly one |
| references, how many | |
| value, footprint | as saved. When the value is blank, the name of the symbol, because it often says what it is |
| `smd` or `tht` | from the pads; blank when the document shows none |
| number of pads | flat and drilled |
| maker's name and part number; numbers of LCSC, Mouser, Digi-Key and Tayda; other suppliers | from `other`, see below |
| marks | as saved |
| counts | blank when the document counts, else the reason why not |

The names and order of the columns in `data/part-observations.tsv` are **to check** with the programs that use it.

**Suppliers.** `lists/supplier-fields.tsv` says which field names belong to which column. A number whose field names no supplier ('Part number', 'Order code') goes to 'other suppliers' together with the field's name, because it could be anybody's. A field
'Supplier part' belongs to the supplier named in the field 'Supplier' beside it. A cell that only says yes, no, or nothing known isn't a number.

# C. Generated BOMs

**What they are for:** a builder can order the parts of a module whose maker published no usable BOM.

| What could go wrong | What prevents it |
|---|---|
| Somebody takes our BOM for the maker's | every link says that it is generated, and from what |
| A part is missing, and the builder finds out while soldering | everything that has to be bought is kept, also jacks and knobs; what isn't known is said |
| Board and schematic disagree, and we choose the wrong one | then both BOMs are made, with a warning that names the differences |

## C1. Which modules

Every module with a board or schematic that counts and **no BOM of the maker that could be extracted**. When the maker's BOM is only a PDF, it is linked beside the generated one, never replaced by it (d, 2026-12-22). When a BOM of the maker is extracted later,
the generated one is removed with its link.

## C2. From which document

1. **The boards that count,** one after the other, because a board shows what is soldered.
2. **A schematic belongs to a board** when both have the same name without the ending, or when each is the only one that counts. Then they are compared:
   - **They agree:** each component also gets the fields that only the schematic has, such as part numbers.
   - **They disagree:** nothing is added, and a second BOM is made from the schematic. We can't know which one is right.
3. **Without a board:** the schematic.

This is the same for KiCad, Eagle and EasyEDA.

**They agree** when both have the same references, with the same footprint (without its library) and the same value ([counting.md](counting.md), A7). A value that only one of them gives is no difference. Neither is a jack, connector or other panel hardware whose name
differs while its footprint is the same, because makers write its purpose there; both names are shown. What the BOM leaves out isn't compared.

## C3. What is in it

- **Kept:** soldered parts, panel hardware, plug-in boards, mechanical things and unsure ones. All have to be bought.
- **Left out:** things that aren't components, test pads, and what is marked `not fitted`, `not in BOM` or `board only`.
- **Wire pads** come last, apart from the rest: something is wired there, but the file doesn't say what.
- **Nothing from outside** the module's documents. A missing value stays blank, and the link says how many are missing.
- One line for each group with the same value, footprint and other fields, in the order of the first reference. Columns: board, quantity, references, value, footprint, then every other field.

It is saved in `data/derived-boms/<module>.tsv`, the second one in `<module>-schematic.tsv`. Its link in `data/bom-links.tsv` says from which documents and commit it was made, how many parts it has, and the warning if there is one.

# D. The assembly grade

**What it is for:** could a factory solder the module's SMD parts with the maker's files, without anybody working on them first?

A factory needs three things:

| It needs | Because | Where it is |
|---|---|---|
| the bare board | something has to be soldered on | gerbers, or a board from which they can be made |
| the places | a machine has to know where each part goes | a placement file, or a board from which it can be made |
| the parts | it has to know exactly which part, not only '10k' | a part number for each SMD part, in the BOM or on the board |

| What could go wrong | What prevents it |
|---|---|
| Files for another version of the board are taken | a placement file has to have the references of the counted board (D1) |
| Hand-soldered jacks are missing from the BOM, and the module gets a bad grade | only SMD parts are judged (D2) |
| A module drawn with another program isn't graded | all boards are judged alike |

## D1. The files for a factory

- They are the module's gerbers, placement files and BOMs. Makers often put them together in a folder such as `production/` or `jlcpcb/`. **Files in one folder, or in folders inside it, belong together.** What the folder is called doesn't matter.
- **A placement file belongs to the counted board** that has at least 90% of its references. If no board has, it is for another version or variant and isn't used. A module without a board that counts keeps its placement files.
- References in the placement file that the board doesn't have are counted and shown.
- **The program records which of the three are there,** so that the website can say what is missing.

## D2. The grade

**Which parts are judged:** the SMD parts. When there is a placement file, those that are in it, because the maker chose them for the machine (d, 2026-09-28). Without one, those on the board that aren't marked `not fitted`, `not in placement file` or `board only`.

**Problems** are things somebody has to correct first: a part without a reference or number, a reference that occurs twice, a part that the drawing program would leave out of the placement file. The last can only be seen in KiCad, which exports by the mark `smd`: a
part with only flat pads and without that mark is left out. That is a difference between the programs, not between our rules.

The first line that applies decides:

| | When | Grade |
|---|---|---|
| 1 | there are no SMD parts | no SMD parts |
| 2 | there are neither gerbers nor a board; or neither a placement file nor a board; or there is a problem and no placement file | needs work |
| 3 | not every SMD part has a part number | part numbers missing |
| 4 | anything else | ready |

- **All part numbers are equal** (d, 2026-09-28): LCSC, a manufacturer's number, Mouser or Digi-Key. A factory can order from all of them or take parts that are sent in. Which kind it is, is recorded beside the grade.
- **SMD parts on the back are no problem** (d, 2026-09-28): the factory turns the board over.
- **A module with several boards** gets the lowest grade of those with SMD parts, because all of them are needed.
- **A module without a board and without a placement file** has no grade.

### Examples: `results.grade(smd_parts, with_number, problems, gerbers, placement, board)` (invented)

| smd_parts | with_number | problems | gerbers | placement | board | result |
|---|---|---|---|---|---|---|
| 0 | 0 | 0 | yes | no | yes | no SMD parts |
| 40 | 40 | 0 | yes | yes | yes | ready |
| 40 | 40 | 0 | no | no | yes | ready |
| 40 | 38 | 0 | yes | yes | yes | part numbers missing |
| 40 | 40 | 2 | no | no | yes | needs work |
| 40 | 40 | 2 | yes | yes | yes | ready |
| 40 | 40 | 0 | no | yes | no | needs work |

What is written: for each module the grade, what it rests on, the kind of part numbers, which of the three things are there, and the references that don't fit; for each board and each placement file its own numbers. The files are `data/cpl-rows.tsv`, `data/cpl-audit.tsv` and
`data/cpl-shipped.tsv`; their columns and the names of the grades are **to check** with the website.

# What can still go wrong after this step

- **The documents agree and are all wrong.** Nothing in the files shows it.
- **A module has a part that is in no document of the kind that decides,** such as a chip that is only in the BOM. The planned answer from all documents together would see it.
- **A part number is there, but it is the wrong one,** or can't be bought any more. The grade says that the files are complete, not that they are right.
