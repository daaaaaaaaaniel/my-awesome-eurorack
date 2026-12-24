# Component program: the three versions

**Now:** the specification is written, and there is no program code yet. An independent agent that saw only the pages in `spec/` has checked them once (2026-12-24), and its four findings are settled. In a second round, it tries the rules on real files. d says when the alpha begins.

## Alpha: the whole shape, but rough

- **What it is for:** a rapid prototype that shows whether the whole program works in this shape.
- **What it contains:** it aims at everything on [spec.md](spec.md), the specification of the alpha, so it isn't made smaller on purpose. But gaps are acceptable (d, 2026-12-23).
- **Before it starts:** a script fills `places.tsv` once from our list of modules, `data/modules.tsv`. For most modules, it can take over the folder. Where several modules share a folder, it has to name the files of each module. It also names the boards that today's results come from, and the schematics that exist today. So the first report shows the boards that nobody has decided about so far, and it can be long.
- **Before the saved components are pushed for the first time:** they are kept in our own repo (d, 2026-12-23), so they can become public. An agent looks at the free texts in them, mostly descriptions, and d decides with that knowledge. A push takes along everything that was committed before, so this holds for the first push after the saved components were committed, whatever that push is for.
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
- One module (p1155) gets too many THT components. The cause is only partly known.

*Which documents count*

- A version is only recognised by a number after `v` or `rev` in the path. Other old versions count as further boards.
- Two boards that differ only in the version number can be different circuits. Then one of them is left out.
- Boards of other designs in a module's folder count for the module until somebody has decided where they belong. So the results of the module can be wrong. They name such a board as new.
- Assembly templates and solder stencils count as boards.
- When one of a module's boards is unreadable, the program ignores the module's other boards and uses the next kind of document. This can replace a good source by a worse one.
- When a BOM doesn't name the packages, the answer is blank, even if the schematic would show them. When modules share a board, the answer is often blank, even if each module has a BOM of its own.
- When a maker publishes only one of several boards, the answer describes that board alone, and nothing warns us.
- When a module needs the same board twice, its parts are counted once.
- When a maker renames a module's folder, the module looks deleted. Its old results stay until `places.tsv` is corrected.
- When a module has two similar boards, a placement file can be given to the wrong one. If it fits both equally well, it is given to neither, and the grade can be too low.
- When two folders number the same two boards in opposite order, both boards count as old, and the module has no board.
- When a maker published two boards, but the schematic of only one, the warning in the generated BOMs names all components of the other board. When two boards have the same reference with the same value, and it is missing in one schematic, the warning doesn't name it.
- When one schematic covers a readable board and an unreadable one, the BOM from the schematic repeats the components of the readable board.
- The gerbers of a front panel look like a board without SMD components. When a module has no other document that the program can use, its answer is then wrongly `THT`.
- A module without a board gets no assembly grade, even if the maker published gerbers, a placement file and a BOM, and a factory could work with these.

- When a module has two boards and one of them exists only as a backup, this board is left out. By d's rule (2026-09-28), a backup is only left out if its original is there too.

*What our saved list can't show*

- Documents that a maker published somewhere else, for example on a website, or in another repo that the maker's repo only links to. The program calls them 'not available'.
- What a maker has changed since our other scripts saved the list.
- Some files of a deleted repo, if our saved list of that repo is only partial.
- What is inside a missing `.zip` file. Our other scripts don't keep `.zip` files over 5 MB, so these are missing in every run, unless they are in the backup.

*New modules that nobody notices*

- A new module without a board or a schematic, for example one with only a BOM or gerbers.
- A new module in a folder that `data/skips.tsv` names, or in a repo that has none of our modules.
- A new module whose board looks like a backup or an old version of a board that we have.
- A new module whose board replaces an old one under the same file name.
- A module whose schematic is already in the folder of another module today. When the script fills `places.tsv`, it names all schematics that exist, so the program doesn't report them, even if nobody has decided about them.

*Modules with boards in several repos*

- `places.tsv` has only one local repo for each module. One module (p29) has its boards in two repos, so the program finds only a part of them.

*Modules that share a board*

- Modules with different firmware on the same board get a blank when the board has SMD and THT parts.
- A passive module that shares a board with an SMD circuit is called SMD.
- When modules share a board, the generated BOM of each one contains the components of all of them.

*BOMs*

