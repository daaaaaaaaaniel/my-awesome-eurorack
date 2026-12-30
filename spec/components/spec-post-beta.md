# Component program: specification of the post-beta version

**This page is being worked on.** It began on 2026-12-28 as a copy of [spec-beta.md](spec-beta.md), so the two can be compared line by line. The page of the beta is an archive and doesn't change any more (d, 2026-12-28).

This page specifies the version that comes after the beta. It has the rules of the beta, with corrections of the bugs that are found. This page describes the rules. If the program needs specific symbols, words or limits for a rule, for example to recognise a version, they are usually in [crutch-post-beta.md](crutch-post-beta.md) or in a word list, and this page links to them. To build the program, you need both pages. [phases.md](phases.md) describes the versions and lists the known shortcomings of the alpha.

# Overview

Makers publish boards, schematics, BOMs and other documents for their modules. The component program reads these documents and works out which components each module is made of. For each module, it produces four results:

- **Parts table:** the components of the module, as each of its documents names them.
- **THT/SMD answer:** whether somebody who builds the module has to solder THT components, SMD components or both.
- **Generated BOM:** a BOM that the program makes from the maker's board or schematic. Only modules without a usable BOM from the maker get one.
- **Assembly grade:** for each board, whether the maker's documents show where a factory has to place each SMD component, or at least which SMD components there are.

For each local repo, the program first reads all the documents, and then works out the results for each module. A local repo is our copy of the files from one maker's repo.

## Words used on this page

| Word | Meaning |
|---|---|
| component program, the program | the program that this page specifies |
| our other scripts | the scripts that we maintain outside of the component program. For example, they download the makers' files and back them up. It isn't decided whether a program of its own, [the crawler](../crawler/spec.md), will be written for the downloading |
| local repo | our copy of the files from one maker's repo. The files don't have to be in one folder, because the repo index says where each copy is |
| repo index | our saved list of all files in one maker's repo, with a fingerprint for each, and the place of our copy. It also names files that we have no copy of, and files that don't matter for this program, such as photos |
| document | source material from a maker that names components or shows how they are soldered. Usually one file. All sheets of a schematic together are one document, and so are all gerbers in one folder or one `.zip` file. Files that the program makes are never called documents |
| module | one thing that somebody builds. Its documents are in a folder of a local repo, or are named one by one |
| component | one thing that a document names or draws for a module, such as a resistor or a jack |
| reference, value | the short code that a document gives to a component, such as `R11`, and what the component is, such as `470R` |
| board, circuit board | A board is a document, such as `main.kicad_pcb`. A circuit board is the thing itself, to which the components are soldered. Several documents can describe the same circuit board, for example a board, its schematic and its BOM |
| package | the shape of the component itself, such as `0805` or `DIP-8` |
| footprint | the shape on the circuit board that the component is soldered to. It is usually named after the package |
| flat pad, drilled pad | the metal spot where a component is soldered: on the surface of the circuit board, or around a hole |
| placement file | a document that says where each component sits on the circuit board, for a machine that places them. Also called CPL |
| paste layer, mask layer | two of the gerbers. They show where solder paste goes, and where the protective lacquer is left open |
| fingerprint | a short code that is calculated from the contents of one or more files. If the contents change, the fingerprint changes too |
| word list | a table in `spec/components/lists/` that tells the program what file extensions, headings, names or cells mean |

## What is made from what

```
documents → saved components → parts table → THT/SMD answer
                                           → generated BOMs
                                           → assembly grade
```

Each step reads only what earlier steps saved, never a later result.

