# Components: overview of the specification

Where the work stands is in [phases.md](phases.md). On all pages, facts that still have to be looked up are marked 'to check', and examples that aren't from a real document are marked 'invented'.

This specification describes a program that saves which components each module's files name, and the results that are worked out from that.
It comes from GitHub issue 31. This file is the overview; the other pages describe one part each and are listed at the end.
The pages describe the full version of the program. In which order it is built, what is good enough in earlier versions, and which improvements could follow is in [phases.md](phases.md).

**The goal of the specification:** a new agent can rebuild the program from it alone and get the same results.

## What the program is for

- **Every file is opened once.** What it says is saved, and everything else is worked out from that.
- **Every result rests on the same saved components,** so two results can't disagree about what a file says.
- **Every result is up to date,** whatever an agent was asked to do.
- **Nothing is guessed.** What can't be told from a file is a question that somebody answers, and the answer is recorded.

## Words used here

| Word | Meaning |
|---|---|
| **component** | one thing a document lists, with its reference (R11), value (470R) and footprint, the shape it is soldered to (0603) |
| **document** | a file made by the module's maker that names components or shows how they are soldered. The kinds are in the next table |
| **extraction** | the step in which a script opens a document and saves its components |
| **saved components** | what the extraction saved, kept apart for each document |
| **recorded decision** | the answer of a person or an agent to something the scripts can't tell or would get wrong, written down in a table with the reason. The scripts follow it |
| **question** | something that needs a recorded decision and doesn't have one yet. The program lists its questions and never guesses the answer |
| **to count** | a document counts for a module when the module's results may be based on it. An older version of a board, for example, doesn't count |
| **result** | something worked out from the saved components: the THT/SMD answer, the parts table, a generated BOM or the assembly grade |
| **fingerprint** | a short code calculated from a file's contents. When the contents change, the code changes |
| **page** | one file of this specification |

**Kinds of document,** with real files. Paths start at the top of the maker's repo:

| Kind | Example |
|---|---|
| board | `v1.0/KiCAD/Passive LPG 1U/Passive LPG 1U.kicad_pcb` (KiCad, p205), `LMNC VCO - v1.2.brd` (Eagle, p222) |
| schematic | `v1.0/KiCAD/Passive LPG 1U/Passive LPG 1U.kicad_sch` and `v1.0/Schematics/Passive LPG 1U_schematics_v1.0.pdf` (p205) |
| interactive BOM | `KiCad_Project/bom/mHz_oscillator.html` (p226) |
| BOM | `Performance VCO BOM.xlsx` (p222), `Rev 2.023 BOM and Build.pdf` (p28) |
| placement file: where a machine puts each component | `v1.0/Gerber_for_JLCPCB/Main/positions.csv` (p205) |
| gerbers: the drawings a factory makes the bare board from | `v1.0/Gerber_for_JLCPCB/Main/Passive_LPG_1U_main.zip` (p205) |

A KiCad project file (`.kicad_pro`) holds only settings and names no components, so it isn't a document here.

**The results.** They are separate, and each can be updated without the others:

- **THT/SMD answer:** THT, SMD, both or blank, one for each module.
- **Parts table:** the saved components of every module in one table, from all its documents: boards, schematics and the BOMs the maker published.
- **Generated BOM:** a BOM that we make from a module's board or schematic, because the maker published none that can be extracted.
- **Assembly grade:** whether a factory could solder the module's SMD components from the files.

## How it works

| Step | What happens | Page |
|---|---|---|
| 1. Find the documents | List the files that belong to a module and could name components. Leave out what doesn't have to be opened, such as a second file with the same contents | [documents.md](documents.md) |
| 2. Extract | Open each document once and save every component in it, in one standard form. Only record what is there; calculate nothing | [extraction.md](extraction.md), [saved-components.md](saved-components.md) |
| 3. Decide which documents count | Tell versions, copies and different boards apart, by comparing their components. Say what kind of thing each component is | [counting.md](counting.md) |
| 4. Work out the results | Each by its own rules. No result opens a maker's file | [results.md](results.md) |

