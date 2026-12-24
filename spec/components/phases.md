# Component program: the three versions

**Now:** the specification is written, and there is no program code yet. d says when the alpha begins.

## Alpha: the whole shape, but rough

- **What it is for:** a rapid prototype that shows whether the whole program works in this shape.
- **What it contains:** it aims at everything on [spec.md](spec.md), the specification of the alpha, so it isn't made smaller on purpose. But parts may still be missing (d, 2026-12-23).
- **Before it starts:** a script fills `places.tsv` once from what is recorded today.
- **Before the saved components are pushed for the first time:** an agent looks at the free texts in them, mostly descriptions, and d decides with that knowledge. A push takes along everything that was committed before, so this holds for the first push after the saved components were committed, whatever that push is for.
- **Acceptable faults:** errors in the rules on [spec.md](spec.md), wrong values, components that aren't recognised, files that the program fails to open, long runs, and missing parts of the program. The alpha lists what is missing, so that nobody takes a gap for a result.
- **Where its results go:** only into `data/components/`, also the parts table and the generated BOMs. Today's files, the main table and the website stay as they are.
- **Finished when:** the program runs from start to end and shows whether the shape works, and which rules are wrong.

**Known shortcomings**

Some are errors in the rules, others are gaps. They are written down here without a solution.

*What a component is*

- Displays and test sockets in the shape of a DIP chip are taken for chips.
- Footprints that take an SMD or a THT part are taken for SMD.
- Ordinary jacks drawn on flat pads are taken for SMD.
- A size guide printed on a board, with one footprint of each size, counts as parts.
- A known word can mean something else. A chip with the value 'LED driver' is taken for an LED when its footprint has no word that names a kind.
- An SMD LED whose footprint only names a size, such as `0805`, is called `other`. The THT/SMD answer stays the same.
- One module (p1155) gets too many THT parts. The cause is only partly known.

*Which documents count*

- A version is only recognised by a number after `v` or `rev` in the path. Other old versions count as further boards.
- Two boards that differ only in the version number can be different circuits. Then one of them is left out.
- Boards of other designs in a module's folder count for the module when no module is recorded for them.
- Assembly templates and solder stencils count as boards.
- When a maker publishes only one of several boards, the answer describes that board alone, and nothing warns us.
- When a module needs the same board twice, its parts are counted once.
- Documents that a maker keeps in a second repo and only links from the first aren't found.
- When a maker renames a module's folder, the module looks deleted. Its old results stay until `places.tsv` is corrected.
- When a module has two similar boards, a placement file can be given to the wrong one.

*Modules that share a board*

- Modules with different firmware on the same board get a blank when the board has SMD and THT parts.
- A passive module that shares a board with an SMD circuit is called SMD.

*BOMs*

- A BOM in another language than English mostly leads to blanks.
- A BOM that lists an SMD and a THT option in one table is read as one build.
- When the BOM is newer than the board, the THT/SMD answer still follows the board.
- When a BOM line has a quantity of 4 but names 3 references, 3 components are saved, and nothing warns us.
- The same value written in two ways, such as `100n` and `0.1uF`, counts as two values.
- A useful column that the program doesn't recognise is only noticed when somebody reads the notes about it.
- In a BOM without headings, description, manufacturer, part number and order numbers aren't recognised.
- Names of parts such as `TL072` or `BC547` look like references. A column with mostly such names can be taken for the references, or isn't recognised.
- Part numbers aren't checked. A wrong or discontinued number counts as a part number.

*What nobody notices*

- A wrongly read value isn't noticed by the program.
- Both counts of a document can miss the same kind of entry. Then nothing warns us.

*Text written by others*

- Files addressed to AI agents are recognised only by their name or folder. One with a name we don't know gets opened.
- Ordinary files can contain text addressed to AI agents too, for example in a cell of a BOM. It gets in when it stands in a saved field, mostly the description, and agents read the saved components later.
- Personal details, such as a name or an e-mail address, can get in the same way.

## Beta: as good as today or better, with less work for the computer

- **What it is for:** it replaces today's scripts for the components, the parts table, the generated BOMs and the assembly grade.
- **What it doesn't replace:** the scripts that get files and back them up.
- **What it contains:** everything on the corrected [spec.md](spec.md), without gaps. Its first job is to correct the rules with what the alpha showed. The old scripts are also searched for anything that the alpha forgot (d, 2026-12-23).
- **Acceptable faults:** a blank with its reason. A wrong result is a fault that gets corrected.
- **Where its results go:** into the main table and onto the website.
- **Finished when:**
  - every difference from today's results is explained, and d has seen the differences and says yes
  - everything that reads a replaced file reads the new one, also the website and the script for the backup. Otherwise the backup misses files and nobody notices
  - the replaced scripts are gone, and `CLAUDE.md` describes the new program

## Full version: what doesn't exist today

- **What it is for:** connecting the parts of all modules with the distributors that sell them.
- **What it contains** (d, 2026-12-23; the list isn't complete):
  - one consolidated list of all parts, each matched to distributors such as Tayda, Digi-Key and LCSC
  - the data and structures for connecting to the APIs of JLCPCB and Digi-Key
  - knowledge about parts that passes from one module to another. For example, when a board shows that a certain part number is SMD, that can settle the same part in another module's BOM. This knowledge comes only from boards. Otherwise the program would confirm its own guesses. It is kept in the consolidated list
- **Its rules** aren't on [spec.md](spec.md). The full version gets a specification of its own, and that also says which faults are acceptable and when it is finished.

The consolidated list isn't the parts table. The parts table has one line for each group of equal components in each document. The consolidated list has one entry for each real part, however many modules use it.

## What this program needs from the scripts that get the files

Getting files and backing them up isn't part of this program (d, 2026-12-23). It needs:

- copies of all files that can be documents. `lists/file-types.tsv` says which endings these have
- a fingerprint for each of these files, also for those without a copy. Otherwise nobody sees that the saved components come from an older version
- the names of the files without a copy
- the files of a deleted repo or module stay in the local repo, so that the module's results stay (d, 2026-12-23). A single file that the maker removes doesn't stay

## Not decided yet

- Which version is the first to support modules that don't come from a GitHub repo. The alpha doesn't (d, 2026-12-23).
- Which version after the alpha looks into the other branches of makers' repos, to find out what they hold. d postponed this (2026-12-23). Until then, only the default branch of a repo is used, as today.
- How THT/SMD answers given by hand pass over to the rules. The beta needs this.
- Whether the THT/SMD answer should come from all documents of a module together (an idea of d's), and whether logos should be counted.