- When the maker's BOM covers only one of several boards, the program makes no BOM for the others.
- A table of pins, such as `D1` and `D2` of an Arduino in a README, is taken for a BOM. The module then gets no generated BOM, and without a board its THT/SMD answer can be blank.
- A BOM whose references mostly have four digits, such as `R1001`, isn't recognised.
- A short BOM in which one reference is there twice isn't recognised, because that is already more than one in ten.
- A BOM without references isn't recognised if its file doesn't have 'BOM' in its name.
- When a table has no headings, a row that happens to contain a word from `field-names.tsv` is taken for the headings.
- When a maker forgot a reference in a row, a component is missing, even if the quantity is right.
- A BOM in another language than English mostly leads to blanks.
- A BOM that lists an SMD and a THT option in one table is read as one build.
- When the BOM is newer than the board, the THT/SMD answer still follows the board.
- The same value written in two ways, such as `100n` and `0.1uF`, counts as two values. `1M` and `1m` count as the same value, because capitals don't matter.
- A useful column that the program doesn't recognise is only noticed when somebody reads the extraction report.
- In a BOM without headings, description, manufacturer, part number and order numbers aren't recognised.
- Names of parts such as `TL072` or `BC547` look like references. A column with mostly such names can be taken for the references, or isn't recognised.
- Part numbers aren't checked. A wrong or discontinued number counts as a part number.

*What nobody notices*

- If the program misses a component or misreads a value in a document, it doesn't notice. The beta adds a check for that.

*Text written by others*

- Files addressed to AI agents are recognised only by their name or folder. One with a name we don't know gets opened.
- Ordinary files can contain text addressed to AI agents too, for example in a cell of a BOM. It gets in when it stands in a saved field, mostly the description, and agents read the saved components later.
- Personal details, such as a name or an e-mail address, can get in the same way.

*What the specification doesn't say yet*

- How the lines of a PDF are divided into columns.
- Which gerber file is which layer, and how close an opening has to be to a drilled hole to lie on it.
- How to recognise a solder stencil, or the gerbers of a front panel.
- How a heading is compared with the words in `field-names.tsv`.
- Which cells mean yes in a column such as 'DNP', and which mean no in one such as 'Populate'.
- That columns with positions can only be recognised by their heading.
- What happens if a file, such as a README, contains several tables.
- What exactly a version number is, for example in `v1b`, `v1.10` or `psu_v2_170`.

## Beta: as good as today or better, with less work for the computer

- **What it is for:** it replaces today's scripts for the components, the parts table, the generated BOMs and the assembly grade.
- **What it doesn't replace:** our other scripts, such as those that download the makers' files and back them up.
- **What it contains:** everything on the corrected [spec.md](spec.md), without gaps. Its first job is to correct the rules with what the alpha showed. The old scripts are also searched for anything that the alpha forgot (d, 2026-12-23).
- **What it adds to the alpha:**
  - **A more thorough THT/SMD answer** (in the beta: d, 2026-12-24). The alpha uses only the first kind of document that names something other than panel hardware. d, 2026-12-23: 'This is not a good rule, but it seems fine for a prototype. In a future version, we need to be more thorough.' A small first step would be to go on to the next kind of document when one doesn't lead to an answer. The answer could also come from all documents of a module together, which is an idea of d's. The rule for it isn't written yet.
  - **A check that no component was missed.** The program counts the components of each document a second time in a simpler way. In a board, a schematic or an iBOM, it searches for the word that every component begins with. In a table, it counts the filled rows. If the second count is higher than the number of components or rows that the program has read or knowingly skipped, it has missed something. It then treats the document as unreadable.
  - **A check for misread values.** Whenever step 2 changes, an agent compares samples with the makers' documents.
  - **A connection to the main table** (`eurorack-open-source.csv`). The script that builds the main table starts the component program. For each module, it takes three results from it: the THT/SMD answer, the assembly grade of each board and a link to the generated BOMs (d, 2026-12-24). The grades of all boards stand in one cell, for example `main: parts-identified, control: no-smd`, or `control: missing` if a board has no grade. So the main table gets more columns. The numbers that are shown as evidence, such as the number of SMD components, come from the parts table.
  - **A look at every changed answer.** New answers are written on a branch. Before they are merged into `main`, an agent explains each difference: is it an improvement or a mistake? The maker's document decides (d, 2026-12-23).
