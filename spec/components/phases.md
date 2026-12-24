# Component program: the three versions

**Now:** the alpha is finished, and the work towards the beta begins (d, 2026-12-24). An external agent has built the alpha, and it runs from start to end. Its code is in [data/components](../../data/components/README.md), exactly as the agent delivered it. Its results aren't in our repo: git ignores them until d has decided about them. The script that fills the input folder isn't written yet. The faults that it showed are recorded for the beta, among the [known shortcomings](#alpha-the-whole-shape-but-rough) and in [crutch-beta.md](crutch-beta.md).

**What the test of the alpha showed** (another agent ran it and compared the results, 2026-12-24):

- **Eleven modules that an independent agent had worked out by hand:** all THT/SMD answers match, also the ones that are blank because the documents don't settle them. [review-results-dad673804.tsv](review-results-dad673804.tsv) has them. They were worked out with the version dad673804 of the pages. For p754, the later corrections change the answer, and the alpha gives the new one.
- **987 other modules from 367 repos:** no repo failed, and every module has a result.
- **Compared with the main table:** 837 of these modules have a folder of their own, so they can be compared. For 565 of them, both the alpha and the main table have an answer, and 553 of these answers are the same. Only the alpha has an answer for 19 modules, and only the main table for 115. That is partly because the input for the test wasn't complete.
- **Time:** the first run took 27 minutes. A second run without changes took a few minutes.

**How the specification was checked:** an independent agent that saw only the pages in `spec/` has checked them in two rounds (2026-12-24). In the second round, it tried the rules on the real files of eleven modules. Its verdict was: 'Yes: I could now build the alpha from these pages.' All of its findings are settled. The first try of steps 1 and 2 then showed faults in the rules for BOMs, and these are corrected.

## Alpha: the whole shape, but rough

- **What it is for:** a rapid prototype that shows whether the whole program works in this shape.
- **What it contains:** it aims at everything on [spec-alpha.md](spec-alpha.md), the specification of the alpha, so it isn't made smaller on purpose. But gaps are acceptable (d, 2026-12-23). [crutch-alpha.md](crutch-alpha.md) adds the patterns that `spec-alpha.md` doesn't have.
- **Who writes it:** an external agent, in a clean room (d, 2026-12-24). It sees only the pages and some example files, not our old scripts. So it follows the specification and doesn't take over the faults of the old scripts.
- **Language:** Python, and not Rust for now (d, 2026-12-24). Python has good tools for the many kinds of files, and the rules will change often. Speed matters less, because the program reads each document only once. If a step is too slow, it can be rewritten alone later, because the steps only hand files to each other.
- **Where it runs:** in the project's Linux container (Ubuntu 24.04 and Python 3.12, with `pdftotext`, LibreOffice, and the Python packages `openpyxl` and `xlrd`). On d's computer itself, `pdftotext` isn't installed.
- **Before it starts:** a script fills `places.tsv` once from our list of modules, `data/modules.tsv`. For most modules, it can take over the folder. Where several modules share a folder, it has to name the files of each module. It also names the boards that today's results come from, and the schematics that exist today. So the first report shows the boards that nobody has decided about so far, and it can be long.
- **Before the saved components are pushed for the first time:** they are kept in our own repo (d, 2026-12-23), so they can become public. An agent looks at the free texts in them, mostly descriptions, and d decides with that knowledge. A push takes along everything that was committed before, so this holds for the first push after the saved components were committed, whatever that push is for.
- **Acceptable faults:** errors in the rules on [spec-alpha.md](spec-alpha.md), what the patterns in [crutch-alpha.md](crutch-alpha.md) get wrong, wrong values, components that aren't recognised, files that the program fails to open, long runs, and missing parts of the program. The alpha lists what is missing, so that nobody takes a gap for a result.
- **Where its results go:** only into `data/components/`, also the parts table and the generated BOMs. Today's files, the main table and the website stay as they are.
- **Finished when:** the program runs from start to end and shows whether the shape works, and which rules are wrong.

**Known shortcomings**

Some are errors in the rules, others are gaps. They are written down here without a solution. What the patterns in [crutch-alpha.md](crutch-alpha.md) get wrong stands there, with each pattern.

*What a component is*

- Displays and test sockets in the shape of a DIP chip are taken for chips.
- Footprints that take an SMD or a THT part are taken for SMD. For the beta, [d has decided otherwise](#beta-as-good-as-today-or-better-with-less-work-for-the-computer).
- Ordinary jacks drawn on flat pads are taken for SMD.
- Jacks, pots, switches and LEDs that are connected with wires are missing in the generated BOM, and nothing says so. On the board, they are only pads for the wires, and these count as `not a component`. [The beta or a later version](#beta-as-good-as-today-or-better-with-less-work-for-the-computer) is meant to solve this.
- Boards in the oldest format of KiCad, which also end in `.brd`, count as unreadable.
- A size guide printed on a board, with one footprint of each size, counts as parts.
- When a part with drilled pads has a name that the word lists don't know, its kind stays unknown, even if it is only a switch, such as `SP4T` or `ON-OFF`. The answer can then stay blank or become `both`. About 17 modules with a board are blank for a reason like this. It probably also explains why p1155 gets too many THT components.

*Which documents count*

- Boards of other designs in a module's folder count for the module until somebody has decided where they belong. So the results of the module can be wrong. They name such a board as new.
- Assembly templates count as boards.
- When a maker's board is empty, but there is a backup of it, the backup counts as a board of its own, because the program leaves out empty boards before it looks for backups. If we have no copy of the backup, the answer is blank. This happens in 11 modules, for example p70, p212 and p266.
- When one of a module's boards is unreadable, the program ignores the module's other boards and uses the next kind of document. This can replace a good source by a worse one.
- When a BOM doesn't name the packages, the answer is blank, even if the schematic would show them. When modules share a board, the answer is often blank, even if each module has a BOM of its own.
- When a maker publishes only one of several boards, the answer describes that board alone, and nothing warns us.
- When a module needs the same board twice, its parts are counted once.
- When a maker renames a module's folder, the module looks deleted. The script that fills the input folder keeps the files of deleted modules in the repo index, so the old results stay until `places.tsv` is corrected.
- When a placement file fits two boards equally well, it is given to neither, and the grade can be too low.
- When a maker published two boards, but the schematic of only one, the warning in the generated BOMs names all components of the other board. When two boards have the same reference with the same value, and it is missing in one schematic, the warning doesn't name it.
- When a schematic and a board name the same parts differently, such as `Pi` and `Pi1`, the module gets two nearly equal BOMs (seen in p181 and p182).
- When one schematic covers a readable board and an unreadable one, the BOM from the schematic repeats the components of the readable board.
- A module without a board gets no assembly grade, even if the maker published gerbers, a placement file and a BOM, and a factory could work with these.

*What our saved list can't show*

- Documents that a maker published somewhere else, for example on a website, or in another repo that the maker's repo only links to. The program calls them 'not available'.
- What a maker has changed since our other scripts saved the list.
- Some files of a deleted repo, if our saved list of that repo is only partial.
- What is inside a missing `.zip` file. Our other scripts don't keep `.zip` files over 5 MB, so these are missing in every run, unless they are in the backup.

*New modules that nobody notices*

- A new module without a board or a schematic, for example one with only a BOM or gerbers.
- A new module in a folder that `skips.tsv` names, or in a repo that has none of our modules.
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
- When a maker forgot a reference in a row of a BOM, the component gets no order number from this BOM, and the grade can be too low.
- When a maker published a BOM twice with small differences, for example a corrected copy, its components are in the parts table twice, and the answer can stay blank.
- A BOM in another language than English mostly leads to blanks.
- A BOM that lists an SMD and a THT option in one table is read as one build.
- A row with the quantity 0 leaves the answer open (seen in p379).
- A row with a total, such as 'total parts: 65', counts as 65 components. Then the answer can stay blank.
- When the BOM is newer than the board, the THT/SMD answer still follows the board.
- A useful column that the program doesn't recognise is only noticed when somebody reads the extraction report.
- In a BOM without headings, description, manufacturer, part number and order numbers aren't recognised.
- Part numbers aren't checked. A wrong or discontinued number counts as a part number.

*Runs that differ*

- Now and then, the program can't read a PDF, although nothing is wrong with it. In the big test, this happened with 10 PDFs. The next run reads them, because the program tries unreadable documents again. So a new run is only complete after a second one, and two runs can give different results.
  - **The cause** (found on 2026-12-24): for each PDF, the program puts a temporary file into the output folder, deletes it at once, and still reads from it. If the output folder is shared between the Mac and the container, this sometimes fails. In a trial, 5 of 1,021 attempts failed there, and none of 1,136 in the container's own folder.
  - **The solution for the beta:** the temporary file goes into the container's own folder. The place in the code is `pdf_text` in `data/components/patterns.py`.

*What nobody notices*

- If the program misses a component or misreads a value in a document, it doesn't notice. The beta adds a check for that.

*Text written by others*

- Files addressed to AI agents are recognised only by their name or folder. One with a name we don't know gets opened.
- Ordinary files can contain text addressed to AI agents too, for example in a cell of a BOM. It gets in when it stands in a saved field, mostly the description, and agents read the saved components later.
- Personal details, such as a name or an e-mail address, can get in the same way.

## Beta: as good as today or better, with less work for the computer

- **What it is for:** it replaces today's scripts for the components, the parts table, the generated BOMs and the assembly grade.
- **What it doesn't replace:** our other scripts, such as those that download the makers' files and back them up.
- **Its specification:** [spec-beta.md](spec-beta.md), with the patterns in [crutch-beta.md](crutch-beta.md) and the word lists in `spec/components/lists/`. All three began as copies of those of the alpha. [spec-alpha.md](spec-alpha.md), [crutch-alpha.md](crutch-alpha.md) and `lists-alpha/` stay as an archive and don't change any more (d, 2026-12-24).
- **What it contains:** everything on `spec-beta.md` and `crutch-beta.md`. The first job is to correct the rules there with what the alpha showed. The old scripts are also searched for anything that the alpha forgot (d, 2026-12-23).
- **How we work on it.** 'First, I want the easiest fix. Later, I want the best fix.' 'Progress should drive towards the fast fixes first and the challenging ones later' (d, 2026-12-24). The workflow is d's, with a few additions:
  1. Pick an issue that can be fixed, the ones with a fast fix first. Modules with the same fault for the same reason belong to one issue.
  2. Find the easiest fix. If we already know a better one, try that out instead (d, 2026-12-24). Decide where the fix belongs: in the spec, in the crutch, in a word list, only in the code, or in several of these.
  3. Write the fix there.
  4. Run the program again on the modules that the fix can affect, because it can repair one module and break another. If the fix doesn't work, go back to step 2.
  5. Take the issue off the list of known faults.
  6. Move on to the next issue.

  If a better fix appears later, use it. If an issue needs a decision from d, write down the question and go on with the next issue.
- **What it adds to the alpha:**
  - **A more thorough THT/SMD answer** (in the beta: d, 2026-12-24). The alpha uses only the first kind of document that names something other than panel hardware. d, 2026-12-23: 'This is not a good rule, but it seems fine for a prototype. In a future version, we need to be more thorough.' A small first step would be to go on to the next kind of document when one doesn't lead to an answer. The answer could also come from all documents of a module together, which is an idea of d's. The rule for it isn't written yet.
  - **Components that the builder can solder either way.** Some footprints take an SMD or a THT part, and the maker leaves the choice to the builder. In the ILSE (p243), this holds for 42 resistors and 11 capacitors.
    - **What the answer is for** (d, 2026-12-24): '"THT" [...] is a sign that the build can be completed using only THT soldering (but perhaps there are exceptions).' So the answer only names soldering that the builder can't avoid.
    - **If the builder can skip all SMD soldering,** the answer is `THT`. So the ILSE is `THT` (d, 2026-12-19, confirmed 2026-12-24).
    - **If other components are SMD anyway,** the components with a choice don't count as THT, because the builder can solder them as SMD too. The answer is `both` only 'if a mix of SMD and THT is required (factoring all the other existing criteria)' (d, 2026-12-24).
    - **When this holds:** only if the documents show that the footprint takes both. If they don't say how a component is soldered, the answer stays open, as [spec-beta.md](spec-beta.md#what-if-the-documents-are-incomplete) says. A description such as 'DIP-14/SOIC-14' isn't enough, because it can simply name the packages in which a chip is sold.
    - **Not decided:** how such components count for the assembly grade.
    - **Where it goes:** the rule goes into `spec-beta.md`, and how the program recognises such footprints goes into `crutch-beta.md` or a word list.
  - **A check that no component was missed.** The program counts the components of each document a second time in a simpler way. In a board, a schematic or an iBOM, it searches for the word that every component begins with. In a table, it counts the filled rows. If the second count is higher than the number of components or rows that the program has read or knowingly skipped, it has missed something. It then treats the document as unreadable.
  - **A check for misread values.** Whenever step 2 changes, an agent compares samples with the makers' documents.
  - **A connection to the main table** (`eurorack-open-source.csv`). The script that builds the main table starts the component program. For each module, it takes three results from it: the THT/SMD answer, the assembly grade of each board and a link to the generated BOMs (d, 2026-12-24). The grades of all boards stand in one cell, for example `main: parts-identified, control: no-smd`, or `control: missing` if a board has no grade. So the main table gets more columns. The numbers that are shown as evidence, such as the number of SMD components, come from the parts table.
  - **A look at every changed answer.** New answers are written on a branch. Before they are merged into `main`, an agent explains each difference: is it an improvement or a mistake? The maker's document decides (d, 2026-12-23).
- **What it perhaps adds, or else a later version:**
  - **Parts that are connected with wires** ([issue 28](https://github.com/daaaaaaaaaniel/my-awesome-eurorack/issues/28)). Some jacks, pots, switches and LEDs aren't soldered to the board, but connected to it with wires. d, 2026-12-22: 'These are truly parts of the module, but they're connected by wires instead of PCB mounting. These should be included in the BOM.' This belongs to 'a future phase, potentially the beta' (d, 2026-12-24).
    - **What makes it difficult:** one pad isn't one part. A pot has two or three pads, a pad for ground has no part of its own, and some wires only lead to another board of the module. Pads for testing look the same, but aren't parts. Often the file doesn't say which part a pad belongs to.
    - **Not decided:** how the BOM shows these parts. Today's BOMs from Eagle boards list the pads separately, after the parts of each board. Without a solution, the new BOMs would show less than today's.
- **Acceptable faults:** a blank with its reason. A wrong result is a fault that gets corrected.
- **Where its results go:** into the main table and onto the website.
- **Finished when:**
  - it is at least as good as the old scripts: 'the beta should be at parity or superior to the old codebase' (d, 2026-12-24). It should also rely less on the crutch, but that is an aim and not a condition. The beta also counts as finished if it still relies on the crutch nearly as much as the alpha (d, 2026-12-24)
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
  - a generated BOM also for modules whose maker has published one ([issue 20](https://github.com/daaaaaaaaaniel/my-awesome-eurorack/issues/20); d, 2026-12-24), so that both can be compared. In each of four modules that were compared, both BOMs had something that the other one lacked. Until then, only modules without a usable BOM from the maker get one
- **It no longer needs the crutch.** 'By the time the final version is complete, there should be no more crutch in use' (d, 2026-12-24). Until then, better rules replace the patterns in [crutch-beta.md](crutch-beta.md) one after another.
- **When the work on it begins:** when the beta is finished, also if the beta still uses the crutch. The beta stays in use while the full version is being developed (d, 2026-12-24).
- **Its rules** aren't on [spec-beta.md](spec-beta.md). The full version gets a specification of its own, and that also says which faults are acceptable and what else has to be done before it is finished.

The consolidated list isn't the parts table. The parts table has one line for each group of equal components in each document. The consolidated list has one entry for each real part, however many modules use it.

## What the component program needs from our other scripts

The component program doesn't download files and doesn't back them up (d, 2026-12-23). Our other scripts do that. It isn't decided whether a program of its own, the crawler, will be written for the downloading. [Its page](../crawler/spec.md) only collects what we already know. The component program relies on five things:

- **Copies of the makers' files,** at least of all files that can be documents. `lists/file-types.tsv` says which extensions such files have.
- **A repo index for each maker's repo.** This is our saved list of all files in the maker's repo, also of those that we have no copy of. There is one list for all our programs (d, 2026-12-24, see [the overview](../README.md#one-rule-for-all-functions)). From it, the component program knows that a document is missing. It ignores files such as photos by itself, and a missing photo doesn't matter to it (d, 2026-12-23).
- **A fingerprint for each file in the repo index.** With it, the program notices that a document has changed, even if we don't have a copy of the new version yet.
- **Deleted modules stay.** If a maker deletes a module, we keep its files, so that the module keeps its results. [The notes on the crawler](../crawler/spec.md#what-d-has-decided) have the exact rule.
- **One list of the paths of files that are addressed to AI agents,** for all our programs.

### The form of the input

The program gets everything in one folder, the input folder. A script of ours fills it before each run. If a crawler is written, it can fill the same folder.

| File | Columns |
|---|---|
| `repo-index/OWNER/REPO.tsv`, one for each maker's repo | `path`, `fingerprint`, `copy` |
| `places.tsv` | `module`, `repo`, `folder`, `files` |
| `skips.tsv` | `repo`, `path`, `reason` |
| `agent-paths.tsv` | `kind`, `text` |

All of them are text files in UTF-8. Tabs separate the columns, the first line names them, and quotation marks have no special meaning. `repo` is always written as `OWNER/REPO`.

- **`repo-index`** has one line for each file in the maker's repo, and for each file of a module that the maker has deleted from it.
  - `fingerprint` is Git's hash of the file. The program only compares it with the one from the last run.
  - `copy` says where our copy of exactly this version is, either as a full path in the container, or as seen from the input folder. Usually, it is outside of the input folder. The program opens exactly these copies, wherever they are. If `copy` is empty, or if there is no file at this place, the file is missing.
  - A copy can have any name, for example its fingerprint. So the program takes the name and the extension of a file from `path`, never from `copy`.
  - The script that fills the input folder leaves out files whose names contain a tab or a line break, and names them in a message, because such a name would break the table. The only two known ones are empty files that macOS made.
- **`places.tsv`** has one line for each module. In `folder`, a dot means the whole repo, and an empty field means that only the files belong to the module. If `files` names several files, ` | ` stands between them (space, vertical line, space).
- **`skips.tsv`** has one line for each folder or file that no module needs. Here too, a dot means the whole repo.
- **`places.tsv` and `skips.tsv` can also name a file inside an archive,** written as on [spec-beta.md](spec-beta.md#which-files-does-the-program-look-at), for example `pcb.zip!main.json`.
- **`agent-paths.tsv`** has the patterns for files that are addressed to AI agents. Capitals don't matter. The program never opens a file if one of the patterns fits its path:

  | `kind` | What `text` is |
  |---|---|
  | `file` | the whole name of the file |
  | `end of file name` | the end of the file's name |
  | `folder` | the whole name of any folder in the path |
  | `folders` | two folders in the path, one directly inside the other, such as `docs/agents` |
  | `begin of name` | the beginning of the name of the file, or of any folder in the path |

If `places.tsv`, `skips.tsv` or `agent-paths.tsv` isn't there, if `agent-paths.tsv` is empty, or if not a single copy can be found, the program stops and says why. Otherwise, it could open files that it must not open, or every module would get a blank.

The program only reads the input folder, and writes only into the output folder. The word lists aren't in the input folder. The program reads them from `spec/components/lists/` in our repo.

The input folder never goes to GitHub, because the full paths show where our copies are, also those in the private backup.

**Where the alpha gets the input from:** everything except `places.tsv` exists today, in or through `data/repofile.py` and in `data/skips.tsv`. The script that fills the input folder must use only the copies that are here, because `data/repofile.py` downloads a file or a list by itself when there is no copy. On 2026-12-24, there was a copy of all 1,497 boards and of 1,790 of 1,800 schematics in the folders of our modules.

Nothing looks for changes in the repos of our modules yet. Until something does, the report on undecided boards and schematics only shows those that are on today's lists, not what makers add later. The notes on the crawler also say [what has to happen](../crawler/spec.md#what-has-to-happen-when-a-maker-changes-something) before the component program can see a new file.

## Not decided yet

- Which version is the first to support modules that don't come from a GitHub repo. The alpha doesn't (d, 2026-12-23).
- Which version after the alpha looks into the other branches of makers' repos, to find out what they hold. d postponed this (2026-12-23). Until then, only the default branch of a repo is used, as today.
- How THT/SMD answers given by hand pass over to the rules. The beta needs this. The question concerns other functions too, so [the overview](../README.md#what-has-no-place-in-this-overview-yet) has it, with a proposal.
- Whether a new board that is on our saved list, but not on this computer yet, leaves the module's THT/SMD answer blank. By the present rule, it does. The alternative is to work out the answer from the other documents and to name the new board.
- Whether a module that only has an iBOM gets a generated BOM in a later version. In the alpha, it doesn't (d, 2026-12-24).
- Whether logos should be counted.
