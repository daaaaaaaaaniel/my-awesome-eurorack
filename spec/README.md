# What the project's programs have to do

This page gives an overview of the functions that the project needs, with one line for each (d, 2026-12-24). It lists functions, not programs. It isn't decided whether each function gets a program of its own, or whether one program does several of them. For example, one program could find, download and back up the makers' files (d, 2026-12-24).

[How to evaluate a spec](evaluating-a-spec.md) helps to decide whether a page in this folder is good enough to build from.

## One rule for all functions

**Each fact is worked out by one function only, and all the others read it** (d, 2026-12-24).

- **Why:** if two functions work out the same fact, they can disagree. For example, the website could show a BOM from version 2 of a module next to a schematic from version 1.
- **What it costs:** a mistake reaches every function that reads the fact. But it has to be corrected in one place only.

## The functions

| Function | What it does | Page |
|---|---|---|
| **components** | reads documents and extracts component information. From this, it makes the parts table, which lists the components of each module. It also works out the THT/SMD answer, the generated BOMs and the assembly grade of each board | [specification](components/spec.md), [versions](components/phases.md) |
| **crawler** | makes the list of files of each maker's repo, finds what has changed in these repos, and finds repos that d has newly starred | [first notes](crawler/spec.md) |
| **download** | gets the files from GitHub after d's yes, and saves them on this computer together with the newer list of files | in the notes on the crawler |
| **backup** | keeps private copies of files that could disappear | no page yet |
| **modules** | records which repos we take. It finds possible modules in them, and records what is a module, what isn't, and where the files of each module are | no page yet |
| **details** | collects what isn't about components: maker, type, licence, schematic and layout, panel and HP, photos, build guides and links | no page yet |
| **table** | makes the main table, `eurorack-open-source.csv`. The main table has one row for each module, with everything that somebody needs to know about the module and that fits into one cell. From `components`, that is the THT/SMD answer, the assembly grade of each board and a link to the generated BOMs (d, 2026-12-24). The rest comes from `modules` and `details`. Longer lists, such as the parts table and the BOMs themselves, stay in their own files, and the main table links to them. `table` works nothing out itself, it only brings together what the other functions have saved | no page yet |
| **website** | shows the modules, their details and their documents | no page yet |

## Where gaps are recorded

A gap is recorded as soon as somebody uncovers it, and it stays recorded until it is resolved (d, 2026-12-24).

- **Gaps between the functions:** on this page, in the sections 'What has no place in this overview yet' and 'Where functions still overlap'.
- **Gaps in the component program:** in [phases.md](components/phases.md), under 'Known shortcomings' and 'Not decided yet'.
- **Gaps in the crawler:** in [its notes](crawler/spec.md), under 'What isn't solved' and 'What isn't decided'.

## What has no place in this overview yet

- Checking results before they are published, and showing what a person has to decide.
- The list of commercial DIY modules, and the list of cases.

## Who works out what

The rule settles these cases, in which two functions need the same fact:

| Fact | Worked out by | Read by |
|---|---|---|
| Which files a maker's repo contains | `crawler`. It makes one full list for each repo, with every file | all functions. Each one ignores the files that it doesn't need |
| What has changed in a repo | `crawler`, also for repos that we have left out | `download`, `modules` |
| Which boards, schematics, gerbers and BOMs a module has, and which of them count, for example only the newest version | `components`, for now. It saves this in `module-documents.tsv` | `details`. It adds what `components` doesn't read: schematics as PDFs or pictures, and links to shopping carts and online sheets |

## Where functions still overlap

These are notes, not solutions. In the first four cases, two functions still work out the same fact:

- **Which files belong to a module:** `modules` records the folder of a module. `components` works out which documents in this folder belong to the module, and `details` has to do the same for photos, panels and licences.
- **Which version counts:** `components` decides this only for the documents that it reads. For schematics as PDFs or pictures and for panels, `details` would have to decide it.
- **Which files are missing:** `components` works this out for its results, and `download` has to know it too.
- **Where a new module could be:** `components` reports boards and schematics that belong to no module, and `modules` looks for possible modules.

**Proposal for three of these cases, not decided:** `modules` works out once, for all files, which module a file belongs to, and whether the file is current, an older version, a backup or an identical copy. It also reports where a new module could be. For this, it needs only the paths, the fingerprints and our own decisions, and doesn't open any file. Each function then decides for itself whether it can use a file. For example, a board without components belongs to the module, but `components` can't use it.

This makes sure that all functions give the same answer. It doesn't make sure that the files fit together: if a maker changes only the board, the panel of version 1 is still the right one for the board of version 2.

The alpha doesn't depend on this. The rules would move only when `modules` has a specification of its own.

The rule doesn't settle the other two cases, because they aren't about a fact:

- **Deleted files:** both `download` and `backup` keep files that a maker has deleted.
- **Generated BOMs:** if a module's only BOM is a shopping cart or an online sheet, `components` still generates a BOM.