| What the program saves | Made from | Not affected by |
|---|---|---|
| **Saved components:** the relevant information about the components in each document | the documents and the word lists | which module a document belongs to, and components that were only moved on the board |
| **Parts table:** the components of each module, and what each one is | the saved components, the document list, the word lists, and [what other modules show](#what-can-other-modules-show) | what the gerbers show |
| **THT/SMD answer, generated BOMs, assembly grade** | the parts table and `module-documents.tsv`, which says what the gerbers show and which documents are missing or unreadable | each other |

If something changes, the program makes only those things again that are made from it. For example, a new rule for the THT/SMD answer changes neither the saved components nor the parts table. One local repo only affects another through [the part numbers, footprints and chips](#what-can-other-modules-show) that both of them contain.

## The four steps

| Step | For each | What the program does | What it uses | What it makes |
|---|---|---|---|---|
| 1. Find (`find.py`) | local repo | finds the documents among all the files | local repo, repo index, `places.tsv`, `skips.tsv`, `agent-paths.tsv` | document list (`documents.tsv`) |
| 2. Extract (`extract.py`) | document | reads the document and saves the relevant information about its components | document list, documents | saved components (`saved/`), extraction report (`extraction-report.tsv`) |
| 3. Build the parts table (`parts_table.py`) | module | brings together the components from the module's documents, and works out what each one is | document list, saved components, extraction report | parts table (`parts-table.tsv`), `part-numbers.tsv`, `module-documents.tsv` |
| 4. Work out the results (`results.py`) | module | draws conclusions from the parts table | parts table, `module-documents.tsv`, `by-hand.tsv` | THT/SMD answers (`answers.tsv`), generated BOMs (`generated-boms/`, `generated-boms.tsv`), assembly grades (`grades.tsv`, `factory-parts.tsv`) |

The program makes everything in the last column, and writes it into its output folder. For us, this is `data/components/current/`. Every run uses this folder and brings it up to date.

Everything else comes from the input folder, except for the word lists. The input folder contains the repo index of each maker's repo and four tables. `places.tsv` says which folder or files each module has. `skips.tsv` names folders and files that don't belong to any module. `agent-paths.tsv` has patterns for files that the program never opens. `by-hand.tsv` has [the THT/SMD answers that somebody has worked out by hand](#what-if-somebody-has-worked-out-the-answer-by-hand). Our other scripts fill the input folder, but we decide ourselves what stands in `places.tsv`, `skips.tsv` and the word lists. [phases.md](phases.md#the-form-of-the-input) describes the exact form of the input.

The program works on several local repos at the same time. If it fails on one of them, it continues with the others. For the local repo that failed, the results of the last successful run stay in use. If a run is interrupted, the next run continues with the local repos that weren't finished.

## Three principles

1. **Save what is relevant, and save it unchanged.** Most of what a document contains doesn't matter for this program, and the document itself stays in the local repo. So the program saves only the fields that step 2 lists. It saves them the way the document writes them and corrects nothing.
2. **Don't guess.** If the documents don't settle a result, the program leaves it blank and records the reason. It never waits for a person to decide.
3. **Don't repeat work whose outcome can't have changed.** The program reads a document once, and all later steps use what it saved. It reads the document again only if the document has changed, or if the program itself has changed in a way that can affect what it saves from this document. It also tries every document again that it couldn't read in the last run, because the cause can have passed, for example if the computer was busy. The same holds for results: the program works out a result again only if something that the result depends on has changed.

## When information isn't there

There are five different reasons why the program can lack information for a result. Each of them needs somebody else to act. So if a result is blank or uncertain, the program says which of the five it is (d, 2026-12-23).

| Word | What it means | Example | Who can fix it | What the program does |
|---|---|---|---|---|
| missing | The file is on our saved list for that repo (the repo index), but there is no copy of it on this computer | `board.brd` | We can, by downloading it | It leaves the result blank and names the file |
| left out | It's a PDF or a picture over 20 MB, so we don't keep a copy (d, 2026-12-27) | an illustrated build guide | Nobody. That is our rule | It works without the file and names it |
| unreadable | There is a copy, but the program can't open it | an Altium board | We can, by improving the program, unless the file is damaged | It uses the next best document and names the file |
| incomplete | The program can read the document, but the document doesn't say enough for this result | a BOM without packages | Usually only the maker | It gives a result only if the result is the same in every possible case |
| not available | It isn't on our saved list | only a schematic was published | Nobody, as far as we know | It uses the documents that exist |

- **The program waits only for a missing file that it needs.** That is a board or a schematic that it would use for the result. It doesn't wait for a document that step 3 leaves out, such as an old version or an identical copy. It doesn't wait for a file in a format that it can't open either, because a copy wouldn't help. It treats such a file like an unreadable one.
- **A document that an earlier run has read counts as readable for all results,** also if its file is missing now, or if the maker has changed the file and the program can't read it any more. [Step 2](#what-if-a-document-that-was-read-before-is-now-missing-or-unreadable) has the exact rule.
- **For some missing files, nobody knows whether they are documents,** for example a `.csv` or a `.zip` file. The program doesn't wait for them. The result only names them.
- **Whether a document is incomplete depends on the result.** A BOM without packages is incomplete for the THT/SMD answer, but it can be enough to order the components. So the program never calls a document incomplete in general. It names the result that it couldn't work out and the information that it would need.
- **'Not available' doesn't mean 'never made'.** It is possible that the maker has a board but hasn't published it, or has published it somewhere else. The program can't tell the difference and doesn't claim to know.

# Step 1: Find the documents

A local repo contains many files, and most of them don't matter for this program: photos, firmware, panel files. In step 1, the program goes through the files of each local repo that has at least one of our modules. It picks out the documents and works out which modules they belong to. The outcome is the document list, `documents.tsv`. It tells step 2 which documents to read and what kind of document each one is, so that step 2 doesn't have to search. It also shows which documents are missing or unreadable, because such a document could have changed a result.

Our other scripts download the files and keep the local repos up to date. That isn't part of this program. [phases.md](phases.md) lists what the program needs from them.

This section covers which files the program looks at, how it recognises a document, which module a document belongs to, and how it notices that a document is missing or unreadable.

## Which files does the program look at?

The program looks at every file whose extension is one that documents have, such as `.csv`. For each extension, the word list `file-types.tsv` says whether the program can open such files, can't open them yet, or ignores them, and which kinds of documents they can be.

The program also looks at the files inside `.zip` files and other archives. If an archive contains another archive, it opens that one too, but none that is inside the second one. The path of a file in an archive is written with a `!`, for example `pcb.zip!main.json`. A `!` only means this behind the name of an archive, because it can also be a part of a file name. The program ignores files that an operating system or another program has left behind by itself, because they [only look like documents](crutch-post-beta.md#files-that-only-look-like-documents). The program never opens files that are addressed to AI agents, not even inside an archive (d, 2026-12-22). It recognises them by their path alone, with the patterns in `agent-paths.tsv`. The alpha leaves out modules whose documents don't come from a maker's repo.

## How does the program recognise a document?

| Document | Extensions | Results that use it |
|---|---|---|
| Board | `.kicad_pcb` (KiCad), `.brd` (Eagle), `.json` (EasyEDA) | all |
| Interactive BOM (iBOM) | `.html`, made by KiCad's iBOM plug-in | all |
| BOM | `.csv`, `.tsv`, `.xlsx`, `.xls`, `.ods`, `.txt`, `.md`, `.html`, and `.pdf` if it contains text | all |
| Schematic | `.kicad_sch` and `.sch` (KiCad), `.sch` (Eagle), `.json` (EasyEDA) | all |
| Layout drawing | `.diy` (DIY Layout Creator), for a stripboard, a perfboard or a breadboard | all |
| Placement file | `.csv`, `.tsv`, `.pos`, `.txt`, `.xlsx`, `.xls`, `.ods` | all |
| Gerbers | `.gbr`, `.gtl`, `.drl` and similar | THT/SMD answer |
| Board or schematic from another program | Altium, DipTrace, Fritzing and others | none yet. The program lists it as unreadable |

The program doesn't use pictures, or PDFs that only contain pictures, even if they show a schematic or a BOM.

Some extensions are used for only one kind of document. For example, a `.kicad_pcb` file is always a board. Other extensions are used for several kinds, or also for files that aren't documents. For example, a `.csv` file can be a BOM, a placement file or something else, and a `.pdf` file can be a BOM or a manual. For these, the program looks into the file. Step 2 explains how it finds out what the columns of a table contain.

| What the program finds in the file | What the file is |
|---|---|
| the format of a KiCad, Eagle or EasyEDA board or schematic | that board or schematic |
| the word `pcbdata`, in an `.html` file | an iBOM |
| a table with a column of references, a column for x and a column for y | a placement file |
| any other table with a column of references, or any other table in a file whose name says that it is a BOM | a BOM |
| none of these | not a document. The program notes this in the document list, so that it doesn't look into the same file again |

[crutch-post-beta.md](crutch-post-beta.md#file-names-that-say-what-a-file-is) says when the name of a file shows that it is a BOM, or that it isn't one.

## Which module does a document belong to?

The program doesn't recognise modules by itself. We decide what a module is when we add it to our list of modules (`data/modules.tsv`), and we write into `places.tsv` where its files are. So `places.tsv` is there before the program runs for the first time. It has a line for each module: the module's number in our list of modules, the local repo, and the folder of the module, its files, or both. If the files of a module are in several local repos, it has one line for each of them. Single files are named when several modules share a folder, or when a module uses a file from outside its folder. The boards and schematics inside a module's folder are named too, once somebody has decided that they belong to the module. The next section says why.

Some modules have the same hardware and only differ in their firmware. No file shows that, because they share a board just like three different circuits that are drawn on one board. So a person decides it, and `places.tsv` marks the modules that have the same hardware.

`places.tsv` and `skips.tsv` both name folders and files. For each document, the program uses the entry that fits it most closely: an entry for the file itself comes before one for its folder, and a folder comes before the folder that contains it. An archive counts as a folder here.

| Where the closest entry is | What the program does |
|---|---|
| in `places.tsv` | It notes in the document list which module the document belongs to. If several modules have this same entry, they share the document. Step 2 reads the document |
| in `skips.tsv` | It leaves the document out, because we have decided that no module needs it. If `places.tsv` has the same entry, `places.tsv` counts |
| There is none | It lists the document as belonging to no module. Step 2 doesn't read it |

Only step 1 works this out and uses `places.tsv`. All later steps read it from the document list, so they can't disagree about it.

## What if nobody has decided yet where a document belongs?

A maker can add a new module to a repo that we already have. The program sees its files only after our other scripts have fetched them, together with the newer repo index. Even then, our tables don't know this module, so without a warning nobody would notice it (d, 2026-12-24). That is why the program ends each run with a report, `report.tsv`. It lists two groups of documents:

- **Boards and schematics that belong to no module.** The program doesn't use them. The report has one line for each folder that contains some. It leaves out other documents, because a single `.csv` file rarely means a new module.
- **New boards and schematics in the folder of a module.** A board or schematic is new if it is in the folder, but `places.tsv` doesn't name it. It can be a new version, a second board of this module, or a new module, and the program can't tell which. It uses the document for the module in whose folder it is, and the results of this module name it as new. The report leaves out documents that step 3 doesn't use, such as identical copies and old versions.

This also holds for boards and schematics that are missing or unreadable. The report doesn't hold up any result. An entry disappears as soon as somebody has decided where the document belongs. The decision goes into `places.tsv` if the document belongs to a module, and into `skips.tsv` if it doesn't.

The same report names file extensions that aren't in the word list `file-types.tsv`, and local repos on which the program failed.

## How does the program notice that a document is missing or unreadable?

In every run, the program goes through the repo index. If it names a file, but there is no copy of it on this computer, the file is missing. Nobody can look into a missing file, so only its extension shows what it can be. If the extension is used for only one kind of document, the program knows what is missing. If it isn't, the program lists the file, but doesn't know whether it is a document at all. If an archive is missing and `places.tsv` names a file inside it, that file is missing too, and its own extension counts. A missing file whose extension the program ignores, such as `.jpg`, doesn't matter.

If the program can't open a document, because the document is damaged or its format isn't supported yet, the document is unreadable. The same holds if the program fails on a document for any other reason. One document never stops the program from reading the others. If a document consists of several files and one of them is missing or unreadable, the whole document is. If a schematic names a sheet that isn't in the repo index, the schematic is unreadable. A document also counts as unreadable if the program [has missed components in it](#how-does-the-program-notice-that-it-missed-a-component).

If a document is no longer in the repo index, because the maker has removed it, the program takes it off the document list. Its components disappear from the results. If a file that can't be a document, such as a photo, was added or removed, the program does nothing.

## What is in the document list?

The document list has one line for each document: the local repo, the path, the kind of document, the fingerprint, the modules that the document belongs to, if any, whether all of these modules have the same hardware, whether it is new, and whether it is readable, missing, left out or unreadable. If a document consists of several files, the line names all of them. If a file contains both a BOM and a placement file, for example on two sheets of a spreadsheet, it has two lines, one for each kind.

Sometimes only step 2 finds out that a document is damaged. Step 2 never changes the document list. If the extraction report says that a document is unreadable, steps 3 and 4 follow the extraction report.

# Step 2: Extract the components

Step 2 starts with the document list from step 1. The program goes through this list and reads one document after the other, except those that belong to no module. From each document, it takes the relevant information about the components and records it in the saved components.

This step exists so that the program has to read each document only once. All later steps work with the saved components and never open a document. So it makes no difference how many modules use a document. If we improve a rule in step 3 or 4, no document has to be read again.

In step 2, the program only records what the document says. It doesn't yet work out what kind of component something is, or which module it belongs to. That happens in step 3.

This section covers what the program saves, how it reads the different kinds of documents, and what it does if it can't read one.

## What does the program save?

The saved components of a local repo are in `saved/<owner>_<repo>.tsv`. Its lines record the document and the local repo where a component was found, but not the module that it belongs to.

From a BOM, the program saves one line for each row, because a row can already stand for several equal components, such as `R1-R4` with the quantity 4. If a row of a placement file names no position, the program leaves it out, and the extraction report says so. From all other documents, it saves one line for all components that are equal in everything except their references (d, 2026-12-25). For example, 40 equal resistors on a board become one line with 40 references.

The program only saves what one of its results needs. It doesn't save the position of a component, for example. If we need something else later, the program can read the documents again, because we keep a copy of them (d, 2026-12-25).

| Field | Example | Meaning |
|---|---|---|
| `local_repo` | `maker/synth-modules` | the local repo where the document is |
| `document` | `vca/main.kicad_pcb` | the path of the document. For a schematic with several sheets, the path of the main sheet |
| `references` | `R11, R12, R15`, or `R1-R4` from a BOM | every reference that the document names, also one that occurs twice |
| `quantity` | `4` | how many components the line stands for. In a BOM, this is the number that the maker wrote into the row |
| `value` | `470R` | |
| `footprint` | `Resistor_SMD:R_0805` | |
| `flat_pads`, `drilled_pads` | `2`, `0` | the number of pads of each type. Blank if the document doesn't show pads |
| `connected` | `yes` | `yes` if at least one pad is connected to something on the board, otherwise `no`. Blank if the document doesn't show it |
| `mounting` | `SMD` | `SMD` or `THT`, if the document says so in words |
| `marks` | `not fitted` | instructions from the maker: `not fitted`, `not in BOM`, `not in placement file`, `board only` or `optional`. Below stands how the program recognises them |
| `side` | `top` | the side of the board |
| `manufacturer`, `part_number` | `Yageo`, `RC0805FR-07470RL` | |
| `lcsc`, `mouser`, `digikey`, `tayda`, `other_order_number` | `C17710` | the order number at each shop. `other_order_number` can hold several, each with the heading of its column |
| `title` | `Resistors 0603` | the title above the component. Only from BOMs |
| `description`, `tolerance`, `voltage`, `power` | `film resistor`, `1%`, `50V`, `1/4W` | |
| `maker_notes` | `SMD transistors pre-soldered` | what the maker wrote into a column for notes, such as 'Notes' or 'Specs', or into a field for part numbers [without naming one](crutch-post-beta.md#cells-that-arent-part-numbers) |
| `notes` | `the quantity is 4, but there are 3 references` | something that the program noticed about this component while reading |

Many BOMs have other columns too, such as prices or storage places, and some makers add fields of their own to the components in a board or a schematic. The program doesn't save these. It writes their names into the extraction report, except for names that the word list `field-names.tsv` marks with `ignore`, because these never say anything about a component. If a column that was left out turns out to be useful, we add its name to the word list `field-names.tsv`, and the program reads the documents again.

The extraction report has one line for each document. It says whether the program could read the document and, if not, why. It also says which columns and fields it left out, how many rows it skipped, and what the gerbers show.

## How does the program read boards, schematics and iBOMs?

Boards, schematics, iBOMs and layout drawings have a fixed format, so the program can find each component directly. An iBOM is a web page that contains a copy of the board's data, including the pads of each component. So the program gets the same information from it as from a board. Eight things need care:

- **Files of DIY Layout Creator (`.diy`)** show how somebody builds the module without a printed circuit board. Such a layout drawing is an XML file, in which everything that is drawn has a class, such as `diylc.semiconductors.TransistorTO92`. The classes under `passive`, `semiconductors` and `electromechanical` are components. Those under `boards`, `connectivity`, `misc` and `shapes` are wires, cuts, labels and the stripboard or breadboard itself. If a file has classes under any other name, such as `tube`, the program doesn't save what belongs to them, but the extraction report names these classes, so that somebody can add them to this rule. The program saves the component's name in the file as the reference, its value as the value, and the last word of the class as the footprint, with a space before each capital letter, such as `Transistor TO92`. The components in these drawings are THT, so the field `mounting` is `THT`, unless the class contains `SMD` or `SOIC`.
- **Copper layers in KiCad:** a maker can rename them. The program takes their names from the layer table of the board.
- **Schematics with several sheets:** each sheet is a file of its own, and the main sheet names the others. A maker can use one sheet several times. Then its components exist several times too, each time with other references.
- **Chips that are drawn in several pieces,** such as `U1A` and `U1B`: together they are one component, `U1`. The file says which pieces belong together. The reference alone doesn't show it, because a component can also have the reference `U14R`.
- **Symbols for ground and supply voltages** look like components in the file, but aren't. The program doesn't save them. It recognises them by the type of the symbol and not by the name, because a connector can also be called `GND`.
- **Pads:** all pads with the same number count as one, because they are one point of the circuit. All pads without a number count as one too. If one of them is flat, they count as a flat pad. Otherwise, a front panel with two mounting holes would look like a component. Holes without copper don't count. An iBOM doesn't show the numbers, so there every pad counts. An Eagle schematic contains the footprints of its components, so it shows the pads too.
- **Connections:** a board also shows what each pad is connected to. If this is empty for all pads of a component, the component isn't connected to anything.
- **Instructions from the maker** go into the field `marks`. They only count if they are switched on, so `dnp no` isn't a mark:

  | In the file | Mark |
  |---|---|
  | `dnp` in KiCad, `populate="no"` in Eagle | `not fitted` |
  | `exclude_from_bom` or `in_bom no` in KiCad | `not in BOM` |
  | on the list `skipped` in an iBOM | `not in BOM` |
  | `exclude_from_pos_files` in KiCad | `not in placement file` |
  | `board_only` in KiCad | `board only` |
  | the word `optional`, if [it stands by itself](crutch-post-beta.md#components-that-the-maker-calls-optional) | `optional` |

### Examples: `pads(flat, drilled)`

| flat | drilled | result | Remark |
|---|---|---|---|
| `1, 2` | | 2 flat, 0 drilled | a resistor |
| | `1, 1` | 0 flat, 1 drilled | a front panel with two mounting holes |
| `1, 2, 3` | `3, 3` | 3 flat, 0 drilled | a transistor with holes in its large pad |

The inputs are the numbers of the pads.

## How does the program read BOMs and placement files?

BOMs and placement files are tables, and every maker arranges them differently. A PDF has no table at all, only text at certain places on a page, and some text files separate their columns only with spaces. [crutch-post-beta.md](crutch-post-beta.md#columns-in-a-pdf-or-a-text-file) says how the program makes a table from them. [Text files from Eagle](crutch-post-beta.md#text-files-from-eagle) always have the same columns, and some makers write [their BOM as lines](crutch-post-beta.md#boms-written-as-lines), such as `12x 330R (R1 - R12)`. If a text file doesn't show its encoding, the program [assumes one](crutch-post-beta.md#encoding-of-a-text-file) and says so in the extraction report. References and most values are readable in any case, because they only contain plain letters and digits.

The program then has to find out what each column contains:

1. **If the heading is known,** the column contains what the heading says, because the maker has written it there for this purpose. The word list `field-names.tsv` says what the known headings mean. Headings such as 'Ref. Mouser' aren't in the list, but [their words show](crutch-post-beta.md#headings-made-of-known-words) what they mean. Makers spell the same heading in different ways, such as `Part-No.` and `part no`. [crutch-post-beta.md](crutch-post-beta.md#spelling-of-headings-and-cells) says which spellings count as the same.
2. **If the heading isn't known, or if there is none,** the program looks at the cells. References, values, footprints, quantities, tolerances, voltages and powers have a typical form, such as `R1`, `10k` or `0805`. [crutch-post-beta.md](crutch-post-beta.md#forms-of-the-cells-in-a-column) describes these forms. Everything else, such as descriptions, manufacturers, part numbers, order numbers and positions, has no typical form. The program only finds it with a known heading. If a known heading has already shown where an information is, the program doesn't look for it in other columns.
3. **If the heading is unclear,** the cells count first, and then what the heading usually means. For example, some makers write 'Part' above the references, and others above a description such as 'pin header'. Below 'Details', some write packages, and others write notes. The word list `unclear-field-names.tsv` says which headings are unclear, and what they usually mean. First, the program treats such a heading as if it weren't known. If the cells don't show what the column contains, the usual meaning counts, but only if no other column already contains this information, and only if [enough cells are filled](crutch-post-beta.md#limits-for-the-columns-of-a-table). If two unclear headings mean the same, the left one counts.

Some makers write `SMD` beside single components, in a column without a heading (seen in p209). A cell that only says `SMD` or `THT` can't mean anything else. So the program uses it for its row, whatever the rest of the column contains, unless a known heading says that the column contains something else. [crutch-post-beta.md](crutch-post-beta.md#forms-of-the-cells-in-a-column) says which spellings count.

There are three exceptions. Everything is counted with references and quantities, so for these two, a heading alone isn't enough. And the form of a value is so clear that it counts more than a heading:

- **References:** the cells also have to contain references. Some makers write 'References' above a column with part numbers.
- **Quantities:** if the table has references, the quantities also have to match them. Otherwise, the column contains something else, for example the numbers of the rows.
- **Values:** if the cells have the form of values, the column contains the values, even if its heading says something else. If another column is called 'Value', but its cells don't have this form, it isn't used.

When the program looks at the cells, it follows these rules:

- **Titles and other text don't belong to the table,** so they don't show what a column contains.
- **Not every cell needs this form,** because makers also write notes or names of products into such a column. [crutch-post-beta.md](crutch-post-beta.md#limits-for-the-columns-of-a-table) says how many cells need it, and which cells the program looks at. Once the program knows what a column contains, it saves all cells of the column.
- **If several columns could contain the same information by their cells,** for example because a table without headings has two columns with values, the program uses none of them. It also doesn't use a column whose cells have two of the forms. In both cases, the cells don't settle what the column contains.

**If several known headings mean the same,** such as 'LCSC' and 'JLC', the program compares the columns row by row. If only one of them is filled, or if they say the same, it uses that. Capital letters and spaces don't matter for this, including the space that doesn't allow a line break. If they differ, it leaves the field blank. The same holds for two fields of a component on a board or in a schematic.

The extraction report names every column that wasn't used for one of these reasons, and every row in which two columns differ.

### Examples: `columns(headings, rows)`

| headings | rows | result | Remark |
|---|---|---|---|
| `Qty; Designator; MPN` | `2; R1, R2; RC0805FR-07 / 1; C1; GRM1885C1H` | quantity; reference; part number | part numbers often contain a package |
| `Designator; References` | `R1; Yageo 0805 / C1; Murata GRM1885 / U1; TL072` | reference; - | part numbers under the heading 'References' |
| `Reference; Value` | `U1; TL072 / U2; NE555 / Q1; BC547` | reference; value | |
| `Reference; Part number` | `R1; 10k / C1; 100n / U1; TL072` | reference; value | |
| `Quantity; Designator` | `1; 2 BT1, BT2 / 2; 3 C1, C5, C11 / 3; 2 C2, C6` | -; reference | a PDF in which two columns became one. The numbers under 'Quantity' only count the rows |
| | `R1, R2; 10k; 2 / C1; 100n; 1 / U1; TL072; 1` | reference; value; quantity | no headings |
| | `R1; 10k; 22k / C1; 10n; 22n` | reference; -; - | two columns with values |

A semicolon separates two columns, and ` / ` separates two rows. A `-` in the result means that the column isn't used. [crutch-post-beta.md](crutch-post-beta.md#examples-columnsheadings-rows) has more examples, for the patterns.

The address of a link can also say something about a component, for example `thin-film-resistor-axial-0-6-w` in a link to a shop. The program adds these words to the description. [crutch-post-beta.md](crutch-post-beta.md#words-in-links) says how.

The program also has to find the row with the headings, and the end of the table. [crutch-post-beta.md](crutch-post-beta.md#where-a-table-begins-and-ends) says how. If a table has no headings, the program treats every row as a row with components.

If a row has neither a reference nor a quantity, the program skips it. Such a row is usually a title, for example 'Resistors 0603'. A title is true of all components below it, up to the next title, so the program saves it with each of them. [crutch-post-beta.md](crutch-post-beta.md#titles-in-a-bom) says how it recognises titles. If every row is like this, the BOM doesn't show which components there are. The extraction report then says so, so that nobody takes it for a module without components.

A long list of references can go over several rows, most often in a PDF. The program puts these rows together again, because they are one row of the BOM. [crutch-post-beta.md](crutch-post-beta.md#lists-of-references-over-several-rows) says how it notices this.

In some PDFs, the quantity and the value stand so close together that they look like one cell, such as `5 100nF`. The program separates them, because otherwise it would save a wrong value. [crutch-post-beta.md](crutch-post-beta.md#quantities-in-the-column-with-the-values) says how it recognises such cells.

If a file contains several tables, for example a README or a spreadsheet with several sheets, the program reads each of them as a separate table. The file is a BOM if at least one of its tables is. But not every table adds something. Some are shopping lists, which name the same components again. Some programs write all components into a file twice, once one by one and once in groups. And some tables have nothing to do with components. The program leaves out all of these. Otherwise, components would count twice, or things would count that aren't components. [crutch-post-beta.md](crutch-post-beta.md#tables-that-add-nothing) says how it recognises them.

If a row names the shop in a column such as 'Supplier', its general order number, for example from a column 'Supplier Part', belongs to this shop. Some makers write the shop and the order number together into another column. [This pattern](crutch-post-beta.md#order-numbers-that-name-their-shop) recognises such cells.

Some makers write into the table that a component isn't fitted. The word list `cell-words.tsv` says which cells mean this:

- **In a column such as 'DNP' or 'Populate',** a cell can say yes or no. A yes under 'DNP' and a no under 'Populate' both mean `not fitted`.
- **Words such as `DNP` or `do not fit`** mean `not fitted` in every column. This also holds if such a word is the value of a component or stands beside it, as in `2u2 [DNP]`.
- **Words and marks such as `?`, `-` or `n/a`** count as an empty cell in every column.
- **An empty cell** says nothing, so the component counts as fitted. The same holds for a cell in one of these columns that isn't in the word list, but the program names it in the extraction report.

The same words count in boards, schematics and iBOMs: in the value, and in fields that a maker has added to the components, such as a field called 'DNP'.

## What does the program read from gerbers?

Gerbers don't name components. They only show the shapes on the board. But they can show that a board has no SMD components: an SMD component needs a flat pad, and a flat pad is an opening in the paste layer or the mask layer without a drilled hole. If every opening lies on a drilled hole, on the front and on the back, the board has no flat pads. To know this, the program needs the file with the holes, and the paste layers of both sides or the mask layers of both sides. If it has all four, it checks all four, because some makers' paste layers are empty. It writes into the extraction report what the gerbers show:

| What the gerbers show | What it means |
|---|---|
| at least one flat pad | The board can have SMD components. But the flat pad can also be something else, for example a test point |
| no flat pads, but holes for components | All of its components are THT |
| no flat pads and no holes for components | Nothing is soldered to it. It is a front panel, for example, and doesn't count for the answer |
| nothing, because a file that the program needs isn't there or can't be read | Nobody knows |

How the program recognises which files belong together, the layers, the holes for components, and whether an opening lies on a hole, is in [crutch-post-beta.md](crutch-post-beta.md#gerbers-layers-and-holes).

## How does the program notice that it missed a component?

If the program overlooks a component, the result can be wrong, and nobody would notice. So it checks its own reading in a simpler way:

- **Boards, schematics and layout drawings:** in these files, every component begins with the same word, for example `footprint` in a board from KiCad. The program searches the file for this word and compares the number with what it has read. Some of these places aren't components that it saves, and don't count: symbols for ground and supply voltages, and the second piece of a chip that is drawn in several pieces. If something is still missing, the document is unreadable, with the reason 'components missed', and the extraction report names up to ten of them.
- **BOMs:** if a table has rows below its headings, but the program finds no component in any table of the file, the extraction report says 'no components found', and `answers.tsv` names the document for the module. If the module has no answer, this is the reason. The document doesn't count as unreadable, because a text about BOMs can look like an empty BOM, and then the module would lose its other BOMs (seen in p802 to p824). A BOM that only consists of headings is simply empty. Many front panels have one.
- **Rows that are left out:** if the program skips a row of a BOM although at least two columns that it knows are filled there, the extraction report quotes the row, with up to ten rows for each document. This doesn't change any result, because such a row can also be a note.

iBOMs need no such check, because the program goes through the maker's list of all components there. Gerbers don't name components.

This check doesn't show whether a value or a footprint was read correctly. For that, somebody has to [compare samples with the makers' documents](phases.md#beta-as-good-as-today-or-better-with-less-work-for-the-computer).

## What if a document that was read before is now missing or unreadable?

If a file is left out because of its size, nothing that was saved from it stays in use. Otherwise, a run from nothing would give another result.

What an earlier run has saved from a document stays in use if the file is missing now, or if the maker has changed the file and the program can't read the changed one. Otherwise, results that were fine before would disappear. **Steps 3 and 4 then treat the document as readable,** so none of their rules for missing or unreadable documents apply to it. This holds for all results, and also for what the gerbers showed.

- **If the maker has changed the file since then, or we have changed how the program reads it,** the saved information is out of date. Every result that uses it says so.
- **If the file is here and still the same, but the program can't read it any more,** the document counts as unreadable. Then the cause is usually a change that we have made to the program, and the old result would hide that. If the cause was something that passes, the next run can read the document again.

The document list still says that the file is missing or unreadable, so that we can download it or improve the program.

# Step 3: Build the parts table

After step 2, the program has a large number of saved components. They are sorted by document, not by module, and nothing says yet what kind of component each one is. In step 3, the program brings this information together. For each module, the program chooses the documents that describe the module and takes their saved components. Then it works out what kind of component each one is, and whether it is SMD or THT. The outcome is the parts table.

All results in step 4 are based on the parts table. That way, two results can't disagree about what a component is.

This section covers how the program chooses the documents of a module, how it compares them, how it works out what a component is, and what the parts table contains.

## Which documents does the program use for a module?

The document list from step 1 says which documents belong to the module. Often these are more than one builder needs, because old versions and copies are among them. No component should count twice because of that. So the program leaves out some of the documents, in this order:

1. **Solder stencils and front panels:** it leaves out a solder stencil, because this is a copy of a board with all its components, but nothing is soldered to it. It also leaves out the gerbers of a front panel, because they look like a board without SMD components (d, 2026-12-24). [crutch-post-beta.md](crutch-post-beta.md#solder-stencils-and-front-panels) says how the program recognises them. It can be wrong about that, so every result of the module names the files that were left out for this reason.
2. **Documents without components:** it leaves out a document that names nothing at all, or nothing but things of the kind `not a component`. Examples are the board of a front panel, and a board that the maker has created but not drawn yet. This doesn't hold for gerbers, which never name components. It doesn't hold for missing and unreadable documents either, because nobody knows what they contain.
3. **Backups:** it leaves out a maker's backup if the module has the original too (d, 2026-09-28). [This pattern](crutch-post-beta.md#backups) recognises them. If a backup has no original, the program uses it like any other document. The copies that KiCad saves automatically are different: the program only uses them if the module has no other document of the same kind that it can use. Such a copy has the name of the maker's file. If this file is gone, the maker has renamed or deleted it, so the copy is out of date.
4. **Old versions:** if a maker has published several versions of a document, such as `v1/main` and `v2/main`, it leaves out all but the newest version (d, 2026-09-26), because that is the one that somebody would build today. [This pattern](crutch-post-beta.md#versions) recognises them. If an old version has other contents than the newest one, the program also leaves out all identical copies of the old version, whatever their paths are, because they are just as old.
5. **Identical copies:** if several documents have exactly the same contents, it leaves out all but one. It keeps one whose saved information is up to date, if there is one (see step 2). If there are several, it keeps one that isn't new, because somebody has already decided that it belongs to the module (see step 1). If there are still several, it keeps the one whose path comes first in the alphabet.
6. **The same board in two files:** some makers publish a board a second time with small changes, or publish the whole board and also its two halves. Components that are drawn in two files should count only once (d, 2026-12-23). Otherwise, somebody could order them twice. So if the components of a board are already on a larger board of the module, the program leaves out the smaller one. But if both file names contain [a version number](crutch-post-beta.md#versions), the board with the higher number stays. Some makers also draw the front panel as a board, and put the jacks and pots of the main board on it a second time to show where they sit. The program leaves out such a drawing too. [This pattern](crutch-post-beta.md#the-same-board-in-two-files) recognises both.
7. **The same BOM in two files:** many makers publish a BOM in several file formats, or a complete one and another one for the factory. Here too, components that are listed in two files should count only once. So if the components of a BOM are already in a larger BOM of the module, the program doesn't count them again. It only uses the smaller one to [complete the larger one](#which-components-count): with details, with part numbers and order numbers, and with components that the larger one lacks. For example, a BOM for the factory often names order numbers that the other one lacks. [This pattern](crutch-post-beta.md#the-same-bom-in-two-files) recognises such BOMs.

8. **Schematics that belong to something left out:** a board and its schematic usually have the same path, apart from the extension. If the program has left out such a board for one of the reasons 1 to 6, it leaves out the schematic too. Otherwise, the jacks of a front panel would get a BOM of their own, and somebody could order them twice. But if the board was left out because its components are on a larger board (point 6), its schematic still [completes the other documents](#which-documents-does-the-program-use-for-the-answer), like a smaller BOM, because it can contain part numbers that the board lacks (seen in p898). All of this only holds if the module has another board with components that the program can read, because an empty board can also mean that the maker has only drawn the schematic so far. If a schematic exists as `.kicad_sch` and also as `.sch` with the same path, the program only uses the `.kicad_sch`, because KiCad has replaced the older format with it. But if the `.kicad_sch` is missing or unreadable, both stay, so that the old one isn't lost too.
9. **Layout drawings beside a board, or beside each other:** a drawing for a stripboard or a breadboard shows another way to build the same module. If it counted beside a real board, all components would be there twice. So the program only uses a layout drawing if the module has no board and no iBOM with components that it can read. If there are several drawings, it uses only one: one for a stripboard comes before one for a perfboard, and both come before one for a breadboard. If that doesn't settle it, it uses the one with the most components, and then the one whose path comes first in the alphabet.

The order matters. For example, if the maker hasn't drawn the newest version of a board yet, the program uses the version before it. A document that was left out has no effect on the results in step 4, also if it is missing or unreadable. The only exceptions are a smaller BOM that completes a larger one, and the schematic of a smaller board.

The program uses all documents that are left. That doesn't mean that all of their components count, because a board and its BOM name the same ones. [Which components count?](#which-components-count) says how the program decides that. It never brings back a document that was left out here. The two exceptions above only add what is missing.

- **Several boards:** a module can consist of several boards, so the program uses all of them. The same holds for several schematics or BOMs.
- **Shared documents:** several modules can share a document, for example one board with three circuits. The document doesn't show which component belongs to which module. So the program lists all of its components for each of these modules, and step 4 takes this uncertainty into account. If all modules that share the document have the same hardware (see step 1), there is no uncertainty: each of them has all of the components.

### Examples: `documents_used(documents)`

| documents | result | Remark |
|---|---|---|
| `main: A, control: B` | control, main | two boards |
| `v1/main: A, v2/main: B, release/main: A` | v2/main | the copy in `release` is as old as `v1` |
| `v1/main: A, v2/main: B, v3/main: A` | v3/main | the maker went back to the first version |
| `v1/main: A, v2/main: empty` | v1/main | `v2` isn't drawn yet |
| `main: A, backup/main: B` | main | |
| `main: A, backup/control: B` | backup/control, main | the control board exists only as a backup |
| `main.kicad_pcb: A, _autosave-old.kicad_pcb: B` | main.kicad_pcb | KiCad's copy of a file that no longer exists |
| `_autosave-main.kicad_pcb: A` | _autosave-main.kicad_pcb | the only board of the module |
| `main.kicad_sch: A, _autosave-main.kicad_pcb: B` | _autosave-main.kicad_pcb, main.kicad_sch | the schematic is another kind of document |
| `main_v2: B, backup/main_v1: A` | main_v2 | |
| `main: A, main-stencil: B` | main | |
| `main.kicad_sch: A, main.sch: B` | main.kicad_sch | |
| `main.kicad_sch: unreadable, main.sch: B` | main.kicad_sch, main.sch | only the old one can be read, so it isn't left out |
| `main.kicad_pcb: A, stripboard.diy: B` | main.kicad_pcb | |
| `stripboard.diy: A, breadboard.diy: B` | stripboard.diy | the program knows the type of each drawing from its contents |
| `main: empty, backup/main: A` | backup/main | |
| `main: A, copy/main: A` | copy/main | either of them would do |

The letter behind each path stands for the contents. Two documents with the same letter are identical. The patterns for versions, backups and stencils are in [crutch-post-beta.md](crutch-post-beta.md), and also the examples for the same board in two files.

## When do two documents name the same component?

The program often has to know whether two documents, such as a board and a BOM, mean the same component. They do if the reference and the value are the same. The reference alone isn't enough, because two circuit boards of a module can both have an `R1`. Only if one of the documents names no value, the reference has to be enough. Makers can spell the same value or reference in different ways, such as `100n` and `0.1uF`. [crutch-post-beta.md](crutch-post-beta.md#spelling-of-values-and-references) says which spellings count as the same.

When the program counts components, this isn't enough for two documents of the same kind. If two boards both name `R1` with `10k`, it can be the same resistor, drawn twice, or two of them. For the answer, step 4 takes this uncertainty into account. For [the numbers](#what-is-in-answerstsv) and [the grade](#assembly-grade), it has to decide. So it looks at all components together: if [one document repeats the other](crutch-post-beta.md#the-same-bom-in-two-files), each component counts once. If not, the documents belong to different circuit boards, and each component counts for each of them.

## Which board does a placement file belong to?

A module can have several boards, and file names don't show reliably which of them a placement file is for. So the program compares the components: a placement file belongs to the board whose components it names. [crutch-post-beta.md](crutch-post-beta.md#boards-and-their-placement-files) says how many have to be the same. If no board has enough of them, the file belongs to none. If two boards have equally many, it belongs to none either, because nothing shows which of them it is for.

Several placement files can belong to one board, for example one for the front and one for the back. The program then takes them together.

For schematics, BOMs and iBOMs, [the next section](#which-components-count) says how the program finds out which circuit board they describe.

## Which components count?

**The program doesn't work like this yet, and d hasn't approved these rules** (2026-12-30). [What the program doesn't do yet](phases.md#rules-without-code) lists the other places on this page that depend on them.

A module often has several documents, and each of them can name components that the others lack. The parts table shows what each document says. From this, the program works out once, for the whole module, which components count. The THT/SMD answer and the numbers in `answers.tsv` are both based on that. The [assembly grade](#assembly-grade) has its own rule, because a factory can only place what is on the board. The [generated BOMs](#generated-bom) have one too, because each of them is made from a single board or schematic.

Two [kinds of components](#what-kind-of-component-is-it) never count: `accessory`, such as knobs and screws, and `not a component`, such as holes and test points. What is still uncertain about the components that count, for example whether the builder needs one that is marked `not fitted`, is [settled in step 4](#what-if-the-documents-are-incomplete).

[Which documents does the program use for a module?](#which-documents-does-the-program-use-for-a-module) comes first. It has already left out copies, old versions, and boards and BOMs that repeat a larger one. This section only decides about the documents that are left. A smaller BOM and the schematic of a smaller board (points 7 and 8 there) never count by themselves, but they can add something in step 3.

'We should use all of them' (d, 2026-12-28). But using all documents doesn't mean adding everything that they name. Many differences come from an older version of the circuit board, or from a different spelling. So the program goes through three steps.

**1. It begins with the best kind of document that the module has.** The order is board, iBOM, layout drawing, BOM, schematic. The best kind is the first one that names something other than panel hardware. If none does, it is the first one that names any panel hardware. All documents of this kind count. But if one of them is unreadable, the next kind [takes its place](#what-if-a-document-is-missing-or-unreadable). For example, if a module has no board and no iBOM, but one BOM for its main board and another one for its control board, both BOMs count.

There is one exception: if one of these documents repeats another one, only the larger one counts, and the smaller one can add something in step 3. Boards and BOMs that repeat a larger one are already left out, but iBOMs and schematics aren't. For them, [the same pattern](crutch-post-beta.md#the-same-bom-in-two-files) decides it here. For example, p279 has two schematics with the same 82 components, `gamma001.sch` and `gamma001_revised.sch`. They count once.

The program then assumes that the remaining documents describe different circuit boards. It can't prove that, see 'What this doesn't solve'.

**2. It looks for circuit boards that only another kind of document describes.** For this, it goes through the other documents in the same order, and compares each of them with the documents that count so far, one by one and all of them together. There are three possible results:

- **The same circuit board:** one of the two documents repeats the other. [The pattern for two BOMs](crutch-post-beta.md#the-same-bom-in-two-files) says when that is so. This is the usual case, for example a board and its schematic. The document then only adds something, see step 3.
- **Another circuit board:** the document counts too. For example, p304 has a board for one circuit board, but its other circuit board seems to exist only as a schematic. All of these have to be true:
  - The document names at least ten components with a reference.
  - Fewer than half of these references are in the documents that count so far, and of those, the values agree for fewer than six in ten.
  - Both sides name a value for at least half of their components.
  - At least half of the components with a value can't be counted already. For this, the program compares how many components of each value there are. If a schematic has twelve of `10k` and the board has four, eight are new. Without this condition, a circuit board would count twice if one document gives its components other references (seen in p923 and p926).
- **Unclear:** everything else. The document doesn't count.

**3. The other documents of the same circuit board add what is missing:**

- **Details,** such as whether a component is SMD or THT. [They complete each other](#which-documents-does-the-program-use-for-the-answer), but never overrule the document that counts. Unclear documents can do this too, because the reference and the value of the single component have to be the same.
- **Components that a board, an iBOM or a layout drawing lacks** don't count. These documents show every place where something is soldered, so there is no place for such a component. It usually belongs to another version of the circuit board.
- **Components that a BOM or a schematic lacks** can count, because these documents can be incomplete. A component counts if the document that counts doesn't have its reference, but has its value and names fewer components of this value. No module is known yet in which this gives a better number ([the trial](trials.md)). If the value isn't there at all, it can be a different spelling, so the component doesn't count.

**What doesn't count is recorded.** `module-documents.tsv` says for each document that is left which circuit board it describes, or that this is unclear and why. It also has the references that only this document names and that don't count. So nothing is lost without a trace, and the website can tell the reader about it.

**What this doesn't solve:**

- **Old versions:** if nothing in the name of a document shows its version, the program can take an old version for another circuit board (seen in p554, in a folder called `OldVersions`).
- **Two versions of the same circuit board** both count if they differ too much for the pattern, and their components count twice (seen in p174, which has one BOM for pushbuttons and one for toggle switches, and in p243 with the boards `ilse` and `ilseREV2`). The program can't tell this from two circuit boards of one module.
- **Components that are wired in** and not soldered to the board don't count if only the BOM names them, although the builder needs them.
- **Components without a reference** in a document that doesn't count are never added.
- **A small circuit board** with fewer than ten components stays unclear if it has no document of the best kind. So its components don't count.

### Examples: `components_that_count(documents)`

| documents | result | Remark |
|---|---|---|
| `main.kicad_pcb: R1-R20 10k; main.csv: R1-R20 10k` | 20 | |
| `main.kicad_pcb: R1-R20 10k; main.csv: R1-R21 10k` | 20 | the board has no place for `R21` |
| `main.csv: R1-R20 10k; main.kicad_sch: R1-R21 10k` | 21 | the BOM can be incomplete |
| `main.csv: R1-R20 10k; main.kicad_sch: R1-R20 10k, R21 47k` | 20 | `47k` can be a different spelling, so `R21` is only recorded |
| `control.kicad_pcb: R1-R20 10k; main.kicad_sch: R1-R15 47k, R21-R40 100n` | 55 | another circuit board that exists only as a schematic |
| `main.csv: R1-R20 10k; control.csv: R1-R6 47k` | 26 | two BOMs, and neither repeats the other |
| `main.kicad_sch: R1-R20 10k; main_revised.kicad_sch: R1-R20 10k` | 20 | the second schematic repeats the first |
| `main.kicad_pcb: R1-R20 10k; layout.pdf: R101-R120 10k` | 20 | the same circuit board with new references, so the PDF is unclear |

## What is in `module-documents.tsv`?

It has one line for each document of a module, also for the missing and unreadable ones. The line says whether the program uses the document, why not if it doesn't, and whether the document is new (see step 1). If the information comes from an earlier run, the line says so, and whether it is out of date (see step 2). For a schematic with several sheets, the line has the path of the main sheet and also those of the other sheets, because the website needs all of them to show the schematic. For a placement file, the line also says which board it belongs to, or why it belongs to none. For a board, a schematic, a BOM or an iBOM, it says which circuit board the document describes, and which references only this document names (see [Which components count?](#which-components-count)). For gerbers, it says what they show. Step 4 reads all of this from here.

## What is each component?

Documents rarely say directly that something is a resistor or a chip, or that it is SMD. But the footprint, the value and the reference usually show it. From these, the program works out two things about each component: its kind, and whether it is SMD or THT.

### What kind of component is it?

| Kind | What belongs to it |
|---|---|
| `chip` | chips |
| `chip socket` | sockets that chips are put into |
| `transistor` | transistors and voltage regulators |
| `panel hardware` | jacks, pots and trimmers, switches, LEDs, displays, connectors, pin headers |
| `accessory` | knobs, screws, heatsinks, ready-made boards that are plugged in |
| `other` | everything else in the circuit, such as resistors, capacitors and diodes |
| `not a component` | things that nobody has to buy or place, although they are drawn like a component: holes, logos, test points, wire pads, solder jumpers |

A real component connects at least two points of the circuit. Everything else is only drawn like one, so it is `not a component`. This is also true of footprints that aren't connected to anything, such as a printed guide that shows the sizes of packages. A solder jumper is an exception: it connects several points, but it only consists of bare pads, so it is `not a component` either. The program sorts this out first, and [crutch-post-beta.md](crutch-post-beta.md#things-that-arent-components) says how it recognises such things. For each real component, it then looks for the kind in this order, and stops as soon as it finds one:

1. **In the footprint.** The word list `component-words.tsv` says which words name a kind. For example, `DIP` names a chip.
2. **In the value,** with the same word list. For example, `LED red` contains the word `LED`, which names panel hardware.
3. **In the description,** if neither the footprint nor the value says anything about the kind. In some BOMs, only the description says what something is, for example '10k linear pot'. But descriptions also mention other things, such as all packages in which a chip is sold. So the program uses them carefully. [This pattern](crutch-post-beta.md#words-in-descriptions) says how.
4. **In the letters of the reference.** The word list `reference-letters.tsv` says what they mean. For example, `U` stands for a chip.
5. **In the title above the component.** In a BOM without references, only the title 'Resistors' can show that `51R` is a resistor. The title comes last, because it was written for a whole group and not for this component. [This pattern](crutch-post-beta.md#titles-in-a-bom) says what counts.

If none of these names a kind, the program records the kind as unknown.

Five rules prevent wrong conclusions:

- **Some words don't name a kind.** For example, `SOT-23` is a package for transistors, chips and diodes. In the word list, such a word only says SMD or THT. The program then looks further: at the other words in the footprint, then at the value and the reference.
- **A THT component is only a `chip` or a `transistor` if it has a typical THT package for one,** such as `DIP-8` or `TO-92`. The word list marks these packages with the kind and with THT. Without such a package, the letters of the reference aren't enough, because makers use the same letters for other things, such as voltage converters and crystals. The program then calls the component `other`.
- **A chip with a socket is a THT `chip`.** Many BOMs name the socket beside the chip, and only THT chips are put into such sockets (d, 2026-12-25). So the program also knows then that the chip is THT. This also holds if the socket has a row of its own with the same reference, for example if a BOM lists `IC1` once as `TL084` and once as 'DIL socket'. The two rows can be in different documents of the module, unless another document shows how the chip is soldered.
- **A socket isn't a chip.** d, 2026-12-25: 'an IC socket is not a chip: it's a socket for a chip.' If a row only names the socket, its kind is `chip socket`, and it is THT. It is a component of its own, even if the row has the reference of the chip. So a chip never takes over the kind `chip socket` from another document. [This pattern](crutch-post-beta.md#sockets-of-chips) says how the program recognises these sockets and tells them from chips, because other components are called sockets too, such as jacks.
- **Some panel hardware looks like something else.** For example, many displays look like a DIP chip, and some makers name the footprint of a pot only with a number. [This pattern](crutch-post-beta.md#panel-hardware-that-looks-like-something-else) says how the program recognises it.

### Is it SMD or THT?

The program uses the first of these that is available:

1. **The pads.** If a component has a flat pad, it is SMD. If all of its pads are drilled, it is THT. There are two exceptions, and [this pattern](crutch-post-beta.md#flat-pads-that-dont-mean-smd) says how the program recognises them:
   - **Ordinary jacks and pots on flat pads.** Some makers draw flat pads for panel hardware that is made for holes. Others add flat pads that only hold the case, beside the drilled ones for the legs. It stays THT, because the builder needs no tools for SMD soldering (d, 2026-12-19).
   - **Footprints for both types.** Some footprints take an SMD or a THT component, and the maker leaves the choice to the builder. The program then records `SMD or THT`.
2. **The field `mounting`,** if the document says SMD or THT in words.
3. **A word in the footprint, or else in the value.** The word list `component-words.tsv` says which words mean SMD or THT. For example, `0805` means SMD, and `axial` means THT. If a name says `SMD` or `THT` outright, that counts more than a word that only suggests it. For example, most pin headers are THT, but `PinHeader_1x02_SMD` is SMD.
4. **The description.** The program has to be as careful here as with the kind, and [the same pattern](crutch-post-beta.md#words-in-descriptions) says how.
5. **The title above the component,** such as 'SMT parts' or 'Resistors 0603'. [This pattern](crutch-post-beta.md#titles-in-a-bom) says what counts.
6. **The name of the file or of its folders,** such as `BOM_THT.xlsx`. It comes this late because it was written for the whole module. [This pattern](crutch-post-beta.md#files-and-folders-whose-name-says-tht) says what counts.
7. **The part number, the order number or the name of the footprint,** if [boards of other modules](#what-can-other-modules-show) show how this product is soldered. For a chip, the sockets in the same BOM can show it too.
8. **The maker's notes** in the field `maker_notes`. The program reads them [like a description](crutch-post-beta.md#words-in-descriptions), but last of all, because a note can also be about something else. For example, one note beside a resistor mentions LEDs (seen in p286). For the same reason, notes never show what kind of component something is.

If none of these is available, the program records that it is unknown whether the component is SMD or THT. This depends on the document: a board shows the pads of an LED, so there the answer is known. A BOM that only says `LED red` doesn't show it.

### How does the program find a word in a name?

Names of footprints are often put together from several words, such as `LED_0805_red` or `R0805`. So the program looks at each word of a name by itself and compares it with the word list. Different words can say different things: in `LED_0805`, the word `LED` shows the kind, and `0805` shows that the component is SMD. A footprint can also contain [the name of a library](crutch-post-beta.md#names-of-libraries-in-footprints). It says nothing about the kind of the component, so the program ignores it for this question. But if it says `SMD` or `THT` outright, as in `Capacitor_THT`, the program uses that.

The same package can also be spelled in different ways. For example, spreadsheets often remove a zero at the beginning of a number, so `0805` turns into `805`. The word list contains only the full names, and the program recognises the others. [crutch-post-beta.md](crutch-post-beta.md#words-in-names) says how, and also where a word begins and ends. The program Proteus, with which some makers draw their boards, has [names of its own](crutch-post-beta.md#package-names-of-proteus) for the packages.

### Examples: `kind(footprint, value, reference, flat_pads, drilled_pads)`

| footprint | value | reference | flat_pads | drilled_pads | result |
|---|---|---|---|---|---|
| `usb:R_0805` | 10k | R1 | 2 | 0 | other SMD |
| `parts:DIP-8_Socket` | TL072 | U1 | 0 | 8 | chip THT |
| `parts:TO-92` | 2N3904 | Q1 | 0 | 3 | transistor THT |
| `parts:PinHeader_1x05` | | J1 | 0 | 5 | panel hardware THT |
| `boards:TEENSY_DIL28` | | U2 | 0 | 28 | accessory THT |
| `parts:SOIC-8` | TL072 | U3 | 8 | 0 | chip SMD |
| `parts:SOT-23` | BC847 | Q2 | 3 | 0 | transistor SMD |
| `parts:SOT-23` | LMV321 | U6 | 5 | 0 | chip SMD |
| `parts:Converter_5V` | | U4 | 0 | 3 | other THT |
| `parts:LED_0805` | | D3 | 2 | 0 | panel hardware SMD |
| `0805` | LED red | D2 | | | panel hardware SMD |
| `LED_0805` | | D4 | | | panel hardware SMD |
| `parts:Wire` | | J9 | 0 | 1 | not a component |
| | LED red | D1 | | | panel hardware |
| `0603` | 10nF | C1 | | | other SMD |
| | 10k | R4 | | | other |
| | TL072 | U5 | | | chip |

## What can other modules show?

**Part numbers and order numbers.** The number of a manufacturer or a shop stands for exactly one product. So if two modules have a component with the same number, both of them contain the same product. What one document leaves out can then stand in a document of another module (d, 2026-12-25). For example, a BOM only names the order number `C17710`, and a board of another maker shows that this product is SMD.

When the parts tables of all modules are ready, the program collects everything that the documents say about each number. With this, it fills the blank fields of other components that have the same number:

- **Only full numbers count.** A full number also names the package, so that nothing about the product is left open. `TL072CDR` is full, but `TL072` isn't, because this chip is sold in several packages. Order numbers from shops are always full. [crutch-post-beta.md](crutch-post-beta.md#full-part-numbers) says how the program recognises the full numbers of manufacturers.
- **Which fields it fills:** SMD or THT, the kind, the manufacturer, the part number, the order numbers, the voltage, the power and the tolerance. It doesn't fill references, quantities or anything else that belongs to a single module. [The rules for kinds](#what-kind-of-component-is-it) hold here too: if the pads only show that a chip or a transistor is THT, and nothing names a typical THT package, its kind becomes `other`.
- **SMD or THT only comes from pads,** on a board or in an iBOM. Otherwise, the program would confirm its own guesses.
- **Two makers have to say the same.** For all fields except the kind and SMD or THT, the documents have to come from at least two different makers. One maker can have written down a wrong number. For example, p541 gives a 47k resistor the LCSC number of a 100k resistor, and the 100k resistors of 74 modules got the Mouser number of the 47k one. Other makers name a similar product from another shop, which isn't the same one.
- **The number has to fit the value.** Some makers write down an order number that doesn't belong to their own value. If the program then added a second number, somebody would order the wrong product. So if the component has a value of its own, and other makers give another value for this number, the program fills in nothing. The field `notes` then says that the number and the value don't fit together. [crutch-post-beta.md](crutch-post-beta.md#numbers-that-dont-fit-the-value) says how it compares them.
- **If the documents contradict each other, the field stays blank.**
- **What the module's own documents say always counts more.** The program only fills blank fields. If another document of the same module fills a field, this counts, and not what comes from another module.
- **A filled field is no evidence.** The program doesn't use it to fill fields of other modules, because a mistake could then spread.

**Names of footprints.** Makers often use the same names, because they take them from the same libraries. So the boards of all modules show what a name means, also if the word list doesn't have it (d, 2026-12-25: 'this is a good idea'). For example, all boards with `CP_Elec_6.3x7.7` have flat pads there. If the program still doesn't know whether a component is SMD or THT, it uses this. [crutch-post-beta.md](crutch-post-beta.md#names-of-footprints-on-other-boards) says when a name counts. It never overrules anything that a document of the module or the word list says. Here too, SMD or THT only comes from pads, and a filled field is no evidence.

**Numbers of pins.** Some BOMs don't say how their chips are soldered, but list sockets with 8 or 14 pins in rows of their own. The boards of all modules show how many pins each chip has, and so the program knows which chips the sockets are for (d, 2026-12-25). These chips are THT, and their kind stays `chip`. [This pattern](crutch-post-beta.md#sockets-of-chips) says how it compares them.

The program collects the numbers and names of all modules before it fills the first field. So the order of the modules makes no difference.

The parts table says which fields were filled and which document they come from. For names of footprints and numbers of pins, it says `boards of other modules` instead of a document. `part-numbers.tsv` contains all numbers, with everything that is known about them.

## How many components does a row of a BOM stand for?

The rules for the THT/SMD answer depend on the number of components, but a row of a BOM can stand for several of them. If the row has references, the program counts them. [crutch-post-beta.md](crutch-post-beta.md#references-in-a-row-of-a-bom) says what counts as a reference there. If the row has none, the program uses the quantity. If it has both and they don't match, nobody knows which number is right, because makers forget references and miscount quantities. The program then records both numbers, and step 4 takes this uncertainty into account. Step 2 has already written the difference into `notes`.

Some BOMs only say how many pieces somebody has ordered, in a column such as 'Order Qty.'. That isn't the quantity for one module, because people order spare parts too. So the program never uses this column for the quantity, even if its numbers match the references. If a BOM has no other column for the quantity, each row that has a number in this column and no reference stands for one component, and `notes` says that its quantity isn't known. For the THT/SMD answer, it can be one component or more than five.

A row that only contains a quantity doesn't stand for a component, because it doesn't say what it is. In most cases, the quantity is the total of the other rows, or the row stands for the holes in a front panel. A title above the row doesn't change that. The extraction report says how many rows were left out.

## What is in the parts table?

`parts-table.tsv` looks like a BOM: components of a document that are equal in everything except their references share one line. Each line contains:

- the module, the document and the kind of document
- whether the program uses this document for the module, doesn't use it, or only uses it to complete a larger BOM. The parts table also contains the components of documents that aren't used, such as older versions
- every reference by itself, also one that occurs twice, and the number of components, or both numbers if the references and the quantity of a row don't match. Such a row keeps a line of its own, because two mistakes could cancel each other out. The assembly grade needs to see if two components have the same reference
- the fields from step 2
- which fields [come from another module](#what-can-other-modules-show), and from which one
- the kind of component, and whether it is `SMD`, `THT`, `SMD or THT` or unknown
- which of the components in this line [count](#which-components-count)

# Step 4: Work out the results

The parts table says which components a module has, but not what that means for somebody who wants to build it. In step 4, the program draws these conclusions: which soldering the module needs, what a BOM for it looks like, and whether a factory could assemble it. The three results don't depend on each other.

This section covers the rules for each of the three results.

## What do the maker's marks mean for the builder?

If a maker marks a component as `not fitted` or `not in BOM`, there can be two reasons. The module works without the component, or the factory shouldn't solder it. In the second case, the builder still needs it.

- **Panel hardware:** the builder always needs it, because a module is no use without its jacks and pots. Factories often don't solder them, so many makers leave them out of the factory's BOM.
- **Other components that the factory doesn't solder:** the builder needs them too. [crutch-post-beta.md](crutch-post-beta.md#marks-that-are-meant-for-the-factory) says how the program recognises them.
- **All others:** the document doesn't say whether the builder needs them.

**`optional` is different:** the module works without the component, but it's on the maker's list all the same. So the generated BOMs list it like all others, and the assembly grade counts it. Only the THT/SMD answer [treats it differently](#what-if-the-smd-components-are-optional).

The THT/SMD answer and the generated BOMs follow these rules. The assembly grade doesn't, because it is about the work of the factory.

## THT/SMD answer

This answer tells a builder which soldering to expect. `THT` means that no SMD soldering is needed. `SMD` means that there is SMD soldering and very little THT soldering. `both` means that there is SMD soldering and a real amount of THT soldering.

### Which documents does the program use for the answer?

The documents of a module can disagree. For example, a BOM can be older than the board. The program doesn't correct either of them, and the parts table shows what each one says.

**The documents of a module complete each other** (d, 2026-12-24). If one document leaves something open, another one can settle it, but it never overrules what the first one says:

- **Single components:** if a document doesn't say what kind of component something is, or whether it is SMD or THT, the program looks for [the same component](#when-do-two-documents-name-the-same-component) in all other documents that it uses for the module, also in a second BOM or a placement file. If those that say something agree, the program takes over what is missing. If they contradict each other, it stays open. For example, if a BOM only says that `U1` is a chip, and the schematic shows it in the package `DIP-8`, it counts as a THT `chip`.
- **Kinds that only the letters of a reference show:** these letters are a habit and not a statement. For example, `R5` can be a resistor or a pot. So if other documents name the kind of the same component and agree, that counts more than the letters. Documents that only show the kind by the same letters don't count here.
- **The whole answer:** if it is still open after that, [the gerbers](#what-if-the-documents-are-incomplete) can settle it.
- **What stays open** isn't filled with a guess. A BOM can name many THT components and not a single SMD one, but say nothing about the rest. Then the module is probably THT, but the answer stays blank, and the reason says so: 'probably THT: the BOM names only THT parts, but doesn't say it for all, and nothing confirms it'. For a schematic, it says 'the schematic'. So somebody who looks at the blanks can begin with these. [This pattern](crutch-post-beta.md#boms-and-schematics-that-only-name-tht-components) says when the reason is used.

The program ignores everything of the kinds `accessory` and `not a component`. Then it looks for the answer in this order:

1. **The components that count.** [Step 3](#which-components-count) says which these are, for each circuit board of the module. They have to contain something other than panel hardware, also if this is a component of unknown kind. If the other documents and the gerbers can't settle what they leave open, the answer stays blank.
2. **Gerbers,** if nothing but panel hardware counts. They can only lead to the answer `THT`. For this, they have to [show that everything is THT](#when-do-gerbers-show-that-everything-is-tht).
3. **Panel hardware,** if the gerbers don't lead to an answer either. The program uses the panel hardware that counts. For example, a module with only THT jacks and pots gets `THT` (d, 2026-09-26).

### Examples: `completed(component, elsewhere)`

| component | elsewhere | result | Remark |
|---|---|---|---|
| `R1 10k: other` | `R1 10k: other SMD` | other SMD | |
| `R1 10k: other THT` | `R1 10k: other SMD` | other THT | the first document is never overruled |
| `R1 10k: other` | `R1 10k: other SMD / R1 10k: other THT` | other | the others contradict each other |
| `R1 10k: other` | `R1 22k: other SMD` | other | another value, so another component |
| `R1 10k: other` | `R1: other SMD` | other SMD | this document names no value |
| `X1: unknown` | `X1: panel hardware / X1: panel hardware THT` | panel hardware THT | one of them only says the kind |
| `U1 TL072: chip` | `U1 TL072: chip THT` | chip THT | the other document names a package such as `DIP-8` |
| `R5 100k: other` | `R5 100k: panel hardware THT` | panel hardware THT | only the letter `R` says that it is a resistor |
| `U1 TL072: chip` | `U1 TL072: other THT` | other THT | nothing names a typical THT package for a chip (see step 3) |

Each entry contains the reference, the value if there is one, and what the document says about the component. ` / ` separates two documents.

### When do gerbers show that everything is THT?

Both of these have to be true:

- **At least one of the module's gerbers shows that all components of its board are THT,** and none shows a flat pad or lacks a file that the program needs.
- **The gerbers cover all boards of the module.** Otherwise, a board without gerbers could have SMD components. [This pattern](crutch-post-beta.md#gerbers-for-every-board) says how the program recognises that.

If the gerbers show a flat pad, they don't settle anything. They don't rule out `THT` either, because the flat pad can be a test point.

### How does the program work out the answer?

| What the program finds | Answer |
|---|---|
| at least one SMD component, and also a THT `chip`, a `chip socket` or more than five THT components of the kind `other` | `both` |
| at least one SMD component, but less THT than that | `SMD` |
| only THT components | `THT` |

- A `chip socket` counts like a THT chip, because the chip that goes into it is THT.
- THT panel hardware and THT transistors don't lead to `both`, however many there are (d, 2026-09-26). Jacks and pots are THT in nearly every module, so they don't show a difference.
- The program treats SMD panel hardware, such as an SMD LED, like any other SMD component, because the builder has to solder it too.
- Components that are `SMD or THT` follow the others, because the answer only names soldering that the builder can't avoid. If no other component is SMD, the builder can use THT components here, so the answer is `THT`. If another component is SMD anyway, the builder can use SMD components here too, so these components don't count as THT. The answer is `both` only 'if a mix of SMD and THT is required' (d, 2026-12-24).

### What if the SMD components are optional?

`THT` tells a builder that the module can be built without any SMD soldering. d said about this: 'in cases where there is an option to skip all SMD soldering, then "THT "is the correct answer' (2026-12-24). So if a component of the module is marked `optional`, the program works out the answer a second time, as if the optional components weren't there. All other rules stay the same.

| The answer without the optional components | What counts |
|---|---|
| `THT` | `THT` |
| It stays open, and it can be `THT` | no answer, because nobody knows whether all SMD components are optional |
| anything else | the answer with all components |

For example, the BOM of p404 names nine SMD capacitors, which are optional, and otherwise only components that count as THT. So p404 gets `THT`. In p1208, two SMD components are optional, but others aren't, so the answer stays `both`.

**When is SMD soldering optional?** If there is a way to build the module without it. This is also the case if THT components have to take the place of the SMD components. d, 2026-12-27, about the Vorg (p774): 'It is optional, because you have the option to leave it out. If you leave it out, you must use THT transistors instead. That makes the SMD soldering optional.'

### Examples: `answer_with_optional(all, without_optional)`

| all | without_optional | result | Remark |
|---|---|---|---|
| both | THT | THT | all SMD components are optional |
| SMD | THT | THT | |
| both | THT or both | | |
| both | SMD | both | some SMD components aren't optional |
| both | SMD or both | both | |
| THT | THT | THT | |

### What if the documents are incomplete?

Sometimes the documents allow more than one possibility. For example, a BOM names three resistors, but doesn't say whether they are SMD or THT. Then the program works out the answer for each possibility. If the answer is always the same, the program uses it. If it isn't, but `THT` is one of the possible answers and the gerbers [show that everything is THT](#when-do-gerbers-show-that-everything-is-tht), the answer is `THT`. Otherwise, the program leaves the answer blank and names what the documents don't say. Step 3 has already worked out which components count, and that stays the same for all possibilities. If a possibility leaves only panel hardware, this leads to the answer. If it leaves nothing at all, there is no answer for it, and the result stays blank.

| What the documents don't say | The possibilities |
|---|---|
| Whether a component is SMD or THT | It is SMD, or it is THT. If a chip or a transistor is THT, it is then of the kind `other`, because the document names no typical THT package (see step 3). If the letters of its reference stand for a chip in the word list `reference-letters.tsv`, it can also be a THT `chip` |
| What kind of component something is | It is of the kind `other`, or it doesn't matter for the answer. If its package is in the word list `component-words.tsv`, as `0805` is, or if the program knows that it is SMD, it is of the kind `other`, because somebody has to solder it. The parts table still says that its kind is unknown |
| Whether the builder needs a component that is marked `not fitted`, `not in BOM` or `board only`, if [the rules for marks](#what-do-the-makers-marks-mean-for-the-builder) don't say it | The builder solders it, or doesn't |
| How many components a row of a BOM stands for, if its references and its quantity don't match | As many as it has references, or as many as the quantity says. If the quantity is smaller, any of the references can be the ones that count |
| Whether two documents that count mean the same component, if both name one with the same reference and value | It is the same component in both, or there are two of them. The numbers can't leave this open, so there it counts as two, unless one of the documents repeats the other. With three documents, there can be up to three, and so on. If it can be the same component, but one document shows it as SMD and the other as THT, both are possible |
| Which components belong to this module, if it shares a document with modules that have other hardware | Each component belongs to this module, or to another one. The program assumes that this module has at least one component that is neither panel hardware, nor an accessory, nor a THT transistor. That is wrong for a passive module, which only has jacks and pots (see the known shortcomings in [phases.md](phases.md)) |

### What if a document is missing or unreadable?

- **A missing board:** the answer stays blank until we have a copy of the board, because a board is the best source.
- **A missing schematic:** the answer stays blank only if no board, iBOM, layout drawing or BOM names anything but panel hardware. Otherwise, the missing schematic most likely belongs to one of them. But it could also describe another circuit board, so the answer names it.
- **An unreadable document:** if a document of [the best kind](#which-components-count) is unreadable, the others of this kind don't count either, because they show only a part of the module. The next kind is then the best one, and the answer names the unreadable document. If a document of another kind is unreadable, the answer only names it. If a document could be of several kinds, such as a damaged `.csv` file, the program doesn't leave out any kind and only names the file.

Panel hardware and gerbers alone say little about a module. So the program uses them for an answer only if no board, schematic or BOM of the module is missing or unreadable. For gerbers, this also holds if they settle something that another document leaves open, because the missing document could show a further board.

### When isn't a BOM enough for `THT`?

Some modules come with SMD components that the factory has already soldered. Their BOM often only lists what the builder adds, such as jacks, pots and pin headers, and doesn't mention the rest. In p1120, for example, the build guide speaks of pre-installed SMD components, but the BOM doesn't name them. Such a BOM looks as if everything were THT.

So if the answer is `THT`, but one of the documents that count is a BOM that names no chip, no chip socket and no transistor, something else has to confirm it. One of these is enough:

- The module has a schematic that the program can read, and it names no chip and no transistor either.
- The gerbers [show that everything is THT](#when-do-gerbers-show-that-everything-is-tht).

Otherwise, the answer stays blank, and the reason says that the BOM could be incomplete. This also leaves some passive modules blank whose BOM is complete, such as p569. Boards and iBOMs don't need this, because they show all components.

### Examples: `bom_is_enough(bom, schematic, gerbers)`

| bom | schematic | gerbers | result | Remark |
|---|---|---|---|---|
| `13 panel hardware THT, 4 other THT` | | | | the maker may have left out what is already soldered |
| `13 panel hardware THT, 3 other THT` | `2 panel hardware THT, 2 other THT` | | yes | the schematic has no chip either |
| `13 panel hardware THT, 4 other THT` | `1 chip, 30 other` | | | the BOM leaves out the chip |
| `13 panel hardware THT, 4 other THT` | | `everything is THT` | yes | |
| `13 panel hardware THT, 4 other THT, 1 chip THT` | | | yes | |

### Examples: `answer(components)`

| components | result | Remark |
|---|---|---|
| `56 other THT, 3 chip THT, 17 panel hardware THT` | THT | |
| `42 other SMD, 5 other THT` | SMD | |
| `42 other SMD, 6 other THT` | both | |
| `42 other SMD, 1 chip THT` | both | |
| `42 other SMD, 12 transistor THT` | SMD | |
| `3 other THT, 2 panel hardware SMD` | SMD | two tiny LEDs |
| `9 other THT, 3 other` | | the three could be SMD |
| `9 other THT, 2 panel hardware` | | the two could be SMD LEDs |
| `42 other SMD, 2 other THT, 3 other` | SMD | even if the three are THT, there are only five |
| `42 other SMD, 1 chip` | | the chip is called `U1`, so it could be a THT chip |
| `10 other THT, 53 other SMD or THT` | THT | the builder can choose THT components |
| `42 other SMD, 9 other SMD or THT` | SMD | the builder can choose SMD components |
| `42 other SMD, 1 transistor` | SMD | |
| `42 other SMD, 5 or 6 other THT` | | a row has five references, but the quantity 6 |

### Examples: `answer_with_gerbers(components, gerbers)`

| components | gerbers | result | Remark |
|---|---|---|---|
| `9 other THT, 3 other` | `everything is THT` | THT | the gerbers settle what the BOM leaves open |
| `42 other SMD, 6 other THT` | `everything is THT` | both | the document already leads to an answer, so the gerbers don't matter |
| `42 other SMD, 1 chip` | `everything is THT` | | the document names SMD components, so `THT` isn't possible |
| `9 other THT, 3 other` | `flat pad` | | the flat pad could be a test point |

### What if somebody has worked out the answer by hand?

Some right answers come from something that the program can't read, such as a drawing. In other cases, d has decided something else than the rules say. These answers are in `data/components-by-hand.tsv`. The script that fills the input folder copies what the program needs from it into `by-hand.tsv`.

**An entry counts as long as it is in the table.** The program still works out its own answer, and saves it beside the one that counts. d said about this: 'if the program disagrees with the hand results, then the table should record the correct answer, but the program doesn't necessarily need to be updated' (2026-12-25). [The plan for the switch](switch.md#answers-that-were-worked-out-by-hand) says when an entry is deleted.

**The program compares its own answer with the entry in every run,** and writes the result into `compared`:

| `compared` | When | Which answer counts |
|---|---|---|
| `no answer from the program` | the program has no answer | the one by hand |
| `same answer, same evidence` | both answers are the same, and the program's answer rests on the same evidence | the program's. `by` says `program` |
| `same answer, other evidence` | both answers are the same, but the program's answer rests on other evidence. Then the match could be luck | the one by hand |
| `another answer` | the program has another answer | the one by hand |

**The same evidence** means: each document that the program's answer comes from is also named in the entry. If the entry names an archive, this includes the files in it. The entry may name more documents, for example a photo that the program can't read.

- **`blank` in an entry** means that somebody left the answer empty on purpose. Then it stays empty, also if the program has one.
- **What somebody has to look at:**
  - `same answer, other evidence` or `another answer`, if this is new compared with `main`. The full check names these modules. If it isn't new, somebody has already looked at it.
  - A document that the entry rests on has changed or isn't there any more. The script that fills the input folder finds this out and writes it into `by-hand.tsv`. `look` in `answers.tsv` and the report name the document until somebody has looked.
- **If the program has no answer,** there is nothing to look at, because the entry exists for such cases. There is one exception: the program had taken over before. Then a change has broken its answer, and the full check names the module.
- **Entries never count for anything else.** They change neither the parts table nor the grades or the generated BOMs.
- **Whoever checks how good the program is,** looks at its own answer and never at the one that counts. This also holds for the tests. Otherwise, an answer by hand would look like a success of the program.

### Examples: `final_answer(program, by_hand, same_evidence)`

| program | by_hand | same_evidence | result | Remark |
|---|---|---|---|---|
| THT | | | THT, by program | no entry |
| | THT | | THT, by hand: no answer from the program | as in p1267 |
| THT | THT | yes | THT, by program: same answer, same evidence | |
| THT | THT | | THT, by hand: same answer, other evidence | |
| SMD | THT | yes | THT, by hand: another answer | the program understands the same document in another way |
| both | THT | | THT, by hand: another answer | as in p774 |
| both | blank | | blank, by hand: another answer | as in p1202 |
| | blank | | blank, by hand: no answer from the program | |

### Examples: `same_evidence(program, by_hand)`

| program | by_hand | result | Remark |
|---|---|---|---|
| `main.brd` | `main.brd` | yes | |
| `main.brd` | `README.md` | | |
| `main.brd` | `main.brd, photo.jpg` | yes | the program can't read the photo |
| `main.brd, control.brd` | `main.brd` | | nobody has looked at the second board |
| `unit.zip!main.brd` | `unit.zip` | yes | the entry names the whole archive |
| `unit.zip!main.brd` | `unit.zip!control.brd` | | |
| `main.brd` | | | d knows the module, and the entry names no document |

### What if the documents are only on a web page?

The program only reads the makers' repos, so it can't read anything of p1146 and p1265. But every module needs a line in the results, because otherwise nobody would know why it is missing. In `places.tsv`, the field `repo` is empty for such a module. It gets the answer by hand if there is one, and otherwise a blank with the reason 'the documents are only on a web page'. For its grade and its generated BOMs, the same reason stands in `grades.tsv` and `generated-boms.tsv`.

### What is in `answers.tsv`?

There is one line for each module. An empty field means that there is nothing to say.

| Field | What it contains |
|---|---|
| `answer` | the answer that counts, or nothing |
| `by` | who the answer that counts comes from, also if it is blank: `program`, or what the entry says, so `d`, `Claude` or `not recorded` |
| `program_answer` | what the program itself says |
| `reason` | why the program has no answer |
| `reason_by_hand` | the reason in the entry |
| `compared` | how the program's own answer fits [the entry](#what-if-somebody-has-worked-out-the-answer-by-hand). It is empty if there is no entry |
| `look` | the document of the entry that has changed or isn't there any more, so somebody has to look at it |
| `smd`, `smd_chips`, `tht`, `tht_chips`, `panel_hardware`, `unclear` | how many components the program's own answer rests on, see below |
| `grade`, `grade_reason` | [one grade for the whole module](#which-grade-does-the-whole-module-get), or why there is none |
| `commit` | the maker's repo and its commit that the results come from, such as `OWNER/REPO@751f79b`. The repo is named because some modules have their files in another repo than the one in the main table, for example p904 to p910. If the module has files in several repos, ` \| ` stands between the commits |
| the other fields | the documents that the program's answer comes from, also those that only filled a gap, the missing or unreadable documents that could have changed it, the new boards and schematics that it comes from, and the files that were left out as solder stencils or front panels, or because they are too large |

**The numbers of components** show why the program's answer is as it is. They count [the components that count](#which-components-count), after the documents have completed each other. So each component counts once, also if it is on the board and in the BOM.

- **Each component is in only one of these four:**
  - `smd`: all SMD components, also SMD panel hardware, because the answer treats it in the same way
  - `tht`: all THT components except for panel hardware
  - `panel_hardware`: THT panel hardware
  - `unclear`: components of which the program doesn't know whether they are SMD or THT, or [whether the builder needs them](#what-do-the-makers-marks-mean-for-the-builder). Panel hardware can be in here too. If only the kind is unknown, the component is in `smd` or `tht`. If the answer is `THT` because the gerbers show it, components that the BOM leaves open are THT too, so they aren't in here
- **`smd_chips` and `tht_chips`** are the chips among `smd` and `tht`, without sockets.
- **Sockets of chips** only count in `tht` as far as there are more of them than THT chips. A chip and its socket are one component for the reader, and only BOMs name sockets. Otherwise, the same module would have more THT components if its answer comes from the BOM and not from the board.
- **Components that are `SMD or THT`** are in `tht` if the answer is `THT`, and in `smd` if it is `SMD` or `both`. If there is no answer, they are in `unclear`.
- **What isn't counted:** accessories, everything that is `not a component`, and optional components that the program has left out for the answer.
- **If the references and the quantity don't match,** the number of references counts here. A row whose quantity isn't known counts as one component.
- **The numbers have to fit the program's answer.** A test checks this for every module. If the answer is `THT`, `smd` is 0. If it is `SMD`, `smd` is at least 1, `tht_chips` is 0, and `tht` contains no socket and at most five components that aren't transistors. If it is `both`, `smd` and `tht` are at least 1. If a module doesn't fit, either the way of counting or the answer is wrong.
- **If two boards have a component with the same reference and value,** it counts twice, because each board has its own `R1`. The same holds for two BOMs, iBOMs or schematics, unless [one of them repeats the other](crutch-post-beta.md#the-same-bom-in-two-files). Then it counts once, also if they spell its value differently. If one of them shows it as SMD and the other as THT, it's in `unclear`.
- **If several modules share a document,** all of its components count for each of them, although some belong to another module.
- **If the program has counted nothing,** all six fields are empty and not 0. That is the case if only gerbers show the answer, if a board is missing, or if the documents are only on a web page.

### Examples: `component_numbers(components, answer)`

| components | answer | result | Remark |
|---|---|---|---|
| `30 SMD other, 4 SMD chip, 12 THT panel hardware` | SMD | smd 34, smd_chips 4, tht 0, tht_chips 0, panel_hardware 12, unclear 0 | |
| `1 SMD panel hardware, 8 THT panel hardware` | SMD | smd 1, smd_chips 0, tht 0, tht_chips 0, panel_hardware 8, unclear 0 | an SMD LED |
| `20 THT other, 3 THT chip, 3 THT chip socket, 2 THT transistor` | THT | smd 0, smd_chips 0, tht 25, tht_chips 3, panel_hardware 0, unclear 0 | each chip has its socket |
| `10 SMD other, 2 THT chip, 3 THT chip socket` | both | smd 10, smd_chips 0, tht 3, tht_chips 2, panel_hardware 0, unclear 0 | one socket more than chips |
| `14 THT other, 1 THT chip, 11 unknown other` | THT | smd 0, smd_chips 0, tht 26, tht_chips 1, panel_hardware 0, unclear 0 | the gerbers show that everything is THT |
| `14 THT other, 1 THT chip, 11 unknown other` | | smd 0, smd_chips 0, tht 15, tht_chips 1, panel_hardware 0, unclear 11 | nothing confirms the BOM |
| `3 SMD or THT other, 4 unknown other` | | smd 0, smd_chips 0, tht 0, tht_chips 0, panel_hardware 0, unclear 7 | no answer |
| `10 THT other, 5 SMD or THT other` | THT | smd 0, smd_chips 0, tht 15, tht_chips 0, panel_hardware 0, unclear 0 | |
| `10 SMD other, 5 SMD or THT other` | SMD | smd 15, smd_chips 0, tht 0, tht_chips 0, panel_hardware 0, unclear 0 | |
| `10 SMD other, 2 unknown other` | SMD | smd 10, smd_chips 0, tht 0, tht_chips 0, panel_hardware 0, unclear 2 | |

## Generated BOM

Somebody who wants to order the components of a module needs a BOM, but not every maker publishes one. And some BOMs only list a few of the components, for example only the THT components, because a factory solders the others. If a module has no usable BOM from the maker, the program makes one from the board or schematic. The maker's BOM is usable if it names most of the components. [This pattern](crutch-post-beta.md#boms-that-name-only-a-few-components) says how the program checks that.

- An iBOM counts as a BOM. So a module that only has a usable iBOM gets no generated BOM (d, 2026-12-24).
- The program makes one BOM for each board that it uses.
- It makes none from a layout drawing. These drawings mostly leave out the jacks and pots, some have placeholders as values, such as `999K` for 17 resistors in p634, and some show an early version. So a BOM from them would mislead somebody who orders components.
- It also makes one for each schematic that names a component that none of these boards has. This happens if the module has no board, if one of its boards is unreadable, or if the schematic names another value, for example if `R11` is `470R` on the board and `470K` in the schematic.
- Each generated BOM is a table with the lines that the parts table has for this document. It leaves out everything that is `not a component` or marked `not in BOM`. Components that are marked `not fitted` are at the end. But if [the builder needs a component](#what-do-the-makers-marks-mean-for-the-builder) in spite of its mark, the BOM lists it like all others.
- If the module has boards and schematics, every generated BOM contains a warning about the components that are only on a board or only in a schematic, in a field of its own (d, 2026-09-28). For this, the program compares all boards together with all schematics together. The warning says where the component is missing, but not that something is wrong. For example, a maker can publish two boards, but the schematic of only one.
- If the program has left out a board because most of its components are on a larger one, the warning also names the components that only the smaller one has (seen in p921 and p1088).
- These comparisons only cover what a generated BOM lists. They leave out components that are marked `board only`, because a schematic can't name them.
- If a board is missing, the program makes no BOM for the module until we have a copy of the board. The same holds for a missing schematic if the module has no board that the program can use. If a board is unreadable, or a schematic is missing or unreadable, the program uses the other documents, and each BOM names the document that it couldn't use.
- Each BOM names the document that it was made from, and says if this document is new. Wherever we link to it, the link says that we made it and not the maker.
- If a board or a schematic has no component that belongs in a BOM, the program makes none from it.
- `generated-boms.tsv` has one line for each module. It names the generated BOMs, or says why there are none, for example because the maker has published a BOM.
- `generated-boms/` has one folder for each module, named after the module's number. So one link leads to all generated BOMs of a module, however many there are.

- If a cell of a generated BOM contains a straight quotation mark, it is written as in a CSV file. So `1/4"` becomes `"1/4"""`. Otherwise, GitHub couldn't show the table. The value itself doesn't change. Every script that reads a generated BOM has to read it in this way. In all our other tables, quotation marks have no special meaning.

A generated BOM can only contain what is on the board or in the schematic. Knobs, cables and often the panel aren't there.

## Assembly grade

A factory that solders SMD components by machine needs to know where each of them sits on the circuit board, and which product it is. The assembly grade says how much of this is in the maker's documents. From best to worst (d, 2026-12-28):

| Grade | What it means |
|---|---|
| `cpl-ready` | The position of every SMD component that a factory places is known, from the board or from a placement file of the maker |
| `parts-identified` | The documents say which SMD components the module needs, but not where they sit. For example, there is a BOM and there are gerbers, but no board that the program can read |
| `needs-cleanup` | The board has the positions, but nobody can tell which component is meant, because one has no reference or two have the same one |
| `no-smd` | There are no SMD components that a factory has to place. This is neither good nor bad |

**Why the grades mean this.** d said on 2026-12-28:

- 'i don't think a lack of an order number should prevent a module from achieving the highest grade.' So missing numbers never lower a grade. How many components have one is only [information](#what-doesnt-change-the-grade).
- 'the CPL file is being given too much influence', and 'if the kicad/eagle file contains the relevant info, the grade shouldn't be lowered.' A CPL file is a placement file, and anybody can export a new one from the board.
- To the question 'Does `parts-identified` mean: we know the parts, but not their positions?': 'yes i think that is correct'.
- About an SMD component that a KiCad board doesn't mark as SMD: 'I think a warning is fine'.

Until then, `parts-identified` was the best grade, and it meant that every component had a number. A session had invented this order on 2026-09-28. d never decided it.

The program gives each board that it uses a grade of its own (d, 2026-12-24), because a factory order is made for a board and not for a module. For this, it uses what all documents of the module say. The BOM, the board and the placement file can 'contain different bits of information that together form the most comprehensive picture. We should use all of them' (d, 2026-12-28). So the program first brings together what each document says about each SMD component, then it records where they contradict each other, and only then it works out the grade.

### Which components does the grade count?

It counts all SMD components that are on the board and that the factory has to place. The number of SMD components in `grades.tsv` is always the number that the grade is about.

- **What the program leaves out:** everything of the kinds `accessory` and `not a component`, and everything that the board marks as `not fitted`, `not in BOM` or `not in placement file`.
- **Components that are `SMD or THT`** only count if the board also has other SMD components for the factory. Otherwise, the builder can use THT components for all of them, as in the THT/SMD answer, and the grade is `no-smd` (proposal).
- **If the placement file doesn't name a component of the board,** the component counts all the same. The maker can have left it out on purpose, the file can belong to an older version of the circuit board, or the design file contains several circuit boards and the placement file is only for one of them (seen in p188, p189, p191, p192 and p193). The program can't tell which of these is true.
- **If the placement file names a component that the board doesn't have,** it doesn't count, because the factory can't solder something for which the board has no pads. In most cases, the file then belongs to another version of the board (seen in p1237). If nothing shows what kind of component it is, the program doesn't record it, because it can be a heading or a row that isn't a component (seen in p503 and p1225).
- It doesn't matter whether the components are on the front or the back of the board (d, 2026-09-28).

### When is a position known?

The board has the position of every component, so a placement file can be made from it. But a position only helps if everybody can tell which component it belongs to. In two cases, nobody can:

- `no reference`: the component has none, or only [a placeholder](crutch-post-beta.md#placeholders-for-references).
- `same reference twice`: another one of these components has the same reference.

If two components have the same reference, a placement file of the maker can still tell them apart. For this, it has to belong to this board and name the same component on the same side. If a row of the file can mean several components of the board, because nothing in the row tells them apart, one file has to name them as often as the board. The program works this out for each component by itself. So one placement file can settle some components, and leave others open.

**When does another document mean the same component as the board?** For the grade, all of these have to be true:

- **The reference and the value** are the same, as [everywhere in the program](#when-do-two-documents-name-the-same-component). It is also enough if one of the two values is only a more general name for the other. Makers often write the exact type into the BOM and only a general name on the board, such as `TL072CDT` and `TL072`, or `1N4148` and `D`. [This pattern](crutch-post-beta.md#general-names) says when this holds.
- **The document doesn't name [another package](crutch-post-beta.md#sizes-of-packages).** Otherwise, it means another product.

### How does the program work out the grade?

This table is for a board that the program can read. [Without one](#what-if-the-program-cant-read-any-board-of-the-module), there are other rules.

| What the program finds | Grade |
|---|---|
| The board has no SMD components that a factory has to place | `no-smd` |
| At least one of them has no reference or the same one as another, and no placement file of the maker settles it | `needs-cleanup` |
| Everything else | `cpl-ready` |

**What is missing:** for each component that keeps the grade from being higher, the program saves why, and its contradictions if it has any, such as `R1 (2x): same reference twice · not in the placement file`. The number in brackets says how many components have this reference.

If a board is missing or unreadable, it has no grade, and this reason stands in its place. The other boards of the module keep their grades.

**A circuit board without a board file** gets a line and a grade of its own too ('each board should get graded separately', d, 2026-12-30). This is the case if [only another document describes it](#which-components-count), for example a schematic. The program grades it like [a module without a board and without a placement file](#what-if-there-is-no-placement-file-either), but only with the components of this circuit board. So the best grade that it can get is `parts-identified`. If it gets none, the reason is `no board file`, and `lacking` says what the documents leave open. In p304, for example, `shiitakevmctl.brd` keeps its grade, whatever the circuit board of `shiitakevm.sch` gets.

### What doesn't change the grade?

The program saves three things because they are useful for somebody who orders, although they never change a grade:

- **`no number`:** no document names a part number or an order number for this component. A number can come from any document that the program uses for the module: the board itself, a schematic, a BOM, an iBOM, or a placement file that belongs to this board (d, 2026-12-24). It doesn't matter which manufacturer or shop it comes from (d, 2026-09-28). If two documents give different numbers, the program saves both. If a document has a number, but means another product, the contradiction stands beside it, such as `R4: no number · another value`.
- **`not marked as SMD`:** it is a KiCad board, and the field `mounting` doesn't say `SMD` for this SMD component. When somebody exports a placement file, KiCad can leave out everything that isn't marked. So the website names these components and warns that they have to be in the file. The warning also stands there if a placement file of the maker names them, because it is about the next export.
- **All contradictions** in the following section. For example, a component that the maker's placement file leaves out doesn't lower the grade, because the board has its position.

### What if the documents contradict each other?

The program can't tell which document is right. So it saves what each of them says, with its source, and doesn't choose. d said about this: 'if the program can't tell, the confusion/ambiguity should be recorded' (2026-12-28). There are six kinds of contradictions:

| Contradiction | Example | Does the component count? |
|---|---|---|
| `not in the placement file`: the board has the component, but none of the board's placement files names its reference | 14 of 68 SMD components in p191 | It counts |
| `not on the board`: a placement file names a component that the board doesn't have, or a BOM or an iBOM names an SMD component that no board of the module has | `C9` in p453 | It doesn't count |
| `another value`: a document names the same reference with another value, and neither value is only a more general name for the other | four resistors in p447 are `1R` on the board and `10R` in the placement file | It counts. The document gives it no number, and doesn't settle which component is meant |
| `another package`: a document names the same reference and value, but a package of [another size](crutch-post-beta.md#sizes-of-packages) | `R45` in p284 is `0603` on the board and `0402` in the BOM | It counts. The document gives it no number, and doesn't settle which component is meant |
| `another side`: a placement file has the component on the other side of the board | `C4` and `U3` in p191 | It counts. The file doesn't settle which component is meant |
| `another mark`: a document names a component although the mark on the board says that it isn't there, or another document marks a component that the board doesn't mark | `R26` in p376 is `not fitted` on the board, but the placement file names it. `C2` in p189 is only marked in a BOM | The mark on the board decides whether it counts |

- **Components that are never called `not in the placement file`:** those without a reference, because the program can't look for them there, and those with a mark on the board, because the mark already says why they are missing.
- **Placement files:** if several belong to the board, the program compares each of them with it. A component is only `not in the placement file` if none of them names it, because one file can be for the front and another one for the back.
- **BOMs, iBOMs and schematics:** they can cover several boards, and each board can have its own `R1`. So another value or another package is only a contradiction if no other board of the module has this component. If such a document doesn't name a component at all, the program doesn't call that a contradiction, because many BOMs only list a part of the components.
- **Components that only a BOM or an iBOM names:** if an SMD component has a reference there that no board of the module has, the document is probably for another version of the circuit board, or for another circuit board (in p888, this concerns 92 components). The program records the component, but this doesn't change the grade. Everything else that only a BOM names isn't a contradiction, because BOMs also list things such as knobs. The program records nothing if a board of the module is missing or unreadable, or if the BOM belongs to several modules with different hardware (as in p429), because the component can then be on one of these boards. For schematics, [the generated BOMs](#generated-bom) warn about such components.
- **Marks:** the mark on the board counts even if a placement file names the component, because a placement file only says where it is. `not fitted` contradicts a placement file that names the component, and a BOM or an iBOM that lists it without a mark. `not in BOM` only contradicts a BOM or an iBOM, and `not in placement file` only a placement file. If only another document has a mark, the component counts, because this document can belong to another version of the board.

**No contradiction makes a grade better or worse by itself.** The position on the board counts. A contradiction only matters if two components have the same reference: then the placement file has to fit, or the grade stays `needs-cleanup`.

### Examples: `board_grade(board, placement_file, with_number)`

| board | placement_file | with_number | result | missing | remarks | Remark |
|---|---|---|---|---|---|---|
| `R1 10k, R2 10k` | | `R1 10k, R2 10k` | cpl-ready | | | a placement file can be made from the board |
| `R1 10k, R2 10k` | | | cpl-ready | | R1, R2: no number | numbers don't matter for the grade |
| `R1 10k, R2 10k` | | `R1 10k` | cpl-ready | | R2: no number | |
| `R1 10k, R2 10k` | `R1 10k` | `R1 10k` | cpl-ready | | R2: no number | as in p191. The board has the position of `R2` |
| `R1 10k, Q1 J112 not marked as SMD` | | `R1 10k, Q1 J112` | cpl-ready | | Q1: not marked as SMD | as `SW101` in p363 |
| `R1 10k, Q1 J112 not marked as SMD` | `R1 10k, Q1 J112` | `R1 10k, Q1 J112` | cpl-ready | | Q1: not marked as SMD | the next export can still leave it out |
| `R1 10k, R2 10k, Q1 J112 not marked as SMD` | `R1 10k` | `R1 10k` | cpl-ready | | Q1: not marked as SMD; R2, Q1: no number | |
| `R1 10k, R1 10k` | | `R1 10k` | needs-cleanup | R1 (2x): same reference twice | | |
| `R1 10k, R1 10k` | `R1 10k, R1 10k` | `R1 10k` | cpl-ready | | | |
| `R1 10k, R1 10k` | `R1 10k / R1 10k` | `R1 10k` | needs-cleanup | R1 (2x): same reference twice | | two placement files, and each names only one |
| `R1 10k, R1 47k` | `R1 -` | `R1 10k, R1 47k` | needs-cleanup | R1 (2x): same reference twice | | the row can mean either of them |
| `R1 10k, R1 47k` | `R1 -, R1 -` | `R1 10k, R1 47k` | cpl-ready | | | |
| `R1 10k, R1 47k` | `R1 10k, R1 47k` | `R1 10k, R1 47k` | cpl-ready | | | |
| `R1 10k, R1 10k back` | `R1 10k, R1 10k back` | `R1 10k` | cpl-ready | | | the side tells them apart |
| `R1 10k, R1 47k` | `R2 1k` | `R1 10k, R1 47k` | needs-cleanup | R1 (2x): same reference twice · not in the placement file | | |
| `R? 10k, R2 10k` | | `R2 10k` | needs-cleanup | R?: no reference | R?: no number | |
| `R1 10k, R3 1R` | `R1 10k, R3 10R` | `R1 10k, R3 1R` | cpl-ready | | | another value, as in p447, but the board has the position |
| `R1 10k, R4 4.8k` | | `R1 10k, R4 2.4k` | cpl-ready | | R4: no number · another value | the number belongs to another product (seen in p71) |
| `R1 10k, R4 1k 0603` | | `R1 10k, R4 1k 0402` | cpl-ready | | R4: no number · another package | as `R45` in p284 |
| `R1 10k` | `R1 10k, C9 300pF` | `R1 10k` | cpl-ready | | | `C9` isn't on the board |
| `R1 10k, R26 400k not fitted` | `R1 10k, R26 400k` | `R1 10k` | cpl-ready | | | the mark on the board counts |
| `R1 10k not fitted` | `R1 10k` | | no-smd | | | |

All components are SMD components on the front of a KiCad board, unless they say something else. `with_number` is a BOM with a number for each of its components. A `-` means that there is no value. ` / ` separates two placement files.

### Examples: `contradictions(board, placement_file, BOM, other_board)`

| board | placement_file | BOM | other_board | result | Remark |
|---|---|---|---|---|---|
| `R1 10k, R2 10k` | `R1 10k` | | | R2 not in the placement file | |
| `R1 10k` | `R1 10k, C9 300pF` | | | C9 not on the board | |
| `R3 1R` | `R3 10R` | | | R3 another value | |
| `R3 100n` | `R3 0.1uF` | | | | two spellings of the same value |
| `C4 100n back` | `C4 100n` | | | C4 another side | |
| `C4 100n back` | `C4 1u` | | | C4 another value, C4 another side | |
| `R26 400k not fitted` | `R26 400k` | | | R26 another mark | |
| `R1 10k, R26 400k not fitted` | `R1 10k` | | | | the mark already says why `R26` is missing |
| `R4 4.8k` | | `R4 2.4k` | | R4 another value | |
| `R4 4.8k` | | `R4 2.4k` | `R4 2.4k` | | the BOM means the component on the other board |
| `R4 4.8k` | | `R5 1k` | | R5 not on the board | |
| `R4 4.8k` | | `R5 1k` | `R5 1k` | | |
| `R45 0R 0603` | | `R45 0R 0402` | | R45 another package | |
| `C2 10p` | | `C2 10p not fitted` | | C2 another mark | |
| `C2 10p not fitted` | | `C2 10p` | | C2 another mark | |
| `C2 10p not in BOM` | `C2 10p` | | | | a placement file doesn't contradict this mark |

### What if the program can't read any board of the module?

If there is a placement file, the module gets one grade from the placement files, because a factory can work with them. The program then looks at the components that they name, and takes from the other documents which of them are SMD and which have a number. As the placement files have the position of each of these components, the grade is `cpl-ready`.

- **Components of which nobody knows whether they are SMD:** often, no document says how a component is soldered. `grades.tsv` then counts it separately as unclear, and not as SMD. This doesn't change the grade, because the file has the position anyway.
- **The same reference in two placement files:** these are two components, because each file belongs to another circuit board or to another side of it. But if [one file repeats the other](crutch-post-beta.md#the-same-bom-in-two-files), the program only counts the larger one.
- **Components that the factory doesn't get:** if other documents name a component, and all of them mark it as `not fitted` or `not in BOM`, it doesn't count, although the placement file names it. A factory only places what is in its BOM (seen in p718, p726 and p858). It stays in `factory-parts.tsv` with the contradiction `another mark`.
- **SMD components that only a BOM or a schematic names** don't count, because nothing shows that they are on the same circuit board. The program records them in `factory-parts.tsv` as `not in the placement file`, although there is no board to compare with. On 2026-12-28, this concerned one component, `Power` in p218.
- **If the program doesn't know of any component that it is SMD,** there is no grade, unless all of them are THT, which leads to `no-smd`. The reason is then `nothing says whether the components are SMD`.

### Examples: `grade_from_placement(components)`

| components | result | Remark |
|---|---|---|
| `40 SMD with number` | cpl-ready | |
| `40 SMD` | cpl-ready | numbers don't matter for the grade |
| `40 SMD with number, 2 unclear` | cpl-ready | their positions are known too |
| `42 unclear with number` | | nothing says whether they are SMD |
| `42 THT` | no-smd | |

These examples are for a module without a readable board. `unclear` means that no document says how the component is soldered.

### What if there is no placement file either?

Then nobody can work out the positions from the documents that the program reads. But a BOM, an iBOM or a schematic can still say which SMD components the module needs. Somebody can order them, or give the list to an assembler and add the positions later. For this, there is the grade `parts-identified`. The program uses [the components that count](#which-components-count), as for the THT/SMD answer, if they come from a BOM, an iBOM or a schematic. The grade needs all of the following, for each SMD component:

| What the documents have to say | Why | The reason if it is missing |
|---|---|---|
| a reference, and no other component in the same document has the same one | Without it, nobody can tell later which position belongs to which component | `no reference`, `same reference twice` |
| which product it is: a part number, an order number, or a value or description [with a digit that isn't only a measure](crutch-post-beta.md#values-that-say-which-product-it-is) | `10k` and `TL072` are enough to buy it, but `Schottky` or `LED` isn't | `no value` |
| that it is SMD | The list of SMD components is only complete if there is no component left that could be one too. So a component that nobody knows about prevents the grade | `nobody knows whether it is SMD` |

The package isn't on this list, because the program can't tell that a component is SMD unless its package or its number says so.

- **All or nothing:** if one component fails, the module has no grade, because the grade promises that the whole list is known. The reason is then `the documents don't say enough about every part`, and `lacking` names the components.
- **If no component is known to be SMD,** but some could be, there is no grade either. The reason is `nothing says whether the components are SMD`. If all components are THT, there is nothing to grade, and the reason stays `not available` or that the board is unreadable or missing. (`no-smd` needs a board or a placement file, because it says something about a factory order.)
- **If the list is also for other modules** with different hardware, nobody can tell which components belong to this one. There is no grade, and the reason is `the parts list is also for other modules`.
- **If a board or a schematic is missing,** and the THT/SMD answer therefore stays open, there is no grade.
- **Several documents:** each of them can complete the others, for example with a number or a description. If a BOM and an iBOM name the same reference, it is one component. If they name different values, the program saves the contradiction, as it does with a board, and the grade stays. Two documents of the same kind count as in [the numbers](#what-is-in-answerstsv): once if one repeats the other, and both if they belong to different circuit boards. In p738, for example, `R22` is `1k` in the iBOM and `100` in the BOM.
- **A row without a reference** stands for as many components as its quantity says.
- **An iBOM shows positions on a drawing,** but the program doesn't read them as a placement file. So a module with only an iBOM gets `parts-identified`.
- **What the program can't see:** a BOM can leave out a whole board, such as the expander of p695, if this board is unreadable too. The THT/SMD answer rests on the same list and has the same gap.

If the module has boards that the program can't read, and the lists settle everything, `grades.tsv` has one line for the whole module, without the name of a board. Otherwise, each unreadable board keeps its own line, and `lacking` says what the lists leave open.

### Examples: `grade_from_list(list, other_document)`

| list | other_document | result | missing | Remark |
|---|---|---|---|---|
| `R1 10k, U1 TL072` | | parts-identified | | |
| `R1 10k, D1 Schottky` | | | D1: no value | a general name |
| `R1 10k, D1 Schottky` | `D1 1N5819HW` | parts-identified | | the other document says which one |
| `R1 10k, D1 -` | `D1 - with number` | parts-identified | | |
| `R1 10k, D1 - with number` | | parts-identified | | |
| `R1 10k, C5 1u unclear` | | | C5: nobody knows whether it is SMD | |
| `R1 10k, C5 1u THT` | | parts-identified | | |
| `R1 10k, R1 47k` | | | R1 (2x): same reference twice | |
| `R1 10k, R? 47k` | | | R?: no reference | |
| `R1 10k, R22 1k` | `R22 100` | parts-identified | | the contradiction is saved, as in p738 |
| `R1 10k THT, C5 1u unclear` | | | | nothing says whether the components are SMD |

All components are SMD, unless they say something else. A `-` means that there is no value.

### What is in `factory-parts.tsv` and `grades.tsv`?

**`factory-parts.tsv` shows what the grade is made from.** It has the components that the grade counts, and also those that it doesn't count because of a contradiction. Components of a board that are equal in everything except their references share one line. Each line contains:

- the module, the board, the references and their number, and what the board says: value, footprint, side and marks. If the component isn't on a board, the line has what the other document says
- whether the component counts for the grade
- where its position comes from: the board, or the path of a placement file. If nobody can tell which component is meant, the reason stands here: `no reference` or `same reference twice`. It is blank if no document has a position
- every part number and order number that counts for it, each with the document that names it
- every contradiction, with the document and what it says, such as `another value: 10R [pos.csv]`

`factory-parts.tsv` stays on this computer, like `parts-table.tsv`. The website only uses `grades.tsv`. The program makes both from the same lines, so they can't disagree.

**`grades.tsv` has one line for each board,** one for each circuit board without a board file, and one for each module without a board that the program can read. It contains:

- the name of the board, or of the document that describes the circuit board instead, the grade or the reason why there is none, and whether the board is new
- the number of SMD components, the number of components that are unclear, and how many of them have a number and from which shop
- the placement files that belong to the board
- `contradictions`: the contradictions between the board and its placement files, with the references of the components and what each file says
- `lacking`: [what is missing](#how-does-the-program-work-out-the-grade) for a better grade, or for any grade at all. The field `missing` has the missing files, as in all other results
- `remarks`: the components that have no number or aren't marked as SMD. [They don't change the grade](#what-doesnt-change-the-grade)

The contradictions with BOMs, iBOMs and schematics are only in `factory-parts.tsv`, unless they concern a component in `lacking`, or explain in `remarks` why a component has no number. There are so many of them that nobody would read them in `grades.tsv`.

### Which grade does the whole module get?

Somebody who looks for modules that a factory can assemble needs one grade for each module and not for each board. So `answers.tsv` has one. The program works it out from the module's lines in `grades.tsv`:

- **Usually,** it is the lowest grade of all boards that have SMD components, because the factory needs all of them. `needs-cleanup` is the lowest, then comes `parts-identified`, and `cpl-ready` is the highest.
- **`no-smd`** only if no board has SMD components for the factory.
- **If one of the boards has no grade,** for example because its file is missing, the module has none either. `grade_reason` then names the board and says why. If the module has no board, the reason in `grades.tsv` counts.

### Examples: `module_grade(boards)`

| boards | result | Remark |
|---|---|---|
| `main: cpl-ready, control: no-smd` | cpl-ready | |
| `main: parts-identified, control: cpl-ready` | parts-identified | |
| `main: cpl-ready, control: needs-cleanup` | needs-cleanup | |
| `main: no-smd, control: no-smd` | no-smd | |
| `main: cpl-ready, control: missing` | | `grade_reason` is `control: missing` |
| `main: cpl-ready, control: no board file` | | `grade_reason` is `control: no board file` |

### Why can the two numbers of SMD components differ?

`answers.tsv` and `grades.tsv` both say how many SMD components a module has, but they answer different questions. `answers.tsv` counts what the builder needs, and `grades.tsv` counts what a factory has to place. So for some modules, both numbers are right although they differ:

- **Marks:** the maker has marked a component as `not fitted`, `not in BOM`, `not in placement file`, `board only` or optional. The two numbers [treat these marks differently](#what-do-the-makers-marks-mean-for-the-builder).
- **Not in the placement file:** the module has no board that the program can read, and only the BOM names the component. Then the factory doesn't get a position for it (seen in p218).

Every other difference shows that one of the numbers is wrong, or that the documents contradict each other. So at the end of each run, the program compares the references behind the two numbers. If a component is only in one of them, and none of these reasons explains it, the module is in `report.tsv` with the references of these components, and the program prints it. For modules without an answer or without a grade, there is nothing to compare.

The comparison only looks at whether there is such a mark, not at whether it explains the difference completely. It doesn't notice a mistake that is in both numbers either, for example if both of them count a BOM twice.

# When the program runs again

`python3 data/components/update.py` runs all four steps. Without other instructions, it reads the input from `data/components/input/` and writes the results into `data/components/current/`. For a trial, `--input` and `--output` name other folders. Usually only a few things have changed since the last run, and the program does only the work that these changes require. To know what has changed, it saves a fingerprint of everything that an outcome was made from: the documents, `places.tsv`, `skips.tsv`, `agent-paths.tsv`, `by-hand.tsv`, the word lists and the scripts. If all of these are the same as in the last run, the program keeps the outcome. It only tries again to read the documents that it couldn't read (see [Three principles](#three-principles)).

| What has changed | What the program does |
|---|---|
| Our other scripts have copied a new version of a BOM into the local repo | It reads this BOM again. Then it updates the parts table and the results of the modules that use it. A THT/SMD answer that comes from the board stays the same |
| We have changed how the program reads BOMs | It reads all BOMs again, but no other documents. Then it updates the modules whose saved components have changed |
| We have changed a rule or a word list that only step 3 or 4 uses | It doesn't read any document. It repeats step 3 or 4 |
| We have changed the entry of a module in `places.tsv`, for example its folder | It reads the documents in that folder that it hasn't read before. Then it updates this module, and every module that shares a document with it now or did before |
| Somebody has changed an answer by hand | It only updates the line of this module in `answers.tsv` |
| Our other scripts have added a copy of a missing document | It reads the document and updates the modules that use it |

The same documents, word lists and scripts always give the same results, on every computer. Only for a document that is missing or unreadable now, the results also depend on what an earlier run has saved. If a result is wrong, we correct the rule or the word list that caused it, not the result itself. The only exception are [THT/SMD answers by hand](#what-if-somebody-has-worked-out-the-answer-by-hand). So better rules can change results, and that is intended (d, 2026-12-23).

**The results of the run before** stay in `data/components/previous/`, so that we can compare the two (d, 2026-12-25). The next run replaces them. The program keeps only this one older run by itself, to save disk space, and it never reads it.

- **If a run changes no result,** the older run stays there. Otherwise, both folders would be the same.
- **If a run is interrupted,** the last complete results are kept. They become the older run after the next complete run.
- **If an older run is still needed,** for example to compare several runs with the same one, it is kept too (d, 2026-12-25). For this, somebody gives its folder another name that says what it is needed for. The program never changes or deletes such a folder.
- **A trial** in another folder doesn't change either of the two folders.

# How to change this page

Change this page or [crutch-post-beta.md](crutch-post-beta.md) first, and then the code. Before you add a rule, check it against [this guide](../evaluating-a-spec.md#what-belongs-in-the-spec-and-what-in-the-crutch). It helps to decide which of the two pages a sentence belongs on. The examples illustrate the rules and don't replace them. `python3 spec/components/spec_test.py` checks whether the program gives the results that the examples on both pages show. After a change, an agent reads the whole page to find contradictions.