- **Acceptable faults:** a blank with its reason. A wrong result is a fault that gets corrected.
- **Where its results go:** into the main table and onto the website.
- **Finished when:**
  - every difference from today's results is explained, and d has seen the differences and says yes
  - everything that reads a replaced file reads the new one, also the website and the script for the backup. Otherwise the backup misses files and nobody notices
  - the website no longer works out by itself which of a maker's BOMs belong to a module, but reads it from the component program
  - the replaced scripts are gone, and `CLAUDE.md` describes the new program

## Full version: what doesn't exist today

- **What it is for:** connecting the parts of all modules with the distributors that sell them.
- **What it contains** (d, 2026-12-23; the list isn't complete):
  - one consolidated list of all parts, each matched to distributors such as Tayda, Digi-Key and LCSC
  - the data and structures for connecting to the APIs of JLCPCB and Digi-Key
  - knowledge about parts that passes from one module to another. For example, when a board shows that a certain part number is SMD, that can settle the same part in another module's BOM. This knowledge comes only from boards. Otherwise the program would confirm its own guesses. It is kept in the consolidated list
- **Its rules** aren't on [spec.md](spec.md). The full version gets a specification of its own, and that also says which faults are acceptable and when it is finished.

The consolidated list isn't the parts table. The parts table has one line for each group of equal components in each document. The consolidated list has one entry for each real part, however many modules use it.

## What the component program needs from our other scripts

The component program doesn't download files and doesn't back them up (d, 2026-12-23). Our other scripts do that. It isn't decided whether a program of its own, the crawler, will be written for the downloading. [Its page](../crawler/spec.md) only collects what we already know. The component program relies on five things:

- **A local repo for each maker's repo,** with copies of all files that can be documents. `lists/file-types.tsv` says which endings such files have.
- **A repo index for each maker's repo.** This is our saved list of all files in the maker's repo, also of those that we have no copy of. There is one list for all our programs (d, 2026-12-24, see [the overview](../README.md#one-rule-for-all-functions)). The component program compares it with the local repo and so notices that a document is missing. It ignores files such as photos by itself, and a missing photo doesn't matter to it (d, 2026-12-23).
- **A fingerprint for each file in the repo index.** With it, the program notices that a document has changed, even if we don't have a copy of the new version yet.
- **Deleted modules stay.** If a maker deletes a module, we keep its files, so that the module keeps its results. [The notes on the crawler](../crawler/spec.md#what-d-has-decided) have the exact rule.

- **One list of the paths of files that are addressed to AI agents,** for all our programs.

**Where the alpha gets these from:** all five exist today, in or through `data/repofile.py`. But the makers' files aren't in one folder for each repo. They are stored under their fingerprints, partly in the file store and partly in the private backup. So the alpha needs a small part that lists the files of a repo and opens one of them, and only this part has to change if a crawler is written. It must use only the copies that are here, because `data/repofile.py` downloads a file or a list by itself when there is no copy. On 2026-12-24, there was a copy of all 1,497 boards and of 1,790 of 1,800 schematics in the folders of our modules.

Nothing looks for changes in the repos of our modules yet. Until something does, the report on undecided boards and schematics only shows those that are on today's lists, not what makers add later. The notes on the crawler also say [what has to happen](../crawler/spec.md#what-has-to-happen-when-a-maker-changes-something) before the component program can see a new file.

## Not decided yet

- Which version is the first to support modules that don't come from a GitHub repo. The alpha doesn't (d, 2026-12-23).
- Which version after the alpha looks into the other branches of makers' repos, to find out what they hold. d postponed this (2026-12-23). Until then, only the default branch of a repo is used, as today.
- How THT/SMD answers given by hand pass over to the rules. The beta needs this. The question concerns other functions too, so [the overview](../README.md#what-has-no-place-in-this-overview-yet) has it, with a proposal.
- Whether a new board that is on our saved list, but not on this computer yet, leaves the module's THT/SMD answer blank. By the present rule, it does. The alternative is to work out the answer from the other documents and to name the new board.
- Whether a module that only has an iBOM gets a generated BOM in a later version. In the alpha, it doesn't (d, 2026-12-24).
- How we recognise whether the alpha has worked. It is finished when it runs and shows which rules are wrong, but it isn't decided who looks at which results to find that out.
- Whether logos should be counted.