**Why a choice is made both before and after the extraction.** For some files it is certain without opening them that they say nothing new: that is step 1. Other choices need the
contents. Whether `v2` is a new version of `v1` or a different circuit can only be told by comparing their components: that is step 3. Little work is lost by it, because a
document is opened once and not again until its contents change. The same goes for a file that turned out not to be a document.

Steps 1 and 2 depend on the files, steps 3 and 4 on the saved components. So a changed rule in step 3 or 4 never makes the program open the files again.

### What a script does, and what a person or an agent does

Makers write their files in many ways. A board file has a fixed form, so a script can extract it without any doubt. A BOM is written freely: one maker calls a column
'Designator', another 'Parts', and a PDF may have no real columns at all. The program deals with that in three ways, always in this order:

1. **The script recognises it.** The common headings and names are in lists that belong to this specification.
2. **The script isn't sure.** It raises a question and doesn't guess. An agent opens the document, sees what the
   column means, and records that. From then on the script extracts the document with that decision.
3. **A script can't open it usefully,** as with a PDF or a picture. An agent copies the BOM into a table with our headings, word for word. That copy is called a **transcript**. It is saved with the
   name of the original and extracted like any other BOM.

So whatever needs interpretation is interpreted once, written down with its reason, and visible to everybody. Running the program again gives the same saved components.

**Example (made up):** a BOM has the headings 'What', 'How many' and 'Where'. None is in the list. The script asks what they mean. An agent sees that 'Where' holds R1, R2 and C4,
records 'Where = reference, How many = quantity, What = value', and the BOM is extracted.

### The program a file was made with doesn't matter after step 2

KiCad, Eagle and EasyEDA files are written differently, so each needs its own extraction. After that, a board is a board and a schematic is a schematic: the same rules apply
to all three (d, 2026-12-23). Something that only one of them can record is saved when it is there, and blank for the others. A rule that treats them differently needs
a reason, written beside the rule.

## What is saved

**For each document:** where it comes from, what kind it is, its fingerprint, whether something went wrong, and its components.

**For each component, as the document writes it:** its reference, value and footprint; its solder pads; the side of the board; its marks, such as 'do not fit'; whether it
is linked to the schematic; the quantity on a BOM line; and every other field the designer filled in, such as a part number.

- **Nothing is merged or corrected.** Two documents that disagree are both saved as they are.
- **A blank means that the document doesn't say.** It never means zero, and never that something went wrong; that is saved with the document.
- **Gerbers name no components.** For them, the program saves facts about pads and drilled holes.

[saved-components.md](saved-components.md) explains every field.

### Example: Performance VCO (p222)

The board and the BOM disagree about R11, and the two chips U1 and U2 are swapped. Both stay as they are:

| Document | Reference | Value | Footprint | Pads |
|---|---|---|---|---|
| `LMNC VCO - v1.2.brd` | R11 | 470R | rcl:0207/10 | 2 drilled |
| `LMNC VCO - v1.2.brd` | U1 | TL072CP | TL072CP:DIP254P762X508-8 | 8 drilled |
| `LMNC VCO - v1.2.brd` | U2 | TL074CN | TL074CN:DIP254P762X508-14 | 14 drilled |
| `Performance VCO BOM.xlsx` | R11 | 470K | | |
| `Performance VCO BOM.xlsx` | U1 | TL074 | | |
| `Performance VCO BOM.xlsx` | U2 | TL072 | | |

## Which documents each result uses

Only documents that count for the module are used, except in the parts table, which shows them all.

| Result | Documents |
|---|---|
| THT/SMD answer | one kind of document, the first in this order that settles it: board, interactive BOM, BOM, schematic, gerbers |
| Parts table | all documents that name components; the ones that don't count are marked |
| Generated BOM | the board, because it shows what is soldered. Where board and schematic agree, the fields that only the schematic has are added, such as part numbers. Where they disagree, two BOMs are made, one from each, with a warning. Without a board: the schematic |
| Assembly grade | the boards, and the files meant for a factory: gerbers, placement files and the BOMs that go with them |

