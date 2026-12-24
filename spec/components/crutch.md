# Crutches: provisional rules for the alpha

[spec.md](spec.md) says what should be true, and why. In some places, we don't have a good rule yet. For these places, this page says exactly what the alpha does instead. d, 2026-12-24: 'simple solutions that are not necessarily correct but are workable and repeatable and unambiguous'.

- **What stands here:** rules that we wouldn't keep if we had all the time in the world. d's decisions stand in `spec.md`, except where d called one provisional.
- **How long a crutch lasts:** only during the alpha and the time before the beta (d, 2026-12-24). It ends in one of two ways. Either a better rule replaces it, or we find a reason why the rule is right. Then it moves to `spec.md` together with that reason.
- **What each crutch says:** the rule, the place in `spec.md` where it helps out, what it gets wrong, and what could replace it. Shortcomings that don't come from a crutch are in [phases.md](phases.md).

# Step 1: Find the documents

## What counts as a BOM

**Helps out in:** [How does the program recognise a document?](spec.md#how-does-the-program-recognise-a-document)

**Rule:** a table is a BOM if it has a column of references, or if the file has 'BOM' in its name. This doesn't hold for placement files.

**What it gets wrong:**

- A table of pins, such as `D1` and `D2` of an Arduino in a README, is taken for a BOM. The module then gets no generated BOM, and without a board its THT/SMD answer can be blank.
- A BOM without references isn't recognised if its file has another name, for example `parts.csv`.

**What could replace it:** comparing the table with the module's board or schematic. A real BOM names components that are there too.

# Step 2: Extract the components

## Columns of a table

**Helps out in:** [How does the program read BOMs and placement files?](spec.md#how-does-the-program-read-boms-and-placement-files)

**Rule:**

- **Which cells count:** only the filled ones, without the headings. 'Most cells' means more than half of them.
- **What a reference looks like:** it has at most three digits. In a column of references, at most one in ten occurs twice.
- **Where the headings are:** in the row that contains the most words from `field-names.tsv`. If several rows contain equally many, it is the first of them. If no row contains any, the table has no headings.

**What it gets wrong:**

- A BOM whose references mostly have four digits, such as `R1001`, isn't recognised.
- Names of parts such as `TL072` or `BC547` look like references. A column with mostly such names can be taken for the references, or isn't recognised.
- In a short BOM, a single reference that is there twice is enough, and the column isn't recognised.
- If a table has no headings, a row that happens to contain a word from the word list is taken for the headings.

**What could replace it:** limits that were tried on many real BOMs. The present ones are estimates.

# Step 3: Build the parts table

## Backups

**Helps out in:** [Which documents does the program use for a module?](spec.md#which-documents-does-the-program-use-for-a-module)

**Rule:** a document is a backup if its path contains `backup`, `autosave` or `-bak`. The program takes it for granted that the module has the original too, as soon as the module has any board or schematic that isn't a backup.

**What it gets wrong:**

- If a module has two boards, and one of them exists only as a backup, this board is left out.
- A new module whose board looks like a backup isn't reported, so nobody notices it.

**What could replace it:** looking for the original of each backup by its file name. Today's script `data/board_backups.py` does that.

## Versions

**Helps out in:** [Which documents does the program use for a module?](spec.md#which-documents-does-the-program-use-for-a-module)

**Rule:**

- **What a version number is:** a number directly behind `v` or `rev`, such as `v2`, `rev3` or `v1.2`. A letter behind it belongs to it, as in `v1b`. The `v` or `rev` stands at the beginning of a name, or behind a space or a punctuation mark. Capitals don't matter. Only a dot joins two numbers, so `v2_170` is version 2 of something called `170`.
- **What versions of the same document are:** documents whose paths are the same if we take out the version numbers and the punctuation marks next to them.
- **Which one is the newest:** the one with the highest number. `v1.10` is newer than `v1.9`. If a path has several version numbers, the first one that differs decides. A path without a version number is the oldest, because makers usually start to number with the second version.

**What it gets wrong:**

- Old versions that are marked in another way, for example by a date, count as further boards.
- Two boards that differ only in the version number can be different circuits. Then one of them is left out.
- When two folders number the same two boards in opposite order, both boards count as old, and the module has no board.
- A new module whose board looks like another version of a board that we have isn't reported, so nobody notices it.

**What could replace it:** comparing the components. Two versions of a board have most of them in common, two different circuits don't.

### Examples: `newest(paths)`

| paths | result | Remark |
|---|---|---|
| `v1/main, v2/main` | v2/main | |
| `main, main_v2` | main_v2 | |
| `main_v1.9, main_v1.10` | main_v1.10 | |
| `main_rev3a, main_rev3b` | main_rev3b | |
| `psu_v2_170, psu_v2_250` | psu_v2_170, psu_v2_250 | two different documents |
| `mav1, mav2` | mav1, mav2 | no version numbers |

## Equal values

**Helps out in:** [When do two documents name the same component?](spec.md#when-do-two-documents-name-the-same-component)

**Rule:** two values are the same if they are written in the same way. Spaces and capitals don't matter, so `10k` and `10 K` are the same.

**What it gets wrong:**

- The same value written in two ways, such as `100n` and `0.1uF`, counts as two values.
- `1M` and `1m` count as the same value, although one is a million and the other a thousandth.

**What could replace it:** working out the number behind the value, together with its unit.

## Boards and their placement files

**Helps out in:** [Which board does a placement file belong to?](spec.md#which-board-does-a-placement-file-belong-to)

**Rule:** a placement file belongs to the board that has the most of its components, if that is more than half of them. Otherwise, the placement file of a board that we don't have would end up with another board. If two boards have equally many, it belongs to neither.

**What it gets wrong:** when a module has two similar boards, a placement file can be given to the wrong one. If it fits both equally well, it is given to neither, and the grade can be too low.

**What could replace it:** comparing the positions too. In the right placement file, the components sit where the board has them.

## Known words in a name

**Helps out in:** [What is each component?](spec.md#what-is-each-component)

**Rule:** every word from the word list counts, whatever stands next to it. If a name contains several words that answer the question, the program uses the one that is nearest to the top of the word list.

**What it gets wrong:**

- A known word can mean something else. A chip with the value 'LED driver' is taken for an LED when its footprint has no word that names a kind.
- Displays and test sockets in the shape of a DIP chip are taken for chips.

**What could replace it:** knowledge about single parts, for example from their part numbers.

## Components with flat and drilled pads

**Helps out in:** [Is it SMD or THT?](spec.md#is-it-smd-or-tht)

**Rule:** a component that has both kinds of pads is SMD.

**What it gets wrong:** footprints that take an SMD or a THT part are taken for SMD.

**What could replace it:** we don't know yet.

## Rows whose references and quantity don't match

**Helps out in:** [How many components does a row of a BOM stand for?](spec.md#how-many-components-does-a-row-of-a-bom-stand-for)

**Rule:** the program counts the references.

**What it gets wrong:** if the maker forgot a reference, a component is missing.

**What could replace it:** treating both numbers as possible, as with everything else that the documents don't settle.

# Step 4: Work out the results

## Documents for the THT/SMD answer

**Helps out in:** [Which documents does the program use for the answer?](spec.md#which-documents-does-the-program-use-for-the-answer) d called this rule provisional, 2026-12-23: 'This is not a good rule, but it seems fine for a prototype. In a future version, we need to be more thorough.'

**Rule:** the program uses only one kind of document. It goes through them in this order:

1. **Board, iBOM, BOM, schematic.** It stops at the first kind that names something other than panel hardware, also if this is a component of unknown kind. If this kind doesn't lead to an answer, the answer stays blank.
2. **Gerbers,** if none of these kinds names anything but panel hardware.
3. **Panel hardware,** if the gerbers don't lead to an answer either. The program uses the first kind of document that names any.

If one document of a kind is unreadable, the program doesn't use the others of this kind either, because they show only a part of the module. It continues with the next kind. If the unreadable document could be of several kinds, such as a damaged `.csv` file, the program doesn't leave out any kind.

**What it gets wrong:**

- When a BOM doesn't name the packages, the answer is blank, even if the schematic would show them.
- When modules share a board, the answer is often blank, even if each module has a BOM of its own.
- When one of a module's boards is unreadable, the program ignores the module's other boards. This can replace a good source by a worse one.

**What could replace it:** a small first step would be to go on to the next kind of document when one doesn't lead to an answer. The answer could also come from all documents of a module together, which is an idea of d's.

## Modules that share a document

**Helps out in:** [What if the documents are incomplete?](spec.md#what-if-the-documents-are-incomplete)

**Rule:** each component belongs to this module, or to another one. The program assumes that this module has at least one component that is neither panel hardware, nor an accessory, nor a THT transistor.

**What it gets wrong:**

- A passive module, which only has jacks and pots, is called SMD if it shares a board with an SMD circuit.
- Modules that use the same board with different firmware get a blank when the board has SMD and THT components, although each of them needs the whole board.

**What could replace it:** recording in `places.tsv` whether a module needs the whole board or only a part of it.
