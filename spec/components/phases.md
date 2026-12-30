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

- Jacks, pots, switches and LEDs that are connected with wires are missing in the generated BOM, and nothing says so. On the board, they are only pads for the wires, and these count as `not a component`. [The beta or a later version](#beta-as-good-as-today-or-better-with-less-work-for-the-computer) is meant to solve this.
- Boards in the oldest format of KiCad, which also end in `.brd`, count as unreadable.

*Which documents count*

- <a id="rules-without-code"></a>**Some rules in [spec-post-beta.md](spec-post-beta.md) have no code yet** (2026-12-30):
  - [Which components count?](spec-post-beta.md#which-components-count) is a draft that d hasn't approved. In [the trial](trials.md), it added components in five modules, and none of these supports the rule. The sentences about it in the sections on `module-documents.tsv`, on incomplete documents and on `answers.tsv` depend on the same decision.
  - A circuit board without a board file gets a line and a grade of its own in `grades.tsv`. d has decided this ('each board should get graded separately', 2026-12-30), but to find such a circuit board, the program needs a rule like the one in the draft.
- Boards of other designs in a module's folder count for the module until somebody has decided where they belong. So the results of the module can be wrong. They name such a board as new.
- Assembly templates and boards that are only an empty template count as boards, until somebody names them in `data/components-skips.tsv`.
- When a maker's board is empty, but there is a backup of it, the backup counts as a board of its own, because the program leaves out empty boards before it looks for backups. If we have no copy of the backup, the answer is blank. This happens in 11 modules, for example p70, p212 and p266.
- When one of a module's boards is unreadable, the program ignores the module's other boards and uses the next kind of document. This can replace a good source by a worse one.
- When modules share a board, the answer is often blank, even if each module has a BOM of its own.
- When a maker publishes only one of several boards, the answer describes that board alone, and nothing warns us.
- **If a maker published a placement file, the program grades only the SMD parts that this file names,** although the board file has positions for the others too. So a grade can be too good. This was the case in 19 modules on 2026-12-27. In p191, for example, 54 of 68 SMD parts are graded. The cause is a rule: [spec-beta.md](spec-beta.md#assembly-grade) says it, and in `data/components/results.py`, `grade()` follows it with `target=covered or smd`. d, 2026-12-28: 'We need to fix the root cause.' A proposal of the reviewer, not decided: always grade all SMD parts of the board, and use a placement file only where the board file can't give a position. This gets a job of its own. It is corrected in [spec-post-beta.md](spec-post-beta.md#assembly-grade).
- One design file can hold several circuit boards. The files of p188, p189, p191, p192 and p193 have three outlines each. So the number of board files isn't the number of boards.
- When the program counts the circuit boards of a module, it may recognise front panels by their size and drill holes. d, 2026-12-28: 'yes it is ok to recognize panels by their size + drill holes'. This isn't built yet.
- When a maker writes a version number with an underscore, such as `Rev 1_0` and `Rev 1_1`, the program doesn't notice that one is newer. In p417 and p421, it takes the two BOMs for copies of each other and uses the older one, because that one has more references. An underscore can't simply count like the point in `1.1`, because in other names the number behind it means something else, as in `v2_170`, where `170` is the name of the board.
- When a module needs the same board twice, its parts are counted once.
- When a maker renames a module's folder, the module looks deleted. The script that fills the input folder keeps the files of deleted modules in the repo index, so the old results stay until `places.tsv` is corrected.
- When a placement file fits two boards equally well, it is given to neither. If two components of a board have the same reference, the grade can then be too low.
- If a maker's BOM is complete enough, the program makes no BOM from the board, and then nothing names the components of the board that the maker's BOM lacks.
- If a BOM or a schematic has a reference but no value, its number also counts for the component with the same reference on another board of the module. This happened in p919: a number of `bela_cape.sch` counts for `IC1` and `IC2` on two other boards. The grades are right all the same.
- If a number doesn't count because the document that has it gives another value or another package, `remarks` in `grades.tsv` only says that there is a contradiction. The page of p71, for example, doesn't show which document it is and that its number is for `2.4k`. This is only in `factory-parts.tsv`, which isn't public. d hasn't decided whether it may become public.
- When a maker published two boards, but the schematic of only one, the warning in the generated BOMs names all components of the other board. When two boards have the same reference with the same value, and it is missing in one schematic, the warning doesn't name it.
- When a schematic and a board name the same parts differently, such as `Pi` and `Pi1`, the module gets two nearly equal BOMs (seen in p181 and p182).
- When one schematic covers a readable board and an unreadable one, the BOM from the schematic repeats the components of the readable board.
- A module without a board gets no assembly grade, even if the maker published gerbers, a placement file and a BOM, and a factory could work with these. It is corrected in [spec-post-beta.md](spec-post-beta.md#what-if-the-program-cant-read-any-board-of-the-module).
- In a few KiCad boards, the word `locked` stands before the reference of a component. The program then takes `locked` for the reference. In p219, six components are called `locked`, and four of them are SMD, so the board gets `needs-cleanup`, probably without a reason. In p396, it is one component. The cause is `kicad.py`, which always takes the word after `reference`.
- Some placement files only have references and positions, and no other document of the module says which parts these are. The module still gets `cpl-ready`, because the grade only asks for the positions (seen in p714 to p720 and p722 to p728, among others). d hasn't decided whether this is right.
- An iBOM shows where each component sits, but the program only uses its list of components. So a module that has nothing but an iBOM gets `parts-identified` and not `cpl-ready`.

*What our saved list can't show*

- Boards and schematics from Fritzing, DipTrace and other programs that the program can't read. If a module has nothing else, its answer stays blank (p06 and p76).
- The components in a schematic that only exists as a PDF. If a module has nothing else, its answer stays blank (p134, p135 and p137).
- Documents that a maker published somewhere else, for example on a website, or in another repo that the maker's repo only links to. The program calls them 'not available'.
- What a maker has changed since our other scripts saved the list.
- Some files of a deleted repo, if our saved list of that repo is only partial.
- What is inside a missing `.zip` file. Our other scripts don't keep `.zip` files over 5 MB, so these are missing in every run, unless they are in the backup.

*New modules that nobody notices*

- A new module without a board or a schematic, for example one with only a BOM or gerbers.
- A new module in a folder that `skips.tsv` names, or in a repo that has none of our modules.
- A new module whose board replaces an old one under the same file name.
- A module whose schematic is already in the folder of another module today. When the script fills `places.tsv`, it names all schematics that exist, so the program doesn't report them, even if nobody has decided about them.

*Modules that share a board*

- p1065 to p1067 share a board on which nearly everything is SMD. Their answer stays blank, because the program can't rule out that one of the modules only has the few THT parts. A pattern for this would only have helped with this one board.
- A passive module that shares a board with an SMD circuit is called SMD.
- When modules share a board, the generated BOM of each one contains the components of all of them.

*BOMs*

- Some modules are blank although they are probably THT, because [their BOM or schematic only names THT parts](crutch-beta.md#boms-and-schematics-that-only-name-tht-parts), but doesn't say it for all, and the program can't read a proof. Fourteen such modules have an answer by hand, because somebody has seen the proof (2026-12-26). `data/components-by-hand.tsv` names it for each of them. Only p805 stays blank: for ten of its capacitors, the BOM only names sizes and invented names.
- The program doesn't look at photos or at drawings of a stripboard, although they can settle an answer that the BOM leaves open. A person has to check whether the picture shows the same circuit: in the folder of p597, the stripboard drawing `PT2399+DIY+DELAY.jpg` belongs to a simpler delay (d found it, 2026-12-25).
- In 118 of 27,388 components that a BOM and a board of the same module both name, the program gives them different kinds, so at least one of the two is wrong (run of 2026-12-25). The two largest groups:
  - 55 pots in 7 modules. The board only has pads for their wires, such as `1X01`, and the program calls these `not a component` (for example p552).
  - 25 voltage regulators and converters in 16 modules. They are `chip` in the BOM and `other` on the board.
- Some BOMs list sockets in rows of their own, without saying for which chip. But the number of pins narrows it down (d, 2026-12-25): an '8 pin DIP IC socket' belongs to a chip with 8 pins, and not to one with 14 or 16. [This pattern](crutch-beta.md#sockets-of-chips) uses it, but it isn't always enough. p310 lists three sockets with 8 pins and one with 14, but its `CD4022` has 16 pins. So nothing shows that this chip is THT.
- A shop's page says how a part is soldered, but the program doesn't open any pages. d settled the TL074 of p597 in this way (2026-12-25): the BOM links to a search at the shop Rapid, which sells the `TL074CN` with the package `DIL-14`, so it is THT. In 18 modules without an answer, the BOM has links to shops, or part numbers or order numbers for parts that are still open: p245, p379, p417, p419, p497, p562 to p565, p567 to p571, p869, p1094, p1105 and p1112. Somebody is to look these up by hand, but later (d, 2026-12-25: 'do this later'). The full version is meant to connect the parts with the shops anyway.
- The program can't read the files of Fritzing (`.fzz`), and six modules without an answer have such files. [trials.md](trials.md) names them and says what is in these files.
- The program doesn't read files with the extension `.BOM`, which some versions of Eagle write. `ClockDelay.BOM` (p292) names a package for every component.
- The EasyEDA files and gerbers of p640 are in `.zip` files with a password, so nobody can read them without it.
- A row that names the bare board with a word for a jack, such as `Eurorack_MIDIThru4_TRS` (p563), counts as panel hardware.
- A maker's BOM that names at least one chip or transistor counts as complete enough for `THT`, even if the factory has already soldered other SMD components that it doesn't mention.
- The connector `JST_SH_BM04B-SRSS-TB` counts as THT if only its name is known, but it is SMD. Because of this, the schematic of p648 would lead to `THT`, although its board shows `both`. The answer is right, because the board decides.
- If a module has several versions of a board, or a sheet with several copies of it, and the names don't show this, the program counts all of them. Then the numbers of components are too high. We searched all modules for this (2026-12-26). Twelve of them now have entries in `data/components-skips.tsv` for the boards that don't belong. One is left, p535: the module has one power supply for Eurorack and one for the maker's own synth, and nothing says which one is meant.
- If a part has quite different names in the placement file and in the BOM, such as `RLED` and `100R`, its number isn't found (p73 and p75). Since 2026-12-28, this doesn't change the grade any more.
- A list in a README that names no references isn't read as a BOM (seen in p402, p403 and p1103), and neither are BOMs in the format of Apple Numbers (p611, p613, p636, p640 and p886), and an iBOM that is only on a website (p257). Lists with references are [read](crutch-beta.md#boms-written-as-lines).
- Fritzing files aren't read (p06, p295, p296, p1105, p1106 and p1107). They name every part, but the package only stands in the name of a model, such as `generic_ic_dip_16_300mil`. This is left for the full version.
- Some kits come with SMD parts that are already soldered, and only the build guide says so, in a sentence. The program doesn't read sentences, so the answer can stay blank, as in p332.
- About 125 modules have nothing but a schematic that names no packages, so the program can't fill their blanks. It isn't decided yet how the main table should show them.
- When a maker forgot a reference in a row of a BOM, the component gets no order number from this BOM.
- A BOM in another language than English mostly leads to blanks.
- Five BOMs of the maker ThisIsNotRocketScience are CSV files with a quotation mark inside a cell that isn't written twice, such as `"2x3 .1" header."`. The program calls the whole file unreadable, with the reason `invalid delimited text` (`Wobbler_Rev1.csv` of p915, `Edgecutter.csv` of p916, and the three `RectangularThing-SOICs-TWEAKS` files of p1086). No THT/SMD answer and no grade depends on them.
  - **For the next version:** in a cell that begins with a quotation mark, a single quotation mark only ends the cell if the separator or the end of the line follows it. Otherwise it belongs to the text, so this cell becomes `2x3 .1" header.`. Two quotation marks in a row still mean one, as in every CSV file. If the file ends before a cell is closed, the file stays unreadable, because the rest of it could have ended up in this cell.
  - **To look at then:** once these BOMs can be read, the program may use them in place of the BOMs that it generates now. `Wobbler_Rev1.csv` has the same 149 references and values as the board of p915. But `Edgecutter.csv` lacks `R79` and `R80`, which are on the board of p916, so somebody who orders by it would miss two resistors. `data/bom-links.tsv` says the same.
- Words that only suggest THT, such as `1/4 W`, hide a clear SMD size in the same description (d asked about p1112, 2026-12-27). '0603 1/4w Resistor 10%' stays open, because [all words in a description that say SMD or THT have to say the same](crutch-beta.md#words-in-descriptions). The same happens in p26, p40, p271, p272, p273, p522 and p523. There it changes nothing, except in the parts table.
  - **For the next version, at the top of the list:** `1/4 W`, `metal film` and similar words should only count if nothing else in the description says SMD or THT. Footprints and values already work like this. 'DIP-14/SOIC-14' still has to stay open.
  - **p1112 has its answer by hand** (d, 2026-12-27), and its entry in `data/components-by-hand.tsv` has to be looked at again when the better rule is there. This rule alone isn't enough, because two chips stay open there, `TL072CDR` and `L78L05ABUTR`. Two boards of p396 show that the first one is SMD, but they name it as the value and not as a part number. The program knows that the order number `C6961` stands for an SMD chip, but it doesn't pass this on to the part number `TL072CDR`. For the second one, no board shows the pads. Only BOMs of p36 and p1161 name its package, `SOT-89`, and by our rule that isn't enough.
- In six real BOMs, the program finds no component. Five are by the same maker, GroundGrown, and have no headings (p782, p785, p788, p799, and one for p794 and p795 together). The program can read 15 other BOMs of this maker that look alike. In the one for p794 and p795, it takes the row of the power connector for the headings, because `POWER` is a known heading. In p782, p785 and p799, it doesn't recognise the column with the references. The one for p788 hasn't been looked into. The sixth is `USBPower_BOM.xlsx` (p428), which names no references and has a misspelled heading (`Qauntity`). The answers don't suffer, because the boards decide. But these modules also get a generated BOM, although the maker has made one. This is left for a later version.
- In a few PDFs, the program still loses columns, so only the references are left: all of p380, and some rows of p1108.
- If a PDF breaks a reference over two lines, the program misreads it. In `DIY_BDD_DELAY-v2-BOM.pdf` of p14, `VD14` stands as `VD1` at the end of one line and `4` at the beginning of the next, so the program reads `VD1`. It also separates half of this row's references from their value and their quantity of 20.
- In the BOM of p899, `sir_parts_bom.pdf`, the program loses the rows of `C15`, `C10` and `RV1`. Other rows of the same form are read.
- In a few rows of PDFs, components without a reference get lost. In p242, these are eight jacks.
- A BOM that lists an SMD and a THT option in one table is read as one build.
- In six BOMs of one maker, a table about the pins of a chip stands beside the components, and the program takes one of its rows for the headings (p562, p563, p569, p571, p869 and p1094). It also adds the links of this table to the descriptions of the components, so a capacitor is described with '74HC HCT04'.
- The heading `嘉立创元件编号` isn't in the word list, although it stands above the order numbers of LCSC (p72). The heading `SMT Type` is in the list, but its cells say something else, such as `Extend`.
- In p72, the BOM and the board write the value of the same connector differently, `2X8PIN` and `CONN_2X8_SMD_HW`. So the program doesn't recognise the component, and the component loses its order number.
- Two BOMs count for a module although it isn't clear that they belong to it: the one for the other power supply in `modules/01-psu/supplementary/` (p535), and the experimental board of p540. The latter belongs in `data/components-skips.tsv`.
- The program can read the BOMs of three modules by the same maker now, but two of their answers are still open, because `S-V` isn't known as a package (p417 and p419).
- A row with the quantity 0 leaves the answer open (seen in p379).
- When the BOM is newer than the board, the THT/SMD answer still follows the board.
- A useful column that the program doesn't recognise is only noticed when somebody reads the extraction report.
- In a BOM without headings, description, manufacturer, part number and order numbers aren't recognised.
- Part numbers aren't checked. A wrong or discontinued number counts as a part number.

*Kinds of components* (found on 2026-12-27, when the old scripts were searched for what the new program doesn't know. No THT/SMD answer and no generated BOM is wrong because of them. They are for the next version)

- A relay counts as panel hardware if its name contains `DPDT`, because this word mostly names a switch (`Relay_DPDT_Panasonic_JW2`, p462). But it is soldered to the board like any other component. The word list has no word for relays yet.
- The connector `HW4-SMD-2.0-90D` has no kind (p912). Only the name of its library, `Connector-new`, says what it is.
- A single pad has no kind if it stands in a BOM (`SIL-1`, p381). On the board, it is `not a component`.
- A hole for the pin that holds a pot counts as panel hardware (`Mech-Potentiometer-Hole_level`, p312, p1142 and p1144). The pot itself is listed separately, so it is there twice in the parts table.
- `data/part_class_test.py` has 61 components that the old script once misread, each with its module. They become tests of the component program, and the four above are marked there as not solved yet. Until then, the old file stays.

*What nobody notices*

- If the program misreads a value in a document, it doesn't notice. For missed components, there is [a check](spec-beta.md#how-does-the-program-notice-that-it-missed-a-component).
- The check for missed components doesn't notice if the program loses single rows of a BOM. The extraction report quotes rows that look like it, but somebody has to read them.

*Text written by others*

- Files addressed to AI agents are recognised only by their name or folder. One with a name we don't know gets opened.
- Ordinary files can contain text addressed to AI agents too, for example in a cell of a BOM. It gets in when it stands in a saved field, mostly the description, and agents read the saved components later.
- Personal details, such as a name or an e-mail address, can get in the same way.

## Beta: as good as today or better, with less work for the computer

- **What it is for:** it replaces today's scripts for the components, the parts table, the generated BOMs and the assembly grade.
- **What it doesn't replace:** our other scripts, such as those that download the makers' files and back them up.
- **Its specification:** [spec-beta.md](spec-beta.md), with the patterns in [crutch-beta.md](crutch-beta.md) and the word lists in `spec/components/lists/`. All three began as copies of those of the alpha. [spec-alpha.md](spec-alpha.md), [crutch-alpha.md](crutch-alpha.md) and `lists-alpha/` stay as an archive and don't change any more (d, 2026-12-24). The same now holds for `spec-beta.md` and `crutch-beta.md`: 'leave the beta unchanged. its archival now' (d, 2026-12-28).
- **What it contains:** everything on `spec-beta.md` and `crutch-beta.md`. The first job is to correct the rules there with what the alpha showed. The old scripts are also searched for anything that the alpha forgot (d, 2026-12-23).
- **How we work on it:** as described in [From alpha to beta](../from-alpha-to-beta.md), which holds for all programs. When a test needs a sample of modules, `data/test-rows.tsv` has 100 modules with files of every kind. A change in the word lists can be tested without the main table: boards show by their pads whether a component is SMD or THT, so we can compare that with what its name says.
- **What it adds to the alpha:**
  - **A more thorough THT/SMD answer.** The documents of a module complete each other. d, 2026-12-24: '"holes" where the relevant data is absent in one document could be supplemented by the data available in another document for that module.'
    - **How they do this** is in [spec-beta.md](spec-beta.md#which-documents-does-the-program-use-for-the-answer). What has already been tried, and what didn't work, is in [trials.md](trials.md).
    - **Not solved:** how the program recognises that two documents belong to different versions of a board. Until then, the same reference and value have to be enough.
  - **Knowledge about parts that passes from one module to another.** [A part number or an order number](spec-beta.md#what-can-other-modules-show) that is in documents of several modules fills the blank fields. This was planned for the full version, but d has moved it into the beta (2026-12-25). In the run of 2026-12-25, 5,693 lines of the parts table got at least one field from another module, and in 63 modules this includes the kind, or SMD or THT. But no blank answer was filled by it.
  - **Components that the builder can solder either way,** such as 42 resistors and 11 capacitors of the ILSE (p243). [spec-beta.md](spec-beta.md#how-does-the-program-work-out-the-answer) says how they count for the THT/SMD answer.
    - **Not decided:** how they count for the assembly grade. Until then, they count as SMD.
    - **A description such as 'DIP-14/SOIC-14' isn't enough** to show that there is a choice, because it can simply name the packages in which a chip is sold.
  - **[A check that no component was missed](spec-beta.md#how-does-the-program-notice-that-it-missed-a-component).** The program counts the components of each document a second time in a simpler way.
  - **A check for misread values.** Whenever step 2 changes, an agent compares samples with the makers' documents.
  - **A connection to the main table** (`eurorack-open-source.csv`). The script that builds the main table starts the component program. For each module, it takes three results from it: the THT/SMD answer, the assembly grade of each board and a link to the generated BOMs (d, 2026-12-24). The grades of all boards stand in one cell, for example `main: parts-identified, control: no-smd`, or `control: missing` if a board has no grade. So the main table gets more columns. The numbers that are shown as evidence, such as the number of SMD components, come from the parts table.
    - **THT/SMD answers that were worked out by hand** stay, whether a person or Claude worked them out (d, 2026-12-25). Fields that somebody left blank on purpose stay blank too. All of them are in `data/components-by-hand.tsv`, and [the program reads this table](spec-beta.md#what-if-somebody-has-worked-out-the-answer-by-hand). Many old answers don't say who worked them out. Then the table says so, and doesn't guess.
  - **A look at every changed answer.** New answers are written on a branch. Before they are merged into `main`, an agent explains each difference: is it an improvement or a mistake? The maker's document decides (d, 2026-12-23). For the answers of the switch, d has [limited this check](#who-has-looked-at-the-changed-answers) (2026-12-26).
- **What it perhaps adds, or else a later version:**
  - **Parts that are connected with wires** ([issue 28](https://github.com/daaaaaaaaaniel/my-awesome-eurorack/issues/28)). Some jacks, pots, switches and LEDs aren't soldered to the board, but connected to it with wires. d, 2026-12-22: 'These are truly parts of the module, but they're connected by wires instead of PCB mounting. These should be included in the BOM.' This belongs to 'a future phase, potentially the beta' (d, 2026-12-24). The program already counts such a part if its footprint says that it is for wires, and [crutch-beta.md](crutch-beta.md#panel-hardware-that-looks-like-something-else) says how it recognises it. All others are still missing.
    - **What makes it difficult:** one pad isn't one part. A pot has two or three pads, a pad for ground has no part of its own, and some wires only lead to another board of the module. Pads for testing look the same, but aren't parts. Often the file doesn't say which part a pad belongs to.
    - **Not decided:** how the BOM shows these parts. Today's BOMs from Eagle boards list the pads separately, after the parts of each board. Without a solution, the new BOMs would show less than today's.
- **Acceptable faults:** a blank with its reason. A wrong result is a fault that gets corrected. This also holds for the parts table: if the program takes a chip for a jack, that is wrong, even if the THT/SMD answer stays the same (d, 2026-12-25).
- **Where its results go:** into the main table and onto the website.
- **Finished when:**
  - it meets [the conditions for every beta](../from-alpha-to-beta.md#when-is-the-beta-finished). For this program, they mean:
    - **Read:** a module counts as read if the program can find out from the maker's documents which components it has. This isn't about the THT/SMD answer (d, 2026-12-25).
    - **The kinds of results** are the THT/SMD answers, the parts table, the generated BOMs and the assembly grades.
    - **The data behind a result** are the components. It isn't enough that the module's THT/SMD answer is right.
    - **Comparing with the old scripts:** their saved results in `data/` are enough. The old scripts don't run again for this. d, 2026-12-25: 'I don't want to run the old script ever again if we can avoid it.' The times are known too: their last complete run took 33 minutes for 1,016 modules, and only worked out THT/SMD answers (2026-12-22, [issue 9](https://github.com/daaaaaaaaaniel/my-awesome-eurorack/issues/9)). The beta took 10:48 minutes for 1,161 modules, with all its results (2026-12-24). After more rules had been added, reading everything anew took 11:26 minutes for 1,162 modules, with nothing else running, and gave the same results as the run before (2026-12-25). While the computer was busy, it took 23:47 minutes. A run without any change took 4 minutes.
  - the new program has replaced the old scripts:
    - the main table, the website and the backup use its results. Everything that reads a replaced file reads the new one. Otherwise the backup misses files and nobody notices
    - the website no longer works out by itself which of a maker's BOMs belong to a module, but reads it from the component program
    - the old scripts are gone, and `CLAUDE.md` describes the new program

**How far the seven conditions are met** (2026-12-26, with the results of the last run, 5e5e4cc45)

| Condition | Met? | What is missing |
|---|---|---|
| 1. The program can read more modules than the old scripts | yes | 78 modules have an answer only in the new program, and 12 only in the main table. (There were 95 until 2026-12-26. Since then, a BOM that [only names THT parts](crutch-beta.md#boms-and-schematics-that-only-name-tht-parts) no longer gives an answer.) In 9 of these 12, somebody worked out the answer by hand, or from something that the program can't read. In the other three, the old script gave an answer although the BOM doesn't say how all parts are soldered. Photos and gerbers show that it was right in p245 and p741, and wrong in p379, which is `both` and not `SMD` |
| 2. No new wrong results | yes | In the 8 modules in which the program has another answer than the main table, the program is right. d has confirmed p195 (2026-12-26). See the table below. The review of the fourth round found no wrong answer |
| 3. All kinds of results are as good as today or better | yes | See the comparison below. What was still wrong there has been corrected in the fourth round |
| 4. The data behind a result is right too | yes | The check for missed components finds nothing missing on boards and schematics. In 20 BOMs, the program finds no component, and `answers.tsv` names them. The mistakes that we know about are in [crutch-beta.md](crutch-beta.md), under 'What it gets wrong' |
| 5. The program works reliably | yes | Two complete runs gave the same results, although the computer was very busy during the first one. On 2026-12-27, a run from nothing gave the same 869 files as the run before it. All tests and examples pass |
| 6. d has approved the change | provisionally | The fork asked d: 'Do you approve the 93 new and 7 changed THT/SMD answers, with p1202 and p1215 staying blank, or not yet?' d: 'yes i provisionally approve them blindly' (2026-12-26). d hasn't looked at single modules, so this doesn't show that an answer is right, and d can still change any of them. [Agents have checked 17 of them](#who-has-looked-at-the-changed-answers), and none was wrong. Only p805 became blank, because nothing confirms it. So 92 new answers are left: 54 `THT`, 29 `both` and 9 `SMD`. There are now 9 changed answers, because d has decided two more (2026-12-26). p195 becomes `THT`, because only its second version counts now: 'yes version 2 should be THT based on the info'. p379 becomes `both`: 'MONOFA's capacitors are indeed THT components. So given the rest of the information, yes i agree `both` seems correct to me'. d has also agreed to two more new answers by hand, `SMD` for p1120 and `THT` for p569, if nothing complicates them: 'this reasoning justifies the answers' (2026-12-26). An agent then looked at all of their documents that we have, and the photos confirm both. That made 94 new answers. The 95th is p1112, `SMD` by hand until the program finds it itself, and d has agreed to it (2026-12-27). So there are 55 `THT`, 29 `both` and 11 `SMD` |
| 7. The new program has replaced the old scripts | no | Another session does this |

**Where the program and the main table have different answers:**

| Module | Table | Program | Who is right |
|---|---|---|---|
| p183 | `both` | `SMD` | the program: one of the six THT parts is an Arduino Nano, and plug-in boards count like panel hardware (d, 2026-12-22) |
| p1207 | `both` | `SMD` | the program, for the same reason: the sixth part is a plug-in noise board |
| p721 | `both` | `SMD` | the program: both chips have the footprint `SOIC`. The old script had read `DIP-16/SOIC-16` in the description |
| p209, p210, p211 | `SMD` | `both` | the program: the BOMs mark both kinds, and the gerbers confirm it |
| p195 | `both` | `THT` | the program, as soon as it leaves out the first version. The README says that version 2 works better, and its board has no SMD component (d, 2026-12-26) |
| p251 | `THT` | `both` | the program: the board only has jacks and pots, but the schematic also has an SMD chip and more than five THT parts |

p379 isn't in this table, because the program has no answer for it. It becomes `both` by hand (d, 2026-12-26).

p884 was in this table until the fourth round. Now its front panel has an entry in `components-skips.tsv`, because the maker's BOM only names THT parts, and the two SMD resistors on the front panel aren't in it.

**What the comparison with today's results showed** (2026-12-25, with the results of the third round)

*Parts table.* It was compared with `data/part-observations.tsv`.

- **Boards, schematics and iBOMs:** no component is missing, apart from those on boards that the program leaves out on purpose, such as old versions.
- **BOMs:** most references that are only in the old table are misreadings, such as `DIODES`. Three BOMs lost real components (p301, p562 and p563), and in about ten others, some components have no part number or value. The fourth round corrects these.

*Generated BOMs.* Today, 236 modules have one.

- For 195 of them, the program makes one too. In 139, the components and their values are the same. What the new BOMs lack are pads for testing or for wires, solder bridges and logos. Only two of the test points are parts that somebody can buy (p03 and p281). The pads for wires can stand for a jack or a pot, as described under 'Parts that are connected with wires'.
- For the other 41, the program makes none, because the maker's own BOM is usable.
- In p630, today's BOM is wrong and the new one is right: it says `100nF`, like the text on the board, and not `220nF`.
- In p1055, the program uses version 2 of the board, and today's BOM comes from version 3. In p921 and p1088, a few components are only on a smaller board that the program leaves out. The fourth round corrects p1055, and adds a warning for the other two.
- In p898, the board holds six copies of the same circuit, so the parts table has each component six times. No other module has such a board.

*Assembly grades.* Today, 500 modules have one.

- 498 of them have one in the new results too. For p1182 and p1183, the maker has only published BOMs. For p73 and p75, the grade is lower, because their files name the same part quite differently.
- 38 boards have a better grade than today, because the program also finds part numbers in BOMs and schematics.
- 5 boards have a lower one. In p353, p530 and p1156, that is right: some components have no number, or the BOM names another value. In p1096, the maker has written the same number into two fields, `C914913` and ` C914913` with a space in front. The program takes this for a contradiction and uses neither. That is our mistake, and the fourth round corrects it. In p394, the maker writes `33K$` for `33K`, which the fourth round corrects.

**What the check of the new answers showed** (2026-12-25, with the results of the full run of that day). The program has a THT/SMD answer for 77 modules whose field in the main table is blank. No wrong answer was found among them. One can't be checked: p1153, see [Not decided yet](#not-decided-yet).

- **21 answers rest on gerbers,** 12 of them together with a BOM. All of them are `THT`. A second reader, written only for this check, found no flat pad on any of these boards. No text of these makers mentions SMD. For 11 modules, the README even says that everything is through-hole, for example 'Only through-hole parts' (p464).
- **The other 56 answers** rest on what the BOM, the schematic or the board says about the components. In most of them, it names packages such as `SO14`, `0805` or `DIL14`. Three others rested on the pattern for BOMs that only name THT parts, which no longer leads to an answer (2026-12-26). In p467 and p644, the gerbers show no flat pads, so they keep their answer. p805 is blank again.
- **Two answers are right by our rules, but weak.** The schematic of p476 has three SMD switches, and nothing says how its five resistors and capacitors are soldered. Even if all of them are THT, the answer stays `SMD`. The design of p1202 isn't finished: its board doesn't contain the circuit yet, so `both` only comes from the schematic.

### Who has looked at the changed answers?

Of the 100 answers that d has approved provisionally, 93 are new and 7 are different from today's. d has decided how many of them an agent checks in the maker's documents before they reach `main`: 'start with the 17 most certain ones, and if they are all good, then don't continue checking the others' (2026-12-26). The fork asked whether d meant the 17 least certain ones, and d answered: 'least certain' (2026-12-26). They are the answers that rest on a BOM without any part that is called SMD. For these, the BOM alone doesn't count as a check. Another document has to show how the open components are soldered, such as a photo of the board or the gerbers. d: 'Why not look at the other available documents to provide clearer verification?' (2026-12-26)

**The check is finished** (2026-12-26). 16 of the 17 are confirmed and none was wrong, so the others aren't checked. Only p805 has nothing that confirms it, so it gets no answer.

| Modules | Who has looked, and at what |
|---|---|
| the 22 new answers that rest on gerbers | the check of 2026-12-25 above: a second reader found no flat pads |
| p200, p207, p319, p331, p333, p335, p419, p608, p617, p620, p622, p624, p626, p628, p634 and p637 | the review of the third round, by somebody who hadn't written the rules (2026-12-25). All are right |
| p404 | the fork, with the README and the gerbers (2026-12-25) |
| p268, p467, p616, p640, p644, p883 and p1153, and again p200 and p207 | a new helper (2026-12-26). Another document confirms `THT`, such as photos, gerbers or a drawing of the board. For p1153, it's the README, which describes a module built on breadboards |
| p597, p604, p605, p611, p613, p614 and p292 | the session that writes these rules (2026-12-26). Photos show the parts and the finished boards of the first six, and all are THT. For p292, `ClockDelay.BOM` names a THT package for every part |
| p805 | the helper. Nothing confirms `THT`, so it stays blank |
| the other 39 new answers, and the 7 that differ from the main table | somebody has looked at them in the program's results or in some of the documents, but it isn't recorded for each one. They aren't checked again |

p1202 and p1215 aren't in this table, because they stay blank.

## Full version: what doesn't exist today

- **What it is for:** connecting the parts of all modules with the distributors that sell them.
- **What it contains** (d, 2026-12-23; the list isn't complete):
  - one consolidated list of all parts, each matched to distributors such as Tayda, Digi-Key and LCSC
  - the data and structures for connecting to the APIs of JLCPCB and Digi-Key
  - a generated BOM also for modules whose maker has published one ([issue 20](https://github.com/daaaaaaaaaniel/my-awesome-eurorack/issues/20); d, 2026-12-24), so that both can be compared. In each of four modules that were compared, both BOMs had something that the other one lacked. Until then, only modules without a usable BOM from the maker get one
  - components read from gerbers, first thing after the website is published (d, 2026-12-27: 'Make sure that this gets recorded so we remember to do step 2 later'). Some gerbers name the components and say where each pad is. Then the program can use them like a board, for the THT/SMD answer and the assembly grade.
    - KiCad writes these names into gerbers in the X2 format: `%TO.P,C10,1*%` gives the reference and the pad, and `%TO.C,C10*%` the reference. A pad with the function `SMDPad` is flat. The example is `3340-vco/Gerber_3340-vco_v2.zip` of p721 (tkilla64/eurorack, commit d3fdcce): its copper layer on the front names 98 components
    - 8 of the 35 modules that have gerbers, but no grade and no answer `THT`, have such gerbers: p474, p721, p729, p734, p738, p741, p742 and p1185 (looked up on 2026-12-27)
    - the website says for these modules that the program can't read from the gerbers which part goes where. This text has to change too
  - a comparison at the end of each run (d, 2026-12-27: 'no reason to do double work when the program is perfectly capable of handling it automatically'). The program compares the answers, grades and generated BOMs with those of the run before, and names only what changed. An agent looks only at these changes. `data/generate.py` already does this for the main table, so there should be one comparison and not two
  - perhaps, ideas from the review of the fourth round (2026-12-26):
    - gerbers settle what a BOM leaves open. A BOM often names the package of a few SMD parts and says nothing about the rest. The gerbers show how many flat pads the board has. If the named SMD parts need exactly that many, nothing else on the board is SMD, and all open components are THT. For example, p741 has 7 flat pads, for two diodes with 2 pads each and one `SOT-23` with 3. p404 has 18, for nine capacitors with 2 pads each. This is a proof and not a guess, and it needs no word list. It doesn't work if panel hardware such as a USB socket has flat pads too, or if places on the board stay empty. Then the numbers don't match, and the answer stays blank
      - for counting the flat pads, the paste layer can be better than the mask layer. Solder paste is only printed where a factory places a part, but test points and solder jumpers often have an opening in the mask too. If there is no paste layer, that proves nothing, because Eagle doesn't write one by default. And [some makers' paste layers are empty](spec-beta.md#what-does-the-program-read-from-gerbers), so the paste layer alone can't prove that a board has no SMD components
    - a warning if a maker's own order number doesn't fit the value. In p1176, for example, the 22 µF capacitors `C1` and `C2` have a number that other makers use for 100 nF. This would help everybody who orders parts
    - a simpler rule for references in a BOM. The rules have become long, and each new BOM can bring another exception. Instead, the program could ask whether the module's board or schematic has a component with this name. Then `VCA1IN` in p808 and `RL3` in p404 are references, and `SOCKET` and `M3` aren't. The letters would then only matter for modules without a board and a schematic
- **It no longer needs the crutch.** 'By the time the final version is complete, there should be no more crutch in use' (d, 2026-12-24). Until then, better rules replace the patterns in [crutch-beta.md](crutch-beta.md) one after another.
- **When the work on it begins:** when the beta is finished, also if the beta still uses the crutch. The beta stays in use while the full version is being developed (d, 2026-12-24).
- **Its rules** are on [spec-post-beta.md](spec-post-beta.md) and [crutch-post-beta.md](crutch-post-beta.md). d, 2026-12-28: 'the post-beta version should be essentially a duplicate of the beta version but the bugs should be fixed'. So both pages began as copies of the beta pages.
  - **Corrected so far:** the [assembly grade](spec-post-beta.md#assembly-grade) counts all SMD components and uses what all documents say. Its grades mean what d wants, and `cpl-ready` is the best one (d, 2026-12-28). Solder jumpers aren't components, and three more spellings of values count as the same. Four small mistakes in the text are corrected too.
  - **The word lists** in `spec/components/lists/` are still the same for both versions. Whoever changes one first copies the folder to `lists-beta/`, as an archive for the beta.
  - **The other plans on this list** aren't on these pages yet. The specification also has to say which faults are acceptable and what else has to be done before the version is finished.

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
| `places.tsv` | `module`, `repo`, `commit`, `folder`, `files`, `same_hardware` |
| `skips.tsv` | `repo`, `path`, `reason` |
| `agent-paths.tsv` | `kind`, `text` |
| `by-hand.tsv` | `module`, `answer`, `documents`, `reason`, `by`, `changed` |

All of them are text files in UTF-8. Tabs separate the columns, the first line names them, and quotation marks have no special meaning. `repo` is always written as `OWNER/REPO`.

- **`repo-index`** has one line for each file in the maker's repo, and for each file of a module that the maker has deleted from it.
  - `fingerprint` is Git's hash of the file. The program only compares it with the one from the last run.
  - `copy` says where our copy of exactly this version is, either as a full path in the container, or as seen from the input folder. Usually, it is outside of the input folder. The program opens exactly these copies, wherever they are. If `copy` is empty, or if there is no file at this place, the file is missing. `left out` instead of a path means that the file is a PDF or a picture over 20 MB, so we don't keep a copy. `data/repofile.py` has this rule for all programs, and `data/large-files.tsv` has the names.
  - A copy can have any name, for example its fingerprint. So the program takes the name and the extension of a file from `path`, never from `copy`.
  - The script that fills the input folder leaves out files whose names contain a tab or a line break, and names them in a message, because such a name would break the table. The only two known ones are empty files that macOS made.
- **`places.tsv`** has one line for each module, or several if its files are in several local repos. At the moment, this only concerns p29, whose two boards are in repos of their own. The script fills this table from [our list of the files of each module](#our-list-of-the-files-of-each-module). In `folder`, a dot means the whole repo, and an empty field means that only the files belong to the module. If `files` names several files, ` | ` stands between them (space, vertical line, space). `same_hardware` is usually empty. If several modules only differ in their firmware, it contains the same module number for all of them, the lowest one of the group. At the moment, there are 12 in four groups, for example p904 to p909.
  `commit` is the commit of the repo that the repo index comes from. The program only copies it into `answers.tsv`, together with `repo`. If the documents of a module are only on a web page, it has a line too, in which `repo` and all fields behind it are empty.
- **`by-hand.tsv`** has one line for each entry in `data/components-by-hand.tsv`. The script that fills the input folder checks this table with `data/by_hand.py` and stops if it contains a mistake, or if a document has no fingerprint yet. `changed` names the documents of the entry that have changed or aren't there any more. If the file isn't there, the program stops, because the answers by hand would otherwise be missing without anybody noticing.
- **`skips.tsv`** has one line for each folder or file that no module needs. Here too, a dot means the whole repo. It is filled from two tables in our repo: `data/skips.tsv`, and `data/components-skips.tsv` for files that only the component program should leave out.
- **`places.tsv` and `skips.tsv` can also name a file inside an archive,** written as on [spec-beta.md](spec-beta.md#which-files-does-the-program-look-at), for example `pcb.zip!main.json`.
- **`agent-paths.tsv`** has the patterns for files that are addressed to AI agents. Capitals don't matter. The program never opens a file if one of the patterns fits its path:

  | `kind` | What `text` is |
  |---|---|
  | `file` | the whole name of the file |
  | `end of file name` | the end of the file's name |
  | `folder` | the whole name of any folder in the path |
  | `folders` | two folders in the path, one directly inside the other, such as `docs/agents` |
  | `begin of name` | the beginning of the name of the file, or of any folder in the path |
  | `end of file name in folder` | the folder and the end of the file's name, such as `ai/.md`. It fits if the file lies directly in a folder with this name |

If `places.tsv`, `skips.tsv` or `agent-paths.tsv` isn't there, if `agent-paths.tsv` is empty, or if not a single copy can be found, the program stops and says why. Otherwise, it could open files that it must not open, or every module would get a blank.

The program only reads the input folder. It writes only into the output folder, and keeps [the results of the run before](spec-beta.md#when-the-program-runs-again) beside it. The word lists aren't in the input folder. The program reads them from `spec/components/lists/` in our repo.

The input folder never goes to GitHub, because the full paths show where our copies are, also those in the private backup.

### Our list of the files of each module

`data/module-files.tsv` in our repo says which files belong to which module. People keep this list, and no program ever writes a result into it. A file that `data/components-skips.tsv` rules out must not be named in it too. Otherwise the file counts all the same, as happened in p540, p1175 and p1237. So the script that fills the input folder stops if a file is in both tables, and names it.

**Why we need it:** at first, the script `fill_input.py` worked out the files of a module from our old results, for example from the column `comp_basis`, which `data/modules.tsv` had until 2026-12-28. With the main table taking its answers from the component program, this column would have contained the program's own results. Then the program would have read them as input, and a wrong assignment would confirm itself in every run.

**Its columns:** those of `places.tsv`, and also `note`. `note` says why a module has an entry of its own kind, for example because its board is in another repo. `places.tsv` is a copy of this list without the notes.

**How the list was made:** once, from the last `places.tsv` that came from the old results (2026-12-25). It contains only paths inside the makers' repos, and never the places of our copies.

**What the script does with it:**

- **It doesn't read `data/part-observations.tsv`.** From `data/modules.tsv`, it only takes the module's number, repo, folder, pinned commit and the date of that commit. If modules of the same repo have different commits, the date says which one is the newest. For a repo that is only in the list, the commit comes from `data/inventory.tsv`.
- **A module that isn't in the list:** what happens depends on whether somebody has to decide something.
  - **It has its folder to itself:** the script takes the repo and the folder from `data/modules.tsv` and goes on. The module's boards and schematics count as [new](spec-beta.md#what-if-nobody-has-decided-yet-where-a-document-belongs), and `fill-report.tsv` names the module.
  - **It shares its folder with other modules, or the list gives a file in its folder to another module:** nobody knows yet which files are the new module's. The script names the module and stops before it changes the input folder. Otherwise, the module could lose its files to the other one, and nobody would notice. In p381's folder, for example, there are nine files that p380 uses too.

  So whoever adds a module to `data/modules.tsv` only adds a line here if the folder doesn't show which files belong to it. Modules whose documents are on a web page and not in a repo aren't in the list, and the script doesn't stop because of them (p1146 and p1265).
- **A file from the folder of another module:** if the list gives it to a module, the module that the folder belongs to loses it, unless the list names the file there too.
- **Entries that no longer fit:** the script names modules that are only in the list, modules whose repo is different in both tables, and files that no longer exist in the maker's repo.
- **New boards and schematics are still reported.** The list says what somebody has decided, or what we used before. A board in a module's folder that isn't in the list is [new](spec-beta.md#what-if-nobody-has-decided-yet-where-a-document-belongs). Boards that were new when the list was made aren't in it, so they stay new until somebody decides.

**What happens to the other tables:**

| Table in `data/` | What it says | What happens to it |
|---|---|---|
| `more-places.tsv` | files of a module in another repo, or under an unusual name | the new list takes it over, with its notes |
| `same-hardware.tsv` | modules that only differ in their firmware | the new list takes it over, with its notes |
| `comp_pins.tsv` | which of several files is the module | the new list takes over which files count. The files that don't count go into `components-skips.tsv`, with the same reason |
| `bom-links.tsv`, `html-boms.tsv` | links to the makers' BOMs | they stay, because the website needs them, but this script no longer reads them. The new list has the files. If somebody finds a BOM outside of the module's folder later, it has to be added to both |
| `skips.tsv`, `components-skips.tsv` | files that no module needs | they stay an input, see below |
| `skip-panels.tsv` | the module that a folder in `skips.tsv` belongs to | it stays an input |

**Folders in `skips.tsv` that belong to a module:** this table also names folders that only have no module of their own, for example 'control sub-board, pooled in the X row'. The program must not skip them. So the script leaves an entry of `skips.tsv` out of the input if one of these is true:

1. `skip-panels.tsv` says which module the folder belongs to.
2. The reason doesn't say that nobody needs the folder, with words such as 'superseded', 'backup' or 'experiment', and the folder is inside the folder of a module, or our list gives one of its files to a module.

All other entries are skipped. If our list names a single file in such a folder, this file still counts for its module, because [an entry for the file itself](spec-beta.md#which-module-does-a-document-belong-to) comes before one for its folder. An example is the BOM in an old version's folder that we link to.

None of these tables is deleted yet, because old scripts still read some of them. The change of the main table to the new program also removes what nobody reads any more.

**Where the alpha gets the input from:** everything except `places.tsv` existed already, in or through `data/repofile.py` and in `data/skips.tsv`. The script that fills the input folder must use only the copies that are here, because `data/repofile.py` downloads a file or a list by itself when there is no copy. On 2026-12-24, there was a copy of all 1,497 boards and of 1,790 of 1,800 schematics in the folders of our modules.

Nothing looks for changes in the repos of our modules yet. Until something does, the report on undecided boards and schematics only shows those that are on today's lists, not what makers add later. The notes on the crawler also say [what has to happen](../crawler/spec.md#what-has-to-happen-when-a-maker-changes-something) before the component program can see a new file.

## Not decided yet

- Which version is the first to support modules that don't come from a GitHub repo. The alpha doesn't (d, 2026-12-23).
- Which version after the alpha looks into the other branches of makers' repos, to find out what they hold. d postponed this (2026-12-23). Until then, only the default branch of a repo is used, as today.
- When the rules take over from a THT/SMD answer that was given by hand. d has decided that such an answer stays as long as the program has none (2026-12-25), but not when it ends. The question concerns other functions too, so [the overview](../README.md#what-has-no-place-in-this-overview-yet) has it, with a proposal.
- Whether a new board that is on our saved list, but not on this computer yet, leaves the module's THT/SMD answer blank. By the present rule, it does. The alternative is to work out the answer from the other documents and to name the new board.
- Whether a module that only has an iBOM gets a generated BOM in a later version. In the alpha, it doesn't (d, 2026-12-24).
- Whether logos should be counted.
- Whether `chip` and `transistor` become one kind (d's idea, 2026-12-25). For the THT/SMD answer, the program needs a difference, because a THT transistor beside SMD components doesn't lead to `both`, but a THT chip does. But it only depends on the package, such as `TO-92` or `DIP-8`. So the kind can get one name, if the program looks at the package for the answer. It would also be more correct: a voltage regulator such as `78L05` is a chip, although the program calls it a transistor. The names only matter to people when they see them in a BOM on the website, so this can wait until then.
- How the main table shows modules whose maker has only published a schematic that names no packages, about 125 modules. In the main table, the column `components` has no precedent for this case: it can stay blank or get a label of its own, such as `no layout`. d was asked on 2026-12-25.