## What is updated, and when

**The rule: when a document changes, the results that use it are worked out again. Nothing else is.** The same goes for a change in our own scripts, lists and recorded
decisions: only what depends on them is done again.

These examples explain the rule and add nothing to it:

| What changed | Extracted again | Worked out again |
|---|---|---|
| The maker corrects a BOM | that BOM | the parts table; the THT/SMD answer or the assembly grade only if it uses that BOM |
| The maker corrects a schematic | that schematic | the parts table, and the generated BOM if there is one |
| We change the rules for THT/SMD | nothing | the THT/SMD answers |
| We change the script that extracts Eagle boards | all Eagle boards | the results of modules whose saved components came out different |

Changes are noticed by comparing fingerprints, and building the main table starts the check. When a THT/SMD answer would change, the new one is **provisional** until the
difference has been explained; until then the current one is shown. All of this is in [updating.md](updating.md).

## When something is missing or wrong

| What happens | What the program does |
|---|---|
| A document can't be fetched or opened | names it, keeps what was saved before, and never treats it as empty |
| A document opens but holds no components | saves that as a fact, with the document |
| A document can be understood in more than one way | raises a question, and uses the document only once it is answered |
| A component can't be recognised | says so. A result only stands when it would be the same whatever the component is |
| Two documents contradict each other | saves both; each result uses the document its rule names |
| No document settles a result | leaves the result blank; it never guesses |
| The file is addressed to AI agents | never opens it |

## How we notice a mistake

The design has two safeguards that work independently of each other.

1. **Every document is counted twice.** The extraction says how many entries of the file it dealt with. A second, much simpler count says how many there should be: in a KiCad
   board, for example, how often the word that begins a component occurs. When the two numbers differ, the extraction missed something, and the program says so.
2. **A module's documents confirm each other.** A board, its schematic and its BOM describe the same module, and they are kept apart. A component that is in one and not in
   another stands out. It can be a mistake in our extraction, or a real difference between the maker's documents. Either way it can be shown, or the information can be
   put together from both.

The first safeguard is for every document. The second needs a comparison between a module's documents. The full version only compares board and schematic, for the generated BOMs; comparing all of them is
planned as an improvement ([phases.md](phases.md)). It only helps where a
module has more than one document.

## Keeping the specification and the code together

- The page of a part is finished before the code of that part is written. When the behavior has to change, the page changes first.
- If the code does something that these pages don't say, that is a mistake.
- The pages have tables with examples. A test reads them from the page itself and tries them on the code ([tests.md](tests.md)).
- The word lists in `lists/` are part of the specification, and the program uses those same files. So a list can't differ between the two.
- Plans are only in [phases.md](phases.md), so that nobody takes a plan for a rule.
- Every page begins with what must be true and what could go wrong. Its rules follow from that, and each has its reason. 'd' with a date means that d, the project's owner, decided it.

## The pages of this specification

All in `spec/components/`.

| Page | Covers |
|---|---|
| `overview.md` | this file |
| [`phases.md`](phases.md) | the plan for the work: the phases of development, and what each version can do |
| [`documents.md`](documents.md) | step 1: which files are documents, and which are left out before they are opened |
| [`extraction.md`](extraction.md) | step 2: one section for each kind of document |
| [`saved-components.md`](saved-components.md) | step 2: every saved field, what it means, and what a blank means |
| [`counting.md`](counting.md) | step 3: which documents count, and what kind of thing each component is |
| [`results.md`](results.md) | step 4: one section for each result |
| [`updating.md`](updating.md) | what starts an update, what is done again, provisional answers |
| [`tests.md`](tests.md) | how the examples are run, and the other checks |
| [`files.md`](files.md) | which script and which table does what, and what the program takes from the rest of the project |
| `lists/` | the word lists that the pages refer to |
