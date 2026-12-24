# What the project's programs have to do

This page gives an overview of the functions that the project needs, with one line for each (d, 2026-12-24). It lists functions, not programs. It isn't decided whether each function gets a program of its own, or whether one program does several of them. For example, one program could find, download and back up the makers' files (d, 2026-12-24).

| Function | What it does | Page |
|---|---|---|
| **components** | reads documents and extracts component information. From this, it works out the parts table, the THT/SMD answer, the generated BOMs and the assembly grade | [specification](components/spec.md), [versions](components/phases.md) |
| **crawler** | finds what has changed in the makers' repos that we have, and finds repos that d has newly starred | [first notes](crawler/spec.md) |
| **download** | gets the files from GitHub after d's yes, and saves them on this computer together with the newer list of files | in the notes on the crawler |
| **backup** | keeps private copies of files that could disappear | no page yet |
| **modules** | records which repos we take. It finds possible modules in them, and records what is a module, what isn't, and where the files of each module are | no page yet |
| **details** | collects what isn't about components: maker, type, licence, schematic and layout, panel and HP, photos, build guides and links | no page yet |
| **table** | puts the information about all modules together and makes `eurorack-open-source.csv` from it | no page yet |
| **website** | shows the modules, their details and their documents | no page yet |

## What has no place in this overview yet

- Checking results before they are published, and showing what a person has to decide.
- The list of commercial DIY modules, and the list of cases.

## Where functions overlap

These are notes, not solutions.

- **Schematic and layout:** the component program already finds the boards, schematics and gerbers that it can use. The function `details` also needs schematics that are PDFs or pictures.
- **BOMs:** the component program reads BOMs in the maker's repo, also a table with references inside a README. Shopping carts and online sheets are only links, and so are BOMs that the program can't read, such as pictures. The links belong to `details`. If a module has only such a BOM, the component program still generates one.
- **Which documents count:** `modules` only records where the files of a module are. Which of them count, such as the newest version and not a backup copy, is decided in step 3 of the component program. `details` needs the same decision, for example to link the current schematic. If two functions decide this separately, they can disagree.
- **Deleted files:** both `download` and `backup` keep files that a maker has deleted.
- **Noticing changes:** the crawler looks for changes in the repos of our modules. The repos that we have left out also have to be checked for changes, and today a script of its own does that.
