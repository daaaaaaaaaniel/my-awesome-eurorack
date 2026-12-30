# Crutches of the post-beta version: patterns that fill gaps in the specification

**This page is being worked on.** It began on 2026-12-28 as a copy of [crutch-beta.md](crutch-beta.md), so the two can be compared line by line. The page of the beta is an archive and doesn't change any more (d, 2026-12-28).

[spec-post-beta.md](spec-post-beta.md) says what counts, and why. Its rules are mostly 'symbol-agnostic' (d, 2026-12-24). Where the program needs specific symbols, words or limits to recognise something, this page usually gives it a simple pattern. For example, `spec-post-beta.md` says that only the newest version counts, and this page says how the program recognises a version. The patterns are 'simple solutions that are not necessarily correct but are workable and repeatable and unambiguous' (d, 2026-12-24).

- **How long this page is needed:** until the [full version](phases.md#full-version-what-doesnt-exist-today) is complete. That version uses no crutch any more (d, 2026-12-24). Until then, this page should become less and less necessary. 'Ideally, the crutch will become less necessary as we make improvements towards finishing the beta spec. A better spec means less reliance on the crutch' (d, 2026-12-24).
- **When a pattern is wrong,** the easiest fix comes first, also if that is another pattern. [From alpha to beta](../from-alpha-to-beta.md#the-workflow-for-one-fault) describes the workflow.
- **What each entry says:** the gap that it fills, the pattern, and what the pattern gets wrong. All other shortcomings are in [phases.md](phases.md).

Capitals never matter in these patterns.

# Step 1: Find the documents

## Files that only look like documents

**Gap:** the program ignores [files that an operating system or another program has left behind](spec-post-beta.md#which-files-does-the-program-look-at). It has to recognise them.

**Pattern:** macOS leaves everything in a folder called `__MACOSX`, and files whose names begin with `._`. Excel leaves files whose names begin with `~$`.

**What it gets wrong:** the leftovers of other programs count as documents. If the program can't open one of them, it looks like an unreadable document.

## File names that say what a file is

**Gap:** a table without references only counts as a BOM if [the name of the file says so](spec-post-beta.md#how-does-the-program-recognise-a-document). And the text of a schematic in a PDF can look like a table with references, although it isn't a BOM.

**Pattern:** the file is a BOM if its name contains the letters `BOM`. Capitals don't matter. If the name of a PDF doesn't contain them, the PDF isn't a BOM if one of these is true:

- Its name contains `schem`.
- Fewer than eight of its rows have a reference and also a value, a footprint, a description or a part number. The four schematics that the program took for BOMs have at most four such rows, and the real BOMs with such names at least twelve (run of 2026-12-25).

**What it gets wrong:**

- A BOM without references isn't recognised if its file has another name, such as `parts.csv`.
- If a PDF contains a schematic and a BOM, but its name only says `schematic`, the program doesn't read the BOM.
- A short BOM in a PDF with another name isn't recognised, for example in the assembly guide of a small module. For each PDF that has such rows, but fewer than eight, the document list (`documents.tsv`) says so.

# Step 2: Extract the components

## Encoding of a text file

**Gap:** a text file [doesn't always show its encoding](spec-post-beta.md#how-does-the-program-read-boms-and-placement-files).

**Pattern:** if the file begins with the mark for UTF-16, or if it contains zero bytes, it is read as UTF-16. The places of the zero bytes show which byte of a character comes first. Otherwise, it is read as UTF-8, and if that isn't possible, as Windows-1252.

**What it gets wrong:** in a file with another encoding, for example from China or Japan, descriptions are garbled, and so are symbols such as `Ω` and `µ`.

## Columns in a PDF or a text file

**Gap:** the program [reads BOMs in PDFs](spec-post-beta.md#how-does-the-program-read-boms-and-placement-files), but a PDF only contains text at certain places on a page. It doesn't say where a column begins. The same is true of text files that separate their columns only with spaces, such as KiCad's `.pos` files.

**Pattern:** the program reads a text file in the first way. It reads a PDF in both ways and uses the table in which more components have a value, a footprint or a description. Each of the three counts once for each component. If both tables have equally many, the first one counts.

**First way, with spaces:**

1. The program turns a PDF into text with `pdftotext -layout`, which keeps the distances between the words. It uses a text file as it is.
2. In each line, two or more spaces separate two cells.
3. In a text file, a single space also separates two cells if the next word begins exactly where a column begins. A column begins where at least 12% of all lines with three or more cells have the beginning of a cell, and at least three lines. For example, the longest value in a list often reaches up to the next column.
4. The line with the most cells shows where the columns are. If several lines have equally many, the first of them counts.
5. If another line has the same number of cells, they fill the columns in order. If it has fewer, each cell goes into the column that is nearest to it. If a cell touches several columns, it goes into the one with which it shares the most space, and if that is equal, into the left one. If two cells end up in the same column, they are joined with a space.
6. Two narrow columns can run into each other, so that the number of the row or the quantity stands in front of the references, as in `7 C13` or `2 D1, D2`. If the cell for the references is empty, and exactly one other cell of the row consists of a number and then one or more references, these are the references of the row. Here, only references with letters from `reference-letters.tsv` count, because names of products can look the same, such as `19 AS2164`. The program doesn't use the number.

**Second way, with the positions of the words:**

1. `pdftotext -bbox` says where each word stands on the page. Words whose middle is at about the same height form a line. The difference may be up to 45% of the height of the smaller word.
2. The program finds out how wide the usual space between two words is in this document. It is the smallest width that at least 8% of all spaces have. Widths count as equal if they differ by at most 2% of the height of the text. If the document has fewer than 20 spaces between words, a quarter of the height of the text counts.
3. A space that is wider than 1.7 times the usual one separates two cells. This limit is at least 22% of the height of the text, and at most 100%.
4. A narrower space also separates two cells if the next word begins exactly where a column begins. A column begins where at least 12% of all lines with three or more cells have the beginning of a cell, and at least three lines. This is how the program separates columns that almost touch each other.
5. Points 4 and 5 of the first way then say which column each cell belongs to.

**What it gets wrong:**

- If only one space separates two columns in a PDF, or in a text file with few rows, they become one, and a cell beside them can end up under the wrong heading. The program only notices this in the references and quantities, because these have to match.
- If a long cell goes over several lines, each line becomes a row of its own. Some components are then there without their value or package, or are counted twice.
- If a PDF contains several different tables, their columns get mixed up.

## Text files from Eagle

**Gap:** Eagle can write a BOM and a placement file as plain text. The program has to separate [their columns](spec-post-beta.md#how-does-the-program-read-boms-and-placement-files), but in a BOM, a single space can stand between two cells, and the placement file has no headings.

**Pattern:**

- **BOM:** a line with headings begins with `Part` or `Qty` and also contains `Value`, `Device` and `Package`. Between the headings, there are only spaces. In the lines below, each column begins where its heading begins. `Part` and `Parts` stand above the references. If a file contains several such lines, each of them begins a new table.
- **Placement file:** the table has no headings, and at least five columns. The first contains a name, and the next three contain numbers in every row: the position from the left, the position from below, and the angle. The fifth is the value and the sixth the package.

Some makers change such a file by hand, and a column then begins one or two characters too early. The program notices this when a word crosses the beginning of a column. In such a line, two or more spaces separate the cells, if that gives as many cells as there are headings. Otherwise, the whole line goes into the first column. Without this, the `10uF` in p884 became `0uF`.

**What it gets wrong:** if the maker has written notes between the lines of such a BOM, the program takes some of their words for a reference (seen in p884).

## BOMs written as lines

**Gap:** some makers write [their BOM](spec-post-beta.md#how-does-the-program-read-boms-and-placement-files) as a list and not as a table, with lines such as `12x 330R 0402 (R1 - R12)`.

**Pattern:** a `.txt` or `.md` file contains such a list if at least five lines begin with a number of up to three digits, then an `x` or `×`, and then a space. A hyphen, a star or a dot can stand in front of them. The program makes a table from these lines:

- **Quantity:** the number in front of the `x`.
- **References:** those at the beginning of the first brackets that begin with a reference. Names of products look the same, as in `2x op amp (TL074)` or `2x screw (M3)`. So the letters of all references have to be in `reference-letters.tsv`. Other letters only count if there are at least two references, as many as the quantity says, all with the same letters and a number with at most two digits, as in `2x trimmer (TR1, TR2)`.
- **Notes:** what else stands in these brackets. It goes into the field `maker_notes`.
- **Description:** the rest of the line, without these brackets.

All other lines don't belong to the table. As for every table, the file only counts as a BOM if the table has references, or if [its name says so](#file-names-that-say-what-a-file-is).

**What it gets wrong:** a list without references in a README isn't used. That is on purpose, because such lists are often incomplete, or only name what the module can do, such as `2x audio inputs`.

### Examples: `list_rows(lines)`

| lines | result | Remark |
|---|---|---|
| `12x 330R 0402 (R1 - R12) / 2x 750R (R15, R16) / 3 x LED yellow / 1x pcb / 1x screw` | 12; R1 - R12; 330R 0402 / 2; R15, R16; 750R / 3; -; LED yellow / 1; -; pcb / 1; -; screw | |
| `6x 100uF (C1-C3, C16-C18, low ESR) / 1x a / 1x b / 1x c / 1x d` | 6; C1-C3, C16-C18; 100uF; low ESR / 1; -; a / 1; -; b / 1; -; c / 1; -; d | `low ESR` is a note |
| `2x op amp (TL074) / 2x screw (M3) / 2x trimmer (TR1, TR2) / 1x a / 1x b` | 2; -; op amp (TL074) / 2; -; screw (M3) / 2; TR1, TR2; trimmer / 1; -; a / 1; -; b | |
| `2x audio in / 1x audio out` | | fewer than five lines |

In `lines`, ` / ` stands between two lines. In `result`, it stands between two rows, each with the quantity, the references, the description and the notes, if there are any.

## Where a table begins and ends

**Gap:** the program has to find [the row with the headings, and the end of a table](spec-post-beta.md#how-does-the-program-read-boms-and-placement-files).

**Pattern:**

- **Headings:** the row that contains the most known headings. If several rows contain equally many, the first of them counts. If no row contains any, the table has no headings.
- **Beginning:** the row below the headings, or the first row if there are none. If the same headings are there again further down, a new table begins there. The program then looks at the rows of all these tables together to find out what each column contains, because a table with only two or three rows often doesn't show it.
- **End:** an `.html` or `.md` file shows by itself where each table ends. Every other file, and each sheet of a spreadsheet, counts as one table, even with empty rows in between.

**What it gets wrong:**

- When a table has no headings, a row that happens to contain a word from `field-names.tsv` is taken for the headings.
- If a sheet contains several tables with different columns, they get mixed up.

## Spelling of headings and cells

**Gap:** the program looks up [headings and cells](spec-post-beta.md#how-does-the-program-read-boms-and-placement-files) in word lists, but makers spell them in different ways.

**Pattern:**

- **Headings:** a heading is only known if the whole heading is in the word list. Capitals, spaces and punctuation marks don't matter, so `Part-No.` is the same as `part no`. Only `#` counts as the word 'number', so `Mfr. #` is the same as `mfr number`.
- **Marks of Markdown and invisible characters:** the program leaves out the mark `` ` `` in `.md` files, and in all files the soft hyphen (U+00AD) and characters without a width. It reads the hyphens U+2010 and U+2011 as `-`.
- **Links in Markdown:** a link such as `[A-7896](https://…)` counts as its text, so here as `A-7896`, and not the whole link. [The words of its address](#words-in-links) go into the description.
- **Cells that say that a component isn't fitted, or that count as empty:** they have to be the whole cell. Only in the value, a word that means `not fitted` can also stand beside something else, as in `10k DNP`. Points and brackets don't matter, so `D.N.P.` is the same as `DNP`.

**What it gets wrong:**

- A heading with an addition, such as 'Value (metric)', isn't known.
- A value such as `470nF or omit` counts as fitted, and not as [optional](#components-that-the-maker-calls-optional).
- If the word list doesn't have the headings of the positions, a placement file is taken for a BOM (seen in p07).

## Headings made of known words

**Gap:** the word list [knows many headings](spec-post-beta.md#how-does-the-program-read-boms-and-placement-files), but makers combine the same few words again and again, such as 'Ref. Mouser', 'Mouser No.' and 'Mouser part #'.

**Pattern:** if a heading isn't in the word list, its words count. This also holds for the names of fields that makers add to a board or a schematic.

- **Number at a shop or from the manufacturer:** the heading consists of one name and at least one word for 'number', and nothing else.
  - **Names:** `LCSC`, `JLC` and `JLCPCB` stand for LCSC, and `Mouser`, `Digikey`, `Digi-Key` and `Tayda` for themselves. `Arrow`, `Farnell`, `Newark`, `Reichelt`, `RS`, `TME` and `Conrad` stand for `other_order_number`. `manufacturer`, `manufacturers`, `mfr`, `mfgr`, `mfg`, `manuf` and `manf` stand for `part_number`.
  - **Words for 'number':** `part`, `parts`, `number`, `numbers`, `no`, `nr`, `num`, `pn`, `p/n`, `id`, `sku`, `ref`, `reference`, `code`, `order` and `optional`, and the sign `#`.
- **Quantity:** the heading consists of `qty` or `quantity` and one or more of the words `total`, `per`, `board`, `pcb`, `unit`, `kit` and `module`. `order` isn't one of these words: 'Order Qty.' is what somebody has ordered, with spare parts, and not what one module needs. In p104, it is 100 for one component. [spec-post-beta.md](spec-post-beta.md#how-many-components-does-a-row-of-a-bom-stand-for) says what counts if a BOM has no other quantity.

**What it gets wrong:** 'Total Qty' can be the quantity for several modules.

### Examples: `heading(name)`

| name | result | Remark |
|---|---|---|
| `Ref. Mouser` | mouser | |
| `JLCPCB ID` | lcsc | |
| `Manufacturers Part Number` | part number | |
| `manf#` | part number | |
| `RS P/N` | other order number | |
| `Order Qty.` | | what somebody has ordered |
| `Qty/Board` | quantity | |
| `Mouser Price/Stock` | | `Price` isn't a word for 'number' |
| `LCSC Assembly` | | |
| `JLCPCB Part Class` | | |

## Order numbers that name their shop

**Gap:** some makers write [an order number](spec-post-beta.md#what-does-the-program-save) into a column for something else, together with the name of the shop, such as `mouser # 71-CRCW06031K00FKEB` in a column 'part' (seen in p285).

**Pattern:** a cell of a BOM is an order number if it contains nothing but these three things, in this order:

- **The name of a shop:** `Mouser`, `Digikey`, `Digi-Key`, `LCSC` or `Tayda`.
- **Words for 'number',** if there are any, as in [the headings](#headings-made-of-known-words), also with `:` or `.`.
- **A number in the form of this shop:** at Mouser two or three digits, a hyphen and more characters, at Digi-Key an ending with `-ND`, at LCSC `C` and digits, and at Tayda `A-` and digits.

It doesn't matter which column the cell is in. The number then goes into the field of the shop, and the cell no longer counts as anything else. If the row already has an order number from a column for this shop, that one stays.

**What it gets wrong:** if the cell also contains other words, the program doesn't recognise the number. It can belong to another product then: in p362, it is a substitute for some builders, and somebody would order the wrong product. That also leaves out right ones, such as '3v3 regulator; mouser # 584-ADP150AUJZ-3.3R7' (seen in p286).

### Examples: `number_with_shop(cell)`

| cell | result |
|---|---|
| `mouser # 71-CRCW06031K00FKEB` | mouser 71-CRCW06031K00FKEB |
| `Mouser Part:652-PEC11L4215FS0015` | mouser 652-PEC11L4215FS0015 |
| `LCSC: C17710` | lcsc C17710 |
| `Mouser part no 612-1RWHT, 612-1R-BK` | |
| `Substitute if you use a Teensy 3.6; Mouser PN 80-C1206C111J1G` | |
| `tayda 100k` | |
| `Mouser` | |

## Cells that aren't part numbers

**Gap:** some makers write something else into a column or a field for [part numbers and order numbers](spec-post-beta.md#what-does-the-program-save), such as `Thonk`, `DNP`, `hand-soldered` or `I will supply`. If this counted as a number, the component would look as if a factory could order it.

**Pattern:** a cell in one of the fields `part_number`, `lcsc`, `mouser`, `digikey`, `tayda` and `other_order_number` is a number if it contains at least one digit. It also is one if it's a single word in capitals with a hyphen, such as `TD-OCSE-B-DM`. These aren't numbers, although they look like it: a value such as `10k`, `4k7`, `1/4W` or `5%`, a package size such as `0805`, a price such as `$0.10`, and words such as `ON-ON`, `NON-POLAR` or `DO-NOT-FIT`. The text of all other cells goes into the field `maker_notes`, with two exceptions: a cell that means `not fitted`, such as `DNP`, only gives the component this mark, and `undefined`, which a program has left behind, counts as empty.

**What it gets wrong:** a text with a digit counts as a number, such as `see page 3`.

### Examples: `is_number(cell)`

| cell | result |
|---|---|
| `C17710` | yes |
| `TD-OCSE-B-DM` | yes |
| `603-MFR-25FRF52-47K` | yes |
| `0805` | |
| `10k` | |
| `1N4148` | yes |
| `$0.10` | |
| `ON-ON` | |
| `Thonk` | |
| `DNP` | |
| `hand-soldered` | |

## Forms of the cells in a column

**Gap:** if the heading of a column isn't known, the program looks at [the typical form of the cells](spec-post-beta.md#how-does-the-program-read-boms-and-placement-files). It needs to know how makers write references, values and the rest.

**Pattern:**

| Information | Typical form of a cell |
|---|---|
| reference | one or more references and nothing else, such as `R1`, `C4, C7` or `R1-R4`. Each has letters and then a number, sometimes with an addition such as `_1`. Hardly any reference occurs twice in the column |
| value | a number with a prefix, or with a unit of resistance, capacitance, inductance or frequency, such as `10k`, `4k7`, `470R` or `100nF`. Spaces don't matter, so `100 nf` has this form too |
| footprint | one word that contains a known package, such as `0805`, `SOT-23` or `DIP-8`. The word list `component-words.tsv` marks the known packages |
| quantity | a whole number that matches the number of references in the same row, or one that is written as a multiple, such as `2x`. Only rows with references count for the match |
| mounting | one of the words that [say SMD or THT outright](#words-in-names) and nothing else, except an addition in brackets, such as `SMT`, `Thru-hole` or `SMD (1608)`. It counts for its own row, whatever the other cells contain |
| tolerance, voltage, power | a percentage, or a number with a unit of voltage or power, such as `1%`, `50V` or `1/4W` |

- **Prefixes:** p, n, u, µ, m, k, M and G.
- **Units:** Ω, which can also be written as `R` or `ohm`, F, H and Hz.
- **Units of tolerance, voltage and power:** %, V and W.
- **Decimal point:** a point or a comma. The prefix or the unit can also stand in its place, as in `4k7`.
- **Quantities:** an `x` beside the number means a multiple, as in `x16` or `2x`.

**What it gets wrong:** a cell that contains more than the value, such as `10k 1%`, doesn't have this form. If most cells are like this, the program can only recognise the column by its heading.

## Titles in a BOM

**Gap:** the program uses [the title above a component](spec-post-beta.md#how-does-the-program-read-boms-and-placement-files). It has to know what a title is, and what it can take from it.

**Pattern:**

- **What a title is:** a row with a single filled cell that contains neither a reference nor a quantity. It can also stand above the row with the headings. In a Markdown file, the title is the last heading above the table, or the last line above it that is completely bold.
- **SMD or THT:** all words in the title that say SMD or THT have to say the same. Otherwise, the title says nothing. Packages count too, such as `0603`.
- **The kind:** a title can only say that something is `other`, for example 'Resistors' or 'Capacitors'. Panel hardware and chips mostly say themselves what they are.
- **In a PDF,** a title only counts if it contains one of the words that [say SMD or THT outright](#words-in-names). There, a long cell often goes on in the next line and then looks like a title.
- **Where a title ends:** at the next title, also if the program can't take anything from that one. This holds in PDFs too. Otherwise, 'Resistors THT' would also be true of the capacitors and chips further down (seen in the BOM of BitMap).

**What it gets wrong:**

- A title counts up to the next one. If a maker begins a new group without a title, the old one still counts (seen in the BOM of Blinds, where the jacks stand below 'SMT parts'). This only matters if the row itself doesn't say what it is.
- In a PDF, a title such as 'All parts 0805 unless stated' doesn't count (seen in p381).
- If a broken cell in a PDF contains the name of a footprint with SMD or THT, such as `Diode_THT:D_DO-41_SOD81`, it counts as a title for the rows up to the next one (seen in the BOM of Crimps).
- A table that is written in HTML inside a Markdown file doesn't get a title from the headings of the file.

### Examples: `kind_from_title(title, footprint, value, reference)`

| title | footprint | value | reference | result |
|---|---|---|---|---|
| `Resistors 0603 (1%)` | | 51R | | other SMD |
| `SMT parts` | | | IC2 | chip SMD |
| `PTH parts, top side` | | | IC1 | other THT |
| `SMT parts` | | Jack | J1 | panel hardware THT |
| `SMD and THT parts` | | 10k | R1 | other |

## Lists of references over several rows

**Gap:** [a long list of references](spec-post-beta.md#how-does-the-program-read-boms-and-placement-files) can go over several rows. The value and the quantity can stand in the first of these rows, in the last one, or in between.

**Pattern:** if a cell contains only references and ends with a comma or a semicolon, the list goes on in the next row. The next cell in this column also has to contain only references, or numbers in the short form `R3, 5, 9`. The program puts both rows together. But if any other column is filled in both rows, they stay separate.

The program does this before it works out what each column contains.

**What it gets wrong:** if a list goes on without a comma at the end of the row, the program doesn't notice it. The second row then has references, but no value.

### Examples: `joined_rows(rows)`

| rows | result |
|---|---|
| `R1, R2,; ; / R3; 10k; 3` | `R1, R2, R3; 10k; 3` |
| `R1,4,5,; ; / 28,31; 33K; 5` | `R1,4,5, 28,31; 33K; 5` |
| `R1,; 10k; 1 / R2; 22k; 1` | `R1,; 10k; 1 / R2; 22k; 1` |

A semicolon separates two columns, and ` / ` separates two rows.

## Quantities in the column with the values

**Gap:** [the quantity and the value can stand in one cell](spec-post-beta.md#how-does-the-program-read-boms-and-placement-files), but a value can also begin with a number and a space, such as `1 uF`.

**Pattern:** a number at the beginning of the cell, as in `5 100nF`, or with an `x` at its end, as in `100nF x5`, is a quantity if both of these are true:

- In at least four of five cells of the column that have such a number, it is equal to the number of references in the same row.
- At least one of these rows has two or more references. Otherwise, the column could simply contain values such as `1 uF`.

Rows without a reference don't count here. If both are true, all numbers in this place are quantities, also those that don't match and those in rows without a reference. They count as the quantity of the row, unless the table has a column for it.

**Rows in which the column for the quantity is empty:** a table can have a column for the quantity, and only in some rows of a PDF, the number has slipped into the next column, as in `6 B10K` or `2 D1, D2`. If the table has several such columns, the one directly in front of the references counts. If this column is empty in a row, and the value or the reference begins with a number and a space, the number is the quantity of this row, if it is equal to the number of references. In the value, this only counts if the rest doesn't begin with a unit, as in `1 uF` or `1 uF 50V`. In the reference, names count too, as in `2 CV_LEVEL, OFFSET`, if they contain no small letters or have a number. `0 Transistors` and `1 Transistors` are titles.

**What it gets wrong:** if every row has only one reference, and the table has no column for the quantity, the number stays in the value.

### Examples: `values(references, cells)`

| references | cells | result | Remark |
|---|---|---|---|
| `C1, C5, C7 / R1, R2 / U1` | `3 100nf / 2 10k / 1 TL072` | 100nf; 10k; TL072 | |
| `C1, C2 / D1, D2, D3` | `100nF x2 / 1N4148 x3` | 100nF; 1N4148 | |
| `C1 / C2 / R1` | `1 uF / 1 nF / 10k` | 1 uF; 1 nF; 10k | no row has two references |
| `C1, C2 / C3` | `10 uF / 47 uF` | 10 uF; 47 uF | the numbers don't match |
| `R1, R2 / - / C1, C2, C3` | `2 10k / 6 red knob / 3 100nF` | 10k; red knob; 100nF | the second row has no reference |

## Limits for the columns of a table

**Gap:** the program recognises a column [by the form of its cells](spec-post-beta.md#how-does-the-program-read-boms-and-placement-files), but not every cell has this form. A reference is letters and a number, but the names of many products look the same. Nobody knows yet which limits are right.

**Pattern:**

- **Which cells count:** only the filled ones below the row with the headings, and only in rows with at least two filled cells. A row with a single filled cell is usually a title, or a text that isn't part of the table.
- **Which rows count for values:** only those for resistors, capacitors and inductors, because only these have such values. In the other rows, the same column often contains names such as `TL072`. These rows are the ones whose references have the letters `R`, `C` or `L`, and no other letters. So the program looks for the references first. If a table has no such rows, all rows count.
- **If the heading isn't known,** the program knows what a column contains if most cells have one of the forms.
- **If most cells have the form of a value,** the column contains the values, whatever its heading says.
- **If the heading says references,** most cells have to contain at least one reference. It doesn't matter how often a reference occurs.
- **If no column has the references,** but a column has the unclear heading 'Part', 'Parts' or 'Name', it contains the references if at least half of its filled cells, and at least three, consist only of references. For this count, the letters of each reference have to be in `reference-letters.tsv`, because such a column often contains names of products, such as `TL072`. Here too, it doesn't matter how often a reference occurs. In this column, a cell only has references if more than half of its words look like references. Otherwise, the whole cell is a description, such as `HEX NUT M3` (seen in p387).
- **If the heading says quantities,** and the table has references, most quantities have to match them.
- **If an unclear heading usually means the value,** such as 'Comment', this meaning only counts if at least half of the rows with a reference have something in this column. Every component has a value, so a column that is mostly empty contains notes. Its few filled cells don't give it another meaning either.
- **'Most cells'** means more than half of them.
- **'Hardly any'** means at most one in ten references of the column. If `R1` is there twice, that is one repeat.
- **A cell has the form of references** if every word in it is a reference by [the pattern below](#references-in-a-row-of-a-bom), without its fifth and sixth points. It contains a reference if at least one word is.
- **The number in a reference** has at most three digits. This only matters for recognising the column.

**What it gets wrong:**

- A short BOM without a known heading for the references isn't recognised if one reference is there twice, because that is already more than one in ten. The same happens if a BOM names many chips a second time for their sockets.
- A BOM whose references mostly have four digits, such as `R1001`, isn't recognised.
- Names of products such as `TL072` or `BC547` look like references. A column with mostly such names can be taken for the references if its heading isn't known, or if it says 'References'.
- If the references are in a column with the heading 'Part', 'Parts' or 'Name', and a cell has as many other words as references, such as `R1 matched`, the program takes the cell for a description. The row then only counts if it has a quantity.
- If nearly half of the cells in a column have another form, the program still uses the column, and nothing points to the other cells.

### Examples: `columns(headings, rows)`

| headings | rows | result | Remark |
|---|---|---|---|
| `Mfr.; Mfr. #` | `Yageo; RC0805FR-07 / TI; TL072` | manufacturer; part number | |
| `Designator; Value` | `R1; 10k / R1; 22k / C1; 10n` | reference; value | a BOM for two boards |
| `Name; Value` | `R1; 10k / R1; 22k / C1; 10n` | reference; value | 'Name' is unclear, but all its cells are references |
| `Name; Qty` | `TL072 op amp; 2 / BC547 transistor; 4 / LM358 op amp; 1` | description; quantity | names of products that look like references |
| `#; Part` | `2x; red knob / 4x; screw` | quantity; description | 'Part' is unclear, and its cells have no typical form |
| `Designator; Comment` | `C1; / C2; / U1; LQFP-64` | reference; - | only one of three cells is filled, so these are notes and not values |
| `Designator; Details` | `R1; 0805 / C1; 0603` | reference; footprint | 'Details' is unclear, and the cells are packages |
| `Designator; Notes` | `R1; matched / C1; film is better` | reference; maker notes | |
| `Name; Text` | `J1; turns RV8 up / J2; see R11 / J3; the output` | reference; - | a text isn't a reference |

They are written as on [spec-post-beta.md](spec-post-beta.md#examples-columnsheadings-rows).

## Tables that add nothing

**Gap:** the program leaves out [tables that name the same components again, or have nothing to do with components](spec-post-beta.md#how-does-the-program-read-boms-and-placement-files). It has to recognise them.

**Pattern:**

- **Tables without references:** if any of the tables in a file have a column of references, the program uses only those.
- **Tables that only name references:** if more than half of the references in a table stand in rows that say nothing else about their components, the program leaves the table out. In most cases, it is the text of a schematic, or a list of the pins of a chip. Titles don't count, but a quantity does. If the name of the file [says that it is a BOM](#file-names-that-say-what-a-file-is), the table stays, because then the program has probably lost the other columns of a real BOM.
- **Components that are there twice:** if all components of a table are also in another table of the same file, with the same references and values, the program leaves this table out. If both tables contain the same components, it keeps the first one. Only tables of the same kind can replace each other, so a placement file never replaces a BOM.
- **Several versions in one spreadsheet:** if the names of the sheets differ only in [the version number](#versions), such as `Ripples v4.0` and `Ripples v9.0`, the program uses only the newest (seen in p705, p706 and p712).

The extraction report names every table that was left out. If no table of a file is left, the file isn't a BOM, and the document list gives this reason.

**What it gets wrong:** when a file contains a table with references, its tables without references aren't used. If one of them names knobs or screws, these are missing in the parts table. And if a real BOM stands in a file with another name, such as an assembly guide, and the program loses its columns, all of its components are missing (seen in p233, p234 and p883).

## References in a row of a BOM

**Gap:** the program [counts the references in a row](spec-post-beta.md#how-many-components-does-a-row-of-a-bom-stand-for). But makers also write notes into this column, or use names such as `DOWN-TRIG` that don't look like references.

**Pattern:**

1. The program removes stars, and everything in brackets.
2. It splits the rest into words, at commas, semicolons and spaces. The long dashes `–` and `—` count as hyphens.
3. If a word is a range, such as `R1-R4` or `P_ATN1-P_ATN4`, it stands for all references in this range. Both ends need the same letters, and spaces around the hyphen don't matter.
4. If a number stands behind a reference without letters of its own, as in `R3,5,9,11`, it gets the letters of the reference before it. This only holds if the cell contains a comma, if every word is a reference or a number with at most four digits, and if the result matches the quantity. If the row has no quantity, the numbers have to go up instead, as in `R11,25,26`. As long as the program is still looking for the columns, neither of these two conditions counts.
5. A range can leave out the letters of its end, as in `R4-12`. It only counts as a range if the row then has exactly as many references as the quantity says. For example, `R1, R2, R4-12` with the quantity 11 stands for `R1`, `R2` and `R4` to `R12`.
6. If the quantity says that there are exactly as many components as words, all words are references. But `IC SOCKET` with the quantity 2 isn't two components. So if only spaces separate the words, all of them have to look like references. A word in capitals with an underscore does too, such as `M_IN`. Or there are at least three words without small letters, and one of them begins with letters and a number, as in `ATT DECAY F1 F2`. As long as the program is still looking for the column with the quantities, it leaves out this point.
7. Otherwise, only those words are references that have letters, then a number, and sometimes an addition, such as `R1001`, `C7_1` or `U14R`. A word such as `C_LED` or `R_INS_PROT` is one too, if the letters before the first underscore are in `reference-letters.tsv`. So is a word that Eagle has made up, such as `U$3`. This doesn't count as long as the program is still looking for the columns. An underscore behind the first letter counts as a letter, as in `C_FB_A1`. A short name with a colon in front of the reference belongs to it, as in `A:R8`. This is how Eagle writes the channels of a circuit. If a word without a number stands in front of a reference, its letters have to be in `reference-letters.tsv`. So `HEX NUT M3` and `SOCKET TL084` contain no reference, but `DA1 1` does. Other letters only count if at least two references in the cell have them, each with a number of at most two digits, as in `USB A USB1, USB2`. This last condition doesn't count while the program is still looking for the columns.

In boards, schematics, iBOMs and placement files, every reference stays as it is.

**What it gets wrong:**

- In a BOM without quantities, names such as `DOWN-TRIG` don't count.
- If a note in this column names a product, such as `TL072`, it counts as a reference.
- A reference can still get lost, such as `RL3` in p404, `VCA1IN` in p808, and `Q` in the row with the knobs of p124.
- `R1-4` isn't a range if the row has no quantity, or another one, because names of products look the same, such as `LED3-10`. The program then uses the quantity.

### Examples: `references(cell, quantity)`

| cell | quantity | result | Remark |
|---|---|---|---|
| `R1, R2` | 2 | R1 R2 | |
| `R1-R4` | | R1 R2 R3 R4 | |
| `C7_1; C7_2` | 2 | C7_1 C7_2 | |
| `D7, D8 (see R11)` | 2 | D7 D8 | |
| `DOWN-TRIG, OUT, U14R` | 3 | DOWN-TRIG OUT U14R | |
| `DOWN-TRIG, OUT, U14R` | | U14R | nothing confirms the other two |
| `M_R38, C_FB_A1` | | M_R38 C_FB_A1 | |
| `R3,5,9,11` | 4 | R3 R5 R9 R11 | |
| `R1, R2, R4-12` | 11 | R1 R2 R4 R5 R6 R7 R8 R9 R10 R11 R12 | |
| `J1-3` | 3 | J1 J2 J3 | |
| `LED3-10` | 2 | | the quantity doesn't match a range, so only the quantity counts |
| `C_LED, R_LED` | | C_LED R_LED | |
| `R1–R4` | 4 | R1 R2 R3 R4 | a long dash |
| `R11,25,26` | | R11 R25 R26 | |
| `U$3, U$4` | | U$3 U$4 | |
| `ATT DECAY F1 F2` | 4 | ATT DECAY F1 F2 | |
| `IC SOCKET` | 2 | | |
| `HEX NUT M3` | 1 | | |
| `DA1 1` | 1 | DA1 | |
| `USB A USB1, USB2` | | USB1 USB2 | |
| `M_IN M_OUT` | 2 | M_IN M_OUT | |
| `A:R8, B:R8` | | A:R8 B:R8 | |
| `R1, R2, R3` | 4 | R1 R2 R3 | both numbers are possible |
| `red knob` | 1 | | |
| `Resistors` | | | a title |

## Gerbers: layers and holes

**Gap:** the program checks whether [every opening lies on a drilled hole, and whether there are holes for components](spec-post-beta.md#what-does-the-program-read-from-gerbers). For this, it has to know which file is which layer, how close is close enough, and which holes are for components. And it has to know which files belong to the same board.

**Pattern:**

- **Which files belong together:** all gerbers in one archive, also in its subfolders. Outside of archives, all in one folder. If the same layer is there more than once in an archive, each of its folders counts by itself. If it is there more than once in one folder, the gerbers show nothing.
- **Which layer a file is:** the program uses the first of these that says it.
  1. The file itself, if it has a line with `FileFunction`.
  2. The extension: `.gtp` is the paste layer of the front and `.gbp` that of the back, `.gts` is the mask layer of the front and `.gbs` that of the back.
  3. The file name. `paste` means a paste layer. `mask` means a mask layer, if the name doesn't contain `paste` too. `top`, `front` or a single `F` means the front. `bottom`, `bot`, `back` or a single `B` means the back.
- **Which files show the holes:** those with the extensions `.drl`, `.xln`, `.exc` and `.drd`.
- **When an opening lies on a hole:** if their middles are less than 0.2 mm apart.
- **Which holes are for components:** those with a diameter from 0.6 to 1.6 mm. Smaller ones only connect two layers, and larger ones are for screws, or in a front panel for jacks and pots.

**What it gets wrong:**

- Files from older versions of Eagle have other extensions, such as `.stc` for a mask layer. Some programs write the holes into a `.txt` file, or don't say how the numbers in the file are meant. Such gerbers don't lead to an answer.
- Some openings don't belong to a component, for example test points. A board that has them doesn't get the answer `THT`, even if it has no SMD components.

We tested this on all modules that have gerbers and a board that the program can read (2026-12-26). For 75 of them, the gerbers show that everything is THT, and in 74, the board says the same. The other one is p31: its folder contains the gerbers of [another version](#gerbers-for-every-board).

# Step 3: Build the parts table

The first five patterns help with [choosing the documents of a module](spec-post-beta.md#which-documents-does-the-program-use-for-a-module).

## Solder stencils and front panels

**Gap:** the program leaves out solder stencils and the gerbers of front panels, but their contents don't show what they are. d, 2026-12-24, about going by the file name: 'yes that seems like the simplest solution'.

**Pattern:** spaces and punctuation marks don't matter here, so `front_plate` is the same as `frontplate`.

- **Solder stencils:** a board whose file name contains `stencil`, or gerbers whose name contains it.
- **Front panels:** gerbers whose name contains `panel`, `faceplate` or `frontplate`. The words `panelized` and `panelised` don't count, because they mean a sheet with several copies of a board.
- **What the name of gerbers is:** if all gerbers of an archive [belong together](#gerbers-layers-and-holes), the name of the archive, whatever its subfolders are called. Otherwise, the name of the folder that they are directly in. If this name is only `gerber` or `gerbers`, the name of the folder or archive above it counts. Those further up don't count, because a folder such as `panel_and_expanders` can also hold real boards. Gerbers are also left out if every single file has the word in its name.

The program never leaves out the board file of a front panel because of its name. Some makers put components on such a board, so its components decide.

**What it gets wrong:**

- A front panel with another name isn't recognised. That only matters if the panel has holes of the size for components. If the module has no other document that the program can use, its answer is then wrongly `THT`.
- The gerbers of a real board are left out if their name contains `panel` for another reason, for example `touch_panel_filter` or `Panel-Board` (seen in p207). In p1183, the front panel is itself a board with SMD components. Its BOM names them all, so nothing is missing there. If the module has other gerbers, its answer can then be wrongly `THT`. Otherwise, it stays blank.

### Examples: `left_out(document)`

| document | result | Remark |
|---|---|---|
| `vca-stencil.kicad_pcb` | yes | |
| `front-panel.kicad_pcb` | no | its components decide |
| `gerbers/vca-panel.zip` | yes | also if the gerbers are in a subfolder such as `CAM/GerberFiles/` |
| `boards.zip!panel/` | yes | the folders of this archive count by themselves |
| `boards.zip!main/` | no | |
| `Panel/gerbers/` | yes | gerbers in a folder |
| `panel_and_expanders/main/` | no | |
| `vca_panelized.zip` | no | several copies of a real board |
| `touch_panel_filter/` | yes | wrong, this is a real board |

## Backups

**Gap:** the program leaves out a maker's backup if the module has the original too. It has to recognise both.

**Pattern:**

- **A backup** has `backup`, `autosave` or `-bak` in its path.
- **The original** isn't a backup and has the same file name, apart from these words and from version numbers.
- **A copy that KiCad has saved automatically** has a file name that begins with `_autosave-`.

**What it gets wrong:**

- When a maker has renamed a board, a backup with the old name counts as a further board. Only KiCad's automatic copies don't (seen in p247).
- If one of several boards only exists as an automatic copy, it is left out.
- When a module has several backups of a board, but not the original, each of them counts as a board, unless they have version numbers.
- A new module whose board looks like a backup of a board that we have isn't reported, so nobody notices it.

## Versions

**Gap:** the program uses only the newest version of a document. It has to recognise versions, and which one is the newest.

**Pattern:**

- **What a version number is:** a number behind `v` or `rev`, such as `v2`, `rev3` or `v1.2`. Spaces and punctuation marks can stand in between, as in `Rev 2` or `rev_2`. A letter behind the number belongs to it, as in `v1b`. The `v` or `rev` stands at the beginning of a name, or behind a space or a punctuation mark. A dot joins two numbers. An underscore does too, as in `Rev 1_1`, but only if the second number has one or two digits, and neither a digit nor a letter follows. So `v2_170` is version 2 of something called `170`, `v21_4hp` is version 21 of something with 4 HP, and `v2_1U` is version 2 of something with the height 1U.
- **Which documents are versions of each other:** those whose paths are the same if we take out the version numbers with their `v` or `rev`, and the spaces and punctuation marks next to them.
- **Which version is the newest:** the one with the highest number. `v1.10` is newer than `v1.9`, `v1a` is newer than `v1`, and `v1.0` is the same as `v1`. If two documents have the same newest version, both stay. If a path has several version numbers, the first one that differs decides. A path without a version number is the oldest version, because makers usually start to number with the second one.

**What it gets wrong:**

- Old versions that are marked in another way, for example by a date, count as further boards.
- `v2_12` counts as version 2.12, even if the maker means version 2 with a width of 12 HP.
- A version isn't recognised if it follows the name directly, as in `ilseREV2` (seen in p243).
- Two boards that differ only in the version number can be different circuits. Then one of them is left out.
- When two folders number the same two boards in opposite order, both boards count as old, and the module has no board.
- A new module whose board looks like an old version of a board that we have isn't reported, so nobody notices it.

### Examples: `newest(paths)`

| paths | result | Remark |
|---|---|---|
| `v1/main, v2/main` | v2/main | |
| `main, main_v2` | main_v2 | |
| `main_v1.9, main_v1.10` | main_v1.10 | |
| `main_rev3a, main_rev3b` | main_rev3b | |
| `main_v1, main_v1a` | main_v1a | |
| `Rev 2 BOM, Rev 2.02 BOM, Rev 2.023 BOM` | Rev 2.023 BOM | |
| `psu_v2_170, psu_v2_250` | psu_v2_170, psu_v2_250 | two different documents |
| `Rev 1_0 BOM, Rev 1_1 BOM` | Rev 1_1 BOM | |
| `mixer_v2.kicad_pcb, mixer_v2_1U.kicad_pcb` | mixer_v2.kicad_pcb, mixer_v2_1U.kicad_pcb | a 3U board and a 1U board |
| `psu_v1_5V, psu_v1_12V` | psu_v1_12V, psu_v1_5V | two different voltages |
| `vca_v21_4hp, vca_v20_6hp` | vca_v20_6hp, vca_v21_4hp | two different widths |
| `mav1, mav2` | mav1, mav2 | no version numbers |

## The same board in two files

**Gap:** the program leaves out a board if its components are already on a larger board of the module. But the two files are rarely exactly the same, for example because the maker has changed a few values in one of them.

**Pattern:** the program begins with the board that has the most components, and keeps it. Then it goes on to the next smaller board, and compares it with each larger one that it has kept. It leaves the smaller board out if both of these are true for one of them:

- At least nine in ten of its components are on the larger board, with the same reference and the same footprint.
- At least half of its components also have the same value there. No value on both boards counts as the same value.

The name of the library in a footprint doesn't matter, and each component on the larger board counts only once.

If both file names contain [a version number](#versions), the program keeps the board with the higher number, also if it is the smaller one. But it needs at least three quarters as many components as the other one. Otherwise, it could be a different board, for example a small control board with its own version numbers. Only the numbers in the names of the files count here, and the last one in each name. For example, `adsr_v3` replaces `adsr2_v2` (p1055).

If two boards have equally many components, one that isn't new counts as the larger one. If that doesn't settle it, the one whose path comes first in the alphabet does. Things of the kind `not a component` don't count.

**Drawings of the front panel:** the program also leaves out a board if all of these are true:

- It has only panel hardware.
- More than half of it isn't connected to anything.
- Each of its references is also on another board that counts for the module. They can be spread over several boards, and the values and footprints can differ.

The references alone aren't enough. `J1`, `J2` and so on begin again on every board, so an expander with jacks of its own often has the same references as the main board (seen in p11).

**Where the limits come from:** those for the same board in two files come from a comparison of 198 modules with several boards. Boards that were drawn twice shared more than nine in ten components, and different boards fewer.

**What it gets wrong:**

- If the two files name the references, values or footprints differently, both boards count. That is usually the case if they come from two programs, such as KiCad and Eagle.
- The larger board stays, also if it is an experiment or an old version, and the smaller one is the real board. If the smaller one is new, nothing reports it.
- A board with very few components can have the same ones as a larger board by chance. Then it is left out, although the builder needs it.
- If the maker has connected the jacks and pots in a drawing of the front panel, they count twice.

### Examples: `boards_used(boards)`

| boards | result | Remark |
|---|---|---|
| `whole: R1-R20, left: R1-R10, right: R11-R20` | whole | |
| `main: R1-R20, main-new: R1-R19 C1` | main | equally many components |
| `main: R1-R20, control: R1-R10 C1-C5` | control, main | two different boards |

A reference that is on two of the boards has the same footprint and the same value on both.

## The same BOM in two files

**Gap:** the program [counts the components of a BOM only once](spec-post-beta.md#which-documents-does-the-program-use-for-a-module), but the two files are rarely exactly the same. For example, a BOM for the factory often lacks the THT components, and some columns get lost when the program reads a PDF.

**Pattern:** the program begins with the BOM that has the most references, and keeps it. Then it goes on to the next smaller BOM, and compares it with each larger one that it has kept. It only counts as a copy if all of these are true for one of them:

- At least nine in ten of its references are also in the larger BOM.
- Of the references that have a value in both BOMs, the values agree for at least three in four. Two values agree if they are [the same](#spelling-of-values-and-references), or if one contains all words of the other, such as `100nF` and `100nF Unpolarized capacitor` (seen in p730 and p1185).
- Something shows that the references mean the same components, and don't just happen to have the same names. One of these is enough:
  - At least one value agrees (seen in p474, where the program can read only a few of the values in the PDF).
  - At least nine in ten references of the larger BOM are also in the smaller one.
  - The smaller BOM has no values at all, but the larger one has. Then it is only a list of some components, for example in a README (seen in p729).

The name and the format of the files don't matter. If two BOMs have equally many references, one that isn't a PDF counts as the larger one, because the program can misread the columns of a PDF. After that, the one counts that says for more components whether they are SMD or THT. If that doesn't settle it, the one whose path comes first in the alphabet counts. Things of the kinds `accessory`, `chip socket` and `not a component` don't count here.

**What it gets wrong:**

- If a module has two different boards, and the BOM of one of them happens to have the same references and mostly the same values as the BOM of the other, its components are missing.
- The program only compares components that have a reference, such as `R1`:
  - A BOM without any references is never recognised as a copy, so its components count twice, unless the two files are exactly the same.
  - If the smaller BOM counts as a copy, its components without a reference aren't counted, even if the larger BOM lacks them. In p16, p19, p24, p606 and p609, the smaller BOM has such components. Nobody has checked yet whether some of them are really missing.
- If a maker publishes two versions of a circuit board with different components, both BOMs count (seen in p174, which has one board for pushbuttons and one for toggle switches).
- If a part of the values is misread, both BOMs count.

### Examples: `boms_used(boms)`

| boms | result | Remark |
|---|---|---|
| `bom.csv: R1-R20 10k; bom.pdf: R1-R20 10k` | bom.csv | equally many references |
| `all.csv: R1-R20 10k, C1-C20 100n; factory.csv: C1-C20 100n` | all.csv | |
| `main.csv: R1-R20 10k; control.csv: R1-R10 47k` | control.csv, main.csv | the values differ |
| `main.csv: R1-R20; control.csv: R1-R10` | control.csv, main.csv | nothing shows that these are the same components |
| `a.csv: R1-R20 100nF; b.html: R1-R20 100nF Unpolarized capacitor` | a.csv | one value contains the other |
| `full.pdf: R1-R20 10k, C1-C20; board.xls: R1-R2 10k, C1-C20` | full.pdf | few values, but they agree |
| `bom.html: R1-R20 10k; README.md: R1-R5` | bom.html | the smaller one has no values at all |
| `front.csv: R1-R20 10k; back.csv: R1-R10 10k, R11-R20 47k` | back.csv, front.csv | two boards, and only half of the values agree |
| `a.csv: R1-R20; b.csv: R1-R19` | a.csv | nearly all references are the same |

Behind each file name are the references, and their value if there is one.

**The same pattern is used for other documents too:**

- **iBOMs and schematics:** if two of them name the same components, [the numbers](spec-post-beta.md#what-is-in-answerstsv) count each component only once (seen in p279).
- **Placement files of a module without a readable board:** if one repeats another, the program doesn't count it, and it completes the other one like a smaller BOM (seen in p731 and p861). Such files often have no values. Then nearly all references of both files have to be the same. So a file for the front of a board and another one for its back both count.

**Which BOM belongs to a placement file?** This only matters if the module has several BOMs or iBOMs, and no board that the program can read. If one of them names at least nine in ten references of the placement file, those of the same kind that name fewer belong to another board, unless they are copies of the first one. The program then takes nothing from them for this placement file (seen in p728, where both boards have an `R5`).

## Spelling of values and references

**Gap:** the program has to know [when two documents name the same component](spec-post-beta.md#when-do-two-documents-name-the-same-component), but makers can spell the same value or reference in different ways.

**Pattern:**

- **Values:** the program ignores spaces, capitals, stars, a `$` right behind a value and everything in brackets. So `100k`, `100 K`, `100k *`, `100k$` and `100k (Linear)` are the same. A `$` that stands alone or in front belongs to the text.
- **Values that say nothing:** a value that is only `~`, or only the one or two letters of its reference, such as `R` for `R1`, counts as blank. KiCad writes `~` for an empty value, and it uses the letters until the maker has given the component a value.
- **Values that are numbers:** if a value consists of a number with [a prefix or a unit](#forms-of-the-cells-in-a-column), the program compares the numbers. So `4k7` is the same as `4.7k`, and `100n` is the same as `0.1uF`. A number alone means ohms, so `470` is the same as `470R`. After a letter in the place of the decimal point, there can be two digits at most, because `1N4001` is the name of a diode.
- **Underscores:** they count as spaces, because KiCad writes `_` instead of a space into its placement files (seen in p392). So `Fuse 2A` is the same as `Fuse_2A`.
- **Commas between two digits:** they count as a decimal point, also in the middle of a name (seen in p949). So `LM4040AIM3-5,0` is the same as `LM4040AIM3-5.0`.
- **Symbols that were saved in the wrong encoding:** if a maker opens a UTF-8 file as Windows-1252 and saves it again, `µ` turns into `Âµ` (seen in p681). If the value can be written in Windows-1252, and the bytes are valid UTF-8, the program compares the text that these bytes stand for. It does this before it ignores capitals, because `Â` would otherwise turn into `â`. The parts table keeps what the maker wrote.
- **Additions:** a tolerance, a voltage or a power behind the number doesn't matter, so `10u/25V` is the same as `10u`. But any other word does: `10u bipolar` is another capacitor than `10u`.
- **References:** only capitals don't matter. `R1` and `R01` are different.
- **Letters of a reference:** those at the beginning, so `C` in `C_FB_A1`. Some makers write the part of the circuit in front, as in `S_R20`. So if letters and a number stand behind the first underscore, and these letters are in `reference-letters.tsv`, they count instead: here, `R`.

**What it gets wrong:**

- `TL084` and `TL084D` count as two values. If a document names no footprint, the [grade](spec-post-beta.md#what-if-the-documents-contradict-each-other) records this as a contradiction, although it can be the same chip (seen in p780).
- `10k lin` and `10k` count as two values, even if both mean the same pot.
- `1,000` counts as `1`, and `4,700p` as `4.7p`, because a comma always counts as a decimal point. The BOM of p361 has `4,700p` for the 4.7n on the board. It names no reference there, so it does no harm.
- `1M` and `1m` count as the same value, because capitals don't matter.

### Examples: `same_value(first, second)`

| first | second | result |
|---|---|---|
| 100n | 0.1uF | yes |
| 4k7 | 4.7K | yes |
| 470 | 470R | yes |
| 2,2µF | 2.2uF | yes |
| `10k *` | 10k | yes |
| `100k (Linear)` | 100k | yes |
| `33K$` | `33K (0.1%)` | yes |
| `100k 0.1%` | 100k | yes |
| `10u/25V` | 10uF | yes |
| `10u bipolar` | 10u | |
| 1N4001 | 1N4004 | |
| 100n | 100p | |
| Fuse 2A | Fuse_2A | yes |
| `LM4040AIM3-5.0/NOPB` | `LM4040AIM3-5,0/NOPB` | yes |
| 10µF | 10ÂµF | yes |

## Sizes of packages

**Gap:** a number doesn't count for a component if the other document names [another package](spec-post-beta.md#what-if-the-documents-contradict-each-other). But makers write the names of packages in very different ways. For example, `SO-8` and `SOIC-8` are the same package.

**Pattern:** the program only compares the sizes `0201`, `0402`, `0603`, `0805`, `1206`, `1210`, `1812`, `2010` and `2512`, without the name of the library. Another digit must not stand directly before or behind them. Two packages are different if both footprints contain exactly one of these sizes, and it isn't the same one.

**What it gets wrong:** all other differences go unnoticed, for example between `SOIC-8` and `TSSOP-8`, or if one document writes the metric name `1608` instead of `0603`.

### Examples: `another_package(first, second)`

| first | second | result | Remark |
|---|---|---|---|
| R0603 | R0402 | yes | seen in p284 |
| `Resistor_SMD:R_0603_1608Metric` | R0603 | | |
| `Resistor_SMD:R_0603_1608Metric` | | | the other document names no footprint |
| SO-8 | SOIC-8 | | |
| `LED_0603` | `D_SOD-123` | | only one of them is a size |

## Things that aren't components

**Gap:** the program has to recognise [things that are only drawn like a component](spec-post-beta.md#what-kind-of-component-is-it), such as holes and logos.

**Pattern:** something is `not a component` if one of these is true:

- The document shows fewer than two pads for it.
- It is a solder jumper: the name of its footprint contains the word `jumper`, and it has only flat pads, such as `JUMPER-3` (seen in p273). These are bare pads that somebody can connect with solder, so nobody has to buy or place anything. A pin header for a jumper has drilled pads.
- Its description begins with 'Mounting hole'. In KiCad, this is the name of the symbol for holes. Makers also use it for the holes in the front panel, and then the footprint has a name such as `PanelHole_AudioJack`.
- It only has [a placeholder](#placeholders-for-references) as its reference, and it is marked `not in BOM`.
- Its reference begins with `#`. In KiCad, such symbols are only drawn in the schematic and are neither on the board nor in the BOM. Most of them stand for the power supply. Some makers also use them to show the components of another circuit board (seen in p536). The last line of KiCad's placement files, `## End`, looks the same.
- Its reference begins with `PCB` or `PPCB`, and nothing else names a kind. Some makers list the bare board in their BOM.
- Its reference is `Hole`, `IMG`, `Copper Fill`, `Pad` or `Fiducial`, with or without a number, and nothing else names a kind. Some placement files also list the holes, pictures and copper areas of a board (seen in p285).
- It has no reference, nothing names its kind, and its value ends with `PCB`, `panel` or `faceplate`, such as 'Main PCB' or 'Aluminium front panel'. If it has no value, its description counts. It may have at most eight words, because a longer text says something else. But if the maker's notes, or a description beside a value, contain `SMD` or `SMT`, the row counts as SMD of unknown kind. Some boards come with SMD components that are already soldered, and often only such a note says so. Without it, the module could wrongly become `THT`.
- None of its pads is connected, its reference isn't an ordinary one, and it isn't THT panel hardware. An ordinary reference consists of letters from `reference-letters.tsv` and a number. For example, the size guide of p1262 has references such as `SOT23` and `0805`. THT panel hardware is an exception, because some makers don't connect their jacks and pots in the file, although the builder needs them (seen in p508). If nothing on the whole board is connected, this point doesn't count.

**What it gets wrong:**

- If a maker forgot to connect a real component and also gave it an unusual reference, the program leaves it out, unless it is THT panel hardware.
- Something that has to be soldered, but is only called 'LED panel', for example, counts as `not a component`. We haven't seen this in any module.
- If a note beside the bare board only says 'pre-soldered' or 'pre-assembled', nobody knows what is on the board. The program then leaves out the row, and the answer can be wrongly `THT`.
- Connectors with a single contact, such as blade terminals, count as `not a component`.
- Pads for soldering wires, and solder jumpers whose footprint has another name, such as `SJ_2S-NO`, count as components if they have two or more pads and the word list doesn't have their name in this spelling. If the pads are flat, they even count as SMD.
- An SMD pin header whose footprint is called `jumper` would be left out. We haven't seen this in any module.

### Examples: `not_a_component(reference, description, marks, connected, component)`

| reference | description | marks | connected | component | result |
|---|---|---|---|---|---|
| SOT23 | | | no | other SMD | yes |
| SOT23 | | | yes | other SMD | |
| R10 | | | no | other SMD | |
| STEP1 | | | no | panel hardware THT | |
| J4 | Mounting Hole with connection | | | panel hardware | yes |
| SW1 | Rotary encoder with mounting holes | | yes | panel hardware THT | |
| `REF**` | | not in BOM | | | yes |
| `REF**` | | | | | |
| PCB:DIYVCO3C | | | | | yes |
| PCB_CON1_2 | | | | panel hardware THT | |
| #RV1 | | | | panel hardware | yes |
| `## End` | | | | | yes |
| Hole6 | | | | | yes |
| Copper Fill5 | | | | | yes |
| PAD1 | | | | other SMD | |

The column `component` contains what the names and pads say. All of these have at least two pads, or the document doesn't show the pads.

### Examples: `bare_board(value, description, maker_notes)`

| value | description | maker_notes | result | Remark |
|---|---|---|---|---|
| Main PCB | | | not a component | |
| | Aluminium front panel | | not a component | |
| Main PCB | | BC847 SMD transistor pre-soldered | unknown SMD | the factory has soldered something to it |
| Main PCB | with SMD parts | | unknown SMD | |
| Main PCB | | pre-assembled | not a component | the note doesn't say what is on it |

These examples are for rows without a reference.

### Examples: `kind(footprint, value, reference, flat_pads, drilled_pads)`

| footprint | value | reference | flat_pads | drilled_pads | result | Remark |
|---|---|---|---|---|---|---|
| JUMPER-3 | JUMPER-3 | JP1 | 3 | 0 | not a component | a solder jumper |
| `PAD-JUMPER-2-NC_BY_TRACE_NO_SILK` | | A->B | 2 | 0 | not a component | |
| `parts:Jumper_1x02` | | JP2 | 0 | 2 | panel hardware THT | a pin header |

## Marks that are meant for the factory

**Gap:** the builder needs a component if [its mark is only meant for the factory](spec-post-beta.md#what-do-the-makers-marks-mean-for-the-builder). The files don't say what a mark is meant for.

**Pattern:** if a document marks THT panel hardware as `not fitted` or `not in BOM`, the same marks on its other THT components are also meant for the factory. The maker then used them for everything that is soldered by hand.

**What it gets wrong:**

- If one pin header really isn't needed, and the document also marks a THT chip that isn't needed, the program takes both for needed.
- SMD components with a mark stay open, even if the factory only leaves them out because of their price.

### Examples: `builder_needs(component, mark, THT_panel_hardware_marked)`

| component | mark | THT_panel_hardware_marked | result |
|---|---|---|---|
| panel hardware THT | not in BOM | yes | yes |
| panel hardware SMD | not in BOM | no | yes |
| chip THT | not fitted | yes | yes |
| chip THT | not fitted | no | |
| other SMD | not fitted | yes | |

## Components that the maker calls optional

**Gap:** the program treats components differently [if the module works without them](spec-post-beta.md#what-if-the-smd-components-are-optional). Makers write this in many ways, and often they mean something else, such as a different product.

**Pattern:** a component is optional if the word `optional` or `opt` stands by itself in its value, its description, its title or the maker's notes. It stands by itself if it is the whole cell, or if there is nothing else between two commas or brackets. The beginning and the end of the cell count like a comma, and so does the end of a bracket. Capitals don't matter.

**What it gets wrong:**

- Other words with the same meaning, such as 'or omit' or 'can be skipped', don't count. The answer then stays as if the component was needed.
- If only the BOM calls a component optional, but the answer comes from the board, the program doesn't notice it.

### Examples: `is_optional(cell)`

| cell | result | Remark |
|---|---|---|
| `optional` | yes | |
| `10M [optional]` | yes | |
| `TDK_B72500 [OPT]` | yes | |
| `optional, should improve switching noise filtering` | yes | |
| `(optional) should be subminiature` | yes | |
| `Optional Substitute: TL074` | | another product |
| `Ceramic (Optional for 3.3V)` | | only in some cases |
| `reverse power protection optional, could jumper these` | | not clear enough |
| `10n opt` | | `opt` can also be part of a name |

## Words in names

**Gap:** the program compares [each word of a name](spec-post-beta.md#how-does-the-program-find-a-word-in-a-name) with the word list. It has to know where a word begins and ends, and which spellings mean the same.

**Pattern:**

- **Where a word begins and ends:** the program splits a name at spaces and punctuation marks, and wherever a letter meets a digit. So `R0805` becomes `R` and `0805`, and the program finds the package `0805`. The number in `C120641` stays whole, so the program doesn't mistake it for the package `1206`.
- **Entries with several words:** if an entry in the word list has several words, such as `pin header`, they have to follow each other in the name.
- **Names with several words from the word list:** the program uses the one that is nearest to the top of the word list and answers the question, for example which kind the component is. So the order of the word list matters. For example, KiCad calls ordinary THT diodes `D_DO-35_SOD27`, although `SOD` usually means SMD. That's why `do 35` stands above `sod`. The words that say SMD or THT outright are at the top. These are `smd`, `smt`, `surface mount`, `tht`, `th`, `pth` and `through hole`. In the word list, `metal film` and `1/4 W` stand for THT too, because nearly all makers write this only about resistors with wires. They are at the end, so any package counts more. Pairs of numbers such as `2 x 5` are at the end, because they can also be the size of a chip, as in `QFN-44_EP5.2x5.2mm`. And an entry such as `sot 54` has to stand above `sot`, or it never counts.
- **Sizes aren't pin headers:** entries such as `2 x 2` stand for pin headers, here with two rows of two pins. But a size can contain the same characters: `2x2` is in the middle of `3.2x2.5mm`. So an `x` between two numbers only counts for such an entry if neither number has a decimal point or a comma, and if `mm` follows neither of them. In `2x05x2.54mm`, the first `x` still shows a pin header, and the second one doesn't.
- **Packages without their zero:** if the program finds `805` in a footprint, it takes it for the package `0805`. It does the same for every package in the word list that begins with a zero, for example `207` for `0207`. But if the number belongs to an entry with several words, such as `do 201`, it stays as it is. This rule only holds for footprints. In a value, a number with three digits is an ordinary number and says nothing about the package.

**What it gets wrong:**

- An SMD resistor that is only described as '1/4 W' or 'metal film' is taken for THT.
- A known word can mean something else. A chip with the value 'LED driver' is taken for an LED when its footprint has no word that names a kind.
- A component whose name isn't in the word list stays open. If a board shows that it is THT, but not what it is, the answer can stay blank, even if it is only a pin header.

### Examples: `kind(footprint, value, reference, flat_pads, drilled_pads)`

| footprint | value | reference | flat_pads | drilled_pads | result |
|---|---|---|---|---|---|
| `805` | 10nF | C2 | | | other SMD |
| `207` | 10k | R6 | | | other THT |
| | 402 | R5 | | | other |
| `D_DO-35_SOD27` | 1N4148 | D1 | | | other THT |
| `Panasonic C` | 22u | C3 | | | other SMD |
| `LED_D3.0mm` | | D2 | | | panel hardware THT |
| `Thonkiconn_hole` | | J1 | | | panel hardware THT |
| `SolderPads_1x03` | | J2 | 3 | 0 | not a component |
| `PinHeader_2x02_Vertical_SMD` | | J3 | | | panel hardware SMD |
| `QFN-44_7x7mm_EP5.2x5.2mm` | | U2 | | | chip SMD |
| `7.2x2.5mm P5mm(TH)` | 47n | C7 | | | other THT |
| `Header_2x05x2.54mm` | | J6 | | | panel hardware THT |
| `Capacitor_THT:C_Rect_L7mm` | 100n | C4 | | | other THT |
| `DO-201AD` | 1N5400 | D3 | | | other THT |
| `SOT54` | BS170 | Q3 | | | transistor THT |
| `0.400" lead spacing` | 1K resistor | R4 | | | other THT |
| `R_Axial_P7.62mm` | 10k | R5 | | | other THT |
| | LED resistor | R6 | | | other |
| `CERDIP-14_W7.62mm` | TL074 | U4 | | | chip THT |
| `DIL-100-2X05` | POWER | P1 | | | panel hardware THT |

## Panel hardware that looks like something else

**Gap:** some footprints don't show that something is [panel hardware](spec-post-beta.md#what-kind-of-component-is-it), or they even name another kind.

**Pattern:** something is panel hardware if one of these is true, whatever the word list says about its names:

- **Pots and trimmers with a letter in their value:** its value is a resistance with the letter A, B or C before or after it, such as `B100K` or `10kA`. The letter says how the resistance changes when somebody turns the pot. `100mA` doesn't count, because it is a current.
- **Pots and trimmers with their pads:** its value is a resistance, such as `10k`, and it has three to five drilled pads and no flat ones. A resistor only has two. If the name of the footprint contains `array` or `network`, or if the letters of the reference are `RN`, it is a group of resistors instead.
- **Jacks, pots, switches and LEDs that are connected with wires:** the name of the footprint says that it is for wires, so it contains `wire pad`, `solder pad` or `solder wire`, in any spelling. It has at least two pads, or the document doesn't show them. And the letters of the reference are `RV`, `VR`, `POT` or `SW`, or the value contains the word `jack`, `pot`, `switch` or `LED`. Then the footprint stands for the component at the other end of the wires, and the builder needs it. It is THT, also if the pads are flat.
- **Displays and test sockets:** the footprint names the package of a THT chip, but the letters of the reference stand for panel hardware, such as `DISP` or `J`.

**What it gets wrong:**

- A display with a reference such as `U1` is taken for a chip.
- A group of resistors with three to five pads is taken for a pot if neither its name nor its reference says what it is.
- A jack that is connected with wires is missing if neither its value nor its letters say what it is. For example, `J1` can also be a connector for something else (seen in p340).
- If a maker draws a single pad for each wire, as in p276, the component at the other end is missing.

### Examples: `kind(footprint, value, reference, flat_pads, drilled_pads)`

| footprint | value | reference | flat_pads | drilled_pads | result |
|---|---|---|---|---|---|
| `308` | 10k | ATTEN | 0 | 5 | panel hardware THT |
| `RTRIM64W` | 100k | R9 | 0 | 3 | panel hardware THT |
| `SIP-3` | 20k | RV1 | 0 | 3 | panel hardware THT |
| `R_Array_SIP5` | 100k | R4 | 0 | 5 | other THT |
| `R_Axial_P7.62mm` | 100k | R5 | 0 | 2 | other THT |
| | B100K | R7 | | | panel hardware |
| `Fuse_1206` | 100mA | F1 | | | other SMD |
| `DIL12` | QDSP6064 | DISP1 | 0 | 12 | panel hardware THT |
| `DIP-20_Socket` | | J3 | 0 | 20 | panel hardware THT |
| `DIP-20_Socket` | | U3 | 0 | 20 | chip THT |
| `SolderWirePad_1x03` | Rotary_switch | SW24 | 0 | 3 | panel hardware THT |
| `Wire_Pad_1x03` | Tune | RV14 | | | panel hardware THT |
| `SolderWirePad_1x02` | Conn_01x02 | J3 | 0 | 2 | not a component |

## Sockets of chips

**Gap:** [a chip with a socket is THT](spec-post-beta.md#what-kind-of-component-is-it), but the word 'socket' also stands for jacks, for the counterparts of pin headers, and for a kind of screw. The program also has to notice whether a row means the chip or only its socket.

**Pattern:** a row names the socket of a chip if the value, the footprint or the description contains one of these, in any spelling:

- `ic socket`, `dip socket` or `dil socket`
- a number of pins and then `socket`, such as `14 pin socket`

A number may also stand between these words, as in `DIP-14 socket` or `28 pin DIL socket`, and `sockets` counts like `socket`. If the letters of the reference stand for panel hardware, such as `J`, the row means something else. `socket-socket` names a cable with a socket at each end, so it doesn't count either (seen in p758).

The row means **only the socket**, so its kind is `chip socket`, if one of these is true:

- The letters of the reference are `SK`, `SKT` or `SOCKET`.
- The value names the socket or its size and nothing else, such as `SOCKET`, `DIP14`, `8 pin` or `8-pin DIP socket`. A number with more than two digits, such as `4051`, is the name of a chip, and `IC` alone isn't enough.
- The value is empty, and the description names the socket. A value that only names sizes and a number of pins counts as empty here, such as `2.54mm, 14 pins`, `8 pin, 2.54mm pitch` or `IC Header, 2x7`, because it doesn't say what the component is.

In all other cases, the row means **the chip**, for example if the value is `TL074`. This is also the usual case on boards, because KiCad has footprints such as `DIP-14_W7.62mm_Socket` for chips with a socket.

Both are THT, unless the pads or a word that says it outright show something else.

**Which chip a socket belongs to:** many BOMs list the sockets in rows of their own and don't say how the chips are soldered. The number of pins then shows it (d, 2026-12-25). If a BOM lists at least as many sockets with 8 pins as chips with 8 pins, all of these chips are THT. The same holds for every other number of pins.

- **How many pins a socket has:** its value, footprint or description names exactly one of the numbers 6, 8, 14, 16, 18, 20, 22, 24, 28, 32 and 40.
- **How many pins a chip has:** its name is the value, or else the part number. If both are empty, the description counts (seen in p310). The program takes the number of pins from the THT chips on [the boards of all modules](spec-post-beta.md#what-can-other-modules-show). It only compares the first word of the name, up to its last digit. So `TL072CP` counts as `TL072`, and `SN74HC14N` as `SN74HC14`. If the boards show different numbers of pins for a name, it doesn't count. A name without letters has to have at least four digits.
- **Which chips count:** those of the BOM that are THT or still open. If a BOM lists five chips with 8 pins, but only two such sockets, all of them stay open. A chip whose number of pins nobody knows counts for every number, because the socket can be for this chip. A component of unknown kind counts as a chip here if the boards show how many pins it has.

**What it gets wrong:**

- Chips in the package PLCC are made for flat pads, but some makers put them into sockets. We haven't seen this in any module.
- Some makers use the socket of a chip for something else, for example as a connector between two boards (seen in p623).

### Examples: `kind_by_pads(footprint, value, reference, flat_pads, drilled_pads, description)`

| footprint | value | reference | flat_pads | drilled_pads | description | result |
|---|---|---|---|---|---|---|
| `TL074 Quad Opamp (and 14 pin ic socket)` | TL074 | U4 | | | | chip THT |
| `DIP-16_W7.62mm_Socket` | 4051 | U3 | 0 | 16 | | chip THT |
| | SOCKET | | | | 14 PIN MACHINE TOOLED IC SOCKET | chip socket THT |
| `DIL Socket` | 28 pin | IC2 | | | | chip socket THT |
| | Mono socket | J1 | | | | panel hardware |

### Examples: `chips_with_socket(chips, sockets)`

| chips | sockets | result | Remark |
|---|---|---|---|
| `1 TL072 with 8, 1 TL074 with 14` | `1 with 8, 1 with 14` | TL072, TL074 | |
| `1 CD4022 with 16, 1 TL072 with 8` | `3 with 8, 1 with 14` | TL072 | no socket fits the `CD4022` |
| `5 TL072 with 8` | `2 with 8` | | too few sockets |
| `1 TL072 with 8, 1 LM358 with 8` | `1 with 8` | | it can belong to either of them |
| `1 XYZ123` | `1 with 8` | | nobody knows how many pins this chip has |
| `1 TL072 with 8, 1 XYZ123` | `1 with 8` | | the socket can also be for the `XYZ123` |
| `1 SN74HC14 with 14, 1 SN74HC595 with 16` | `1 with 16` | SN74HC595 | both begin with `SN74`, but they are different chips |
| `1 TL072 with 8, 1 XYZ123` | `2 with 8` | TL072 | there are enough sockets for both |

## Flat pads that don't mean SMD

**Gap:** [two kinds of footprints](spec-post-beta.md#is-it-smd-or-tht) have flat pads, although the builder can solder a THT component there. The files don't say so directly.

**Pattern:**

- **Ordinary jacks and pots on flat pads:** if it is panel hardware and the name contains `no hole`, `no holes` or `pad mount`, it is THT.
- **Pots and encoders with drilled legs:** if the name contains `pot`, `potentiometer` or `encoder`, and at least three pads are drilled, it is THT. The flat pads then only hold the case (seen in p1086).
- **Panel hardware that is described as THT:** if its description says `through hole`, and neither its name nor its description says SMD outright, it is THT. For example, some makers put an ordinary pin header on flat pads (seen in p1128).
- **Footprints for both types:** if the name contains a word that says SMD outright and another one that says THT outright, it is `SMD or THT`. [These are the words](#words-in-names) that count. This doesn't hold for panel hardware, because makers call a pin header `PTH-2X5-SMD` even if it only has flat pads.

**What it gets wrong:**

- If neither the name nor the description says anything of the kind, the component is taken for SMD.

### Examples: `kind_by_pads(footprint, value, reference, flat_pads, drilled_pads, description)`

| footprint | value | reference | flat_pads | drilled_pads | description | result |
|---|---|---|---|---|---|---|
| `3.5MM-JACK-SWITCH-13MM-NOHOLES` | JACK | J1 | 8 | 0 | | panel hardware THT |
| `potentiometer_2hp_back_pad_mount` | POT | RV1 | 1 | 3 | | panel hardware THT |
| `R (hybrid SMD-THT)` | 100k | R36 | 2 | 0 | | other SMD or THT |
| `PTH-0.05-2X5-SHROUDED-SMD` | | J2 | 10 | 0 | | panel hardware SMD |
| `ALPS_POT_SQUAREHOLES` | 10k | POT1 | 4 | 3 | | panel hardware THT |
| `USB_Micro-B` | | J3 | 5 | 2 | | panel hardware SMD |
| `PinHeader_1x10_P2.54mm` | | J4 | 10 | 0 | Through hole angled pin header | panel hardware THT |

## Files and folders whose name says THT

**Gap:** some BOMs don't say anywhere that their components are THT, but [the name of the file or of a folder](spec-post-beta.md#is-it-smd-or-tht) does.

**Pattern:** if the name of the local repo, of a folder or of the file contains the word `tht` or `through hole`, every component is THT that the document itself leaves open. Names that say SMD don't count, because modules with SMD components usually also have THT components.

**What it gets wrong:**

- If such a file also names a few SMD components without saying so, the program takes them for THT.

## BOMs and schematics that only name THT components

**Gap:** if a BOM leaves some components open, the answer is blank. The reason should say if the module [is probably THT all the same](spec-post-beta.md#which-documents-does-the-program-use-for-the-answer), so that somebody can look for a proof. The BOM doesn't say this itself.

**Pattern:** the program first lets the documents complete each other. Then it looks at all BOMs of the module together, or at all schematics. The reason says 'probably THT' if the gerbers don't settle the answer, `THT` is still possible, and all four of these are true:

- They name at least ten THT components of the kind `other`. A component that is in two BOMs only counts once, so the program compares [the reference and the value](spec-post-beta.md#when-do-two-documents-name-the-same-component). For rows without a reference, it can't do that, so it only counts those of the BOM that has the most of them.
- They name no component that is SMD or `SMD or THT`, whatever its kind.
- They name at least one chip, chip socket or transistor. If they name none, they probably leave out what the factory has already soldered.
- Each of them names at least one component whose kind the program knows. Otherwise, one of them can list SMD components, and the program doesn't notice it. In p437 and p438, for example, a BOM with THT components stands beside a list of orders in which the program doesn't recognise a single component. The boards show that both modules are `both`.

THT chips aren't enough, because many makers combine DIP chips with SMD resistors. If one BOM names an SMD component, the pattern holds for none of the module's BOMs. The parts table doesn't change, because it only shows what the documents say.

Until 2026-12-26, the pattern led to the answer `THT` by itself. It is right in most cases, but it's no proof, and 'Blank beats plausible, always'.

**What it gets wrong:**

- If a BOM contains SMD components, but doesn't say so for any of them, the reason is wrong. We hid the boards of all modules to test this: the pattern was right in 107 cases and wrong in 4, in p31, p510, p648 and p884.
- If a module has several boards, and we only have the BOM of the THT board, the reason is wrong too (would happen in p510 if its boards were missing).

### Examples: `rest_is_tht(components)`

| components | result | Remark |
|---|---|---|
| `53 other THT, 7 other, 1 chip` | yes | |
| `53 other THT, 7 other` | | no chip and no transistor, so the BOM is probably incomplete |
| `9 other THT, 3 other` | | too few to be sure |
| `53 other THT, 7 other, 1 panel hardware SMD` | | the maker also uses SMD components |
| `4 chip THT, 20 other` | | the resistors can be SMD |
| `53 other THT, 7 other, 1 chip / 20 unknown` | | the program recognises nothing in the second BOM |
| `8 other THT, 1 chip / 5 other THT, 2 other` | yes | together, they name enough THT components |

` / ` separates two BOMs. In these examples, no component is in both of them.

## Words in descriptions

**Gap:** the program may use [the description](spec-post-beta.md#what-kind-of-component-is-it) if the footprint and the value say nothing about the kind. But it only compares words, and many words in descriptions mean something else. For example, KiCad describes SMD capacitors with the words 'square end terminal', and Eagle describes a resistor as 'Resistor, US symbol'.

**Pattern:** the program only uses a description if the document doesn't show the pads of the component.

**The kind:** the program only looks for it if neither the footprint nor the value contains a word from `component-words.tsv`. Of all words in the description that name a kind, the one nearest to the top of the word list counts. What follows from it depends on the kind:

- **`panel hardware` and `accessory`** count, unless the letters of the reference stand for a chip or a transistor. Otherwise, a chip that is described as 'quad analog switch' would be taken for a switch. Only accessories and words with `header` count there too, because no chip is described like this.
- **`other`** only counts if the letters of the reference say nothing about the kind.
- **All other kinds** don't count.

**Whether it is SMD or THT:** the program only looks for it if neither the footprint nor the value shows it.

- **For panel hardware,** a word that [says it outright](#words-in-names) decides, such as `SMT` or `through hole`. If there is none, the program uses the first word for panel hardware that says SMD or THT in the word list. For example, `connector` says neither, but in 'IDC 16-pin connector', the word `IDC` says THT.
- **For everything else,** all words in the description that say SMD or THT have to say the same. Packages count too, such as `SOD-123`. 'DIP-14/SOIC-14' says nothing, because it names both.

**What it gets wrong:**

- If only the description says that something is a chip, for example 'Op Amp', the program doesn't know the kind.
- The program reads [the maker's notes](spec-post-beta.md#is-it-smd-or-tht) in the same way, but they can also mean something else. In p808 and p820, for example, notes such as 'SIL HEADER ON PCB - No Component' make a row THT, although nothing has to be soldered there.
- If a description only names one of several packages in which a chip is sold, and the maker uses another one, the program takes the wrong one.

### Examples: `kind_from_description(description, footprint, value, reference)`

| description | footprint | value | reference | result |
|---|---|---|---|---|
| `10k linear pot, 15mm shaft` | | | R1 | panel hardware THT |
| `Vertical jack connector` | | | J1 | panel hardware THT |
| `Switch, 6mm, SMT` | | | SW1 | panel hardware SMD |
| `2x4 2.54mm male pinheader` | | | U3 | panel hardware THT |
| `Quad analog switch, DIP-14/SOIC-14` | | CD4066 | U1 | chip |
| `Aluminium Knobs` | | | | accessory |
| `Capacitor Ceramic` | | 100n | | other |
| `Resistor 1/4W` | | 10k | | other THT |
| `Fast switching diode, SOD-323` | | 1N4148WS | D1 | other SMD |
| `Resistor, US symbol` | | 10k | R2 | other |
| `LED current limiting resistor` | | 1k | R3 | other |
| `Trimm resistor` | | 10k | R4 | panel hardware |
| `Capacitor SMD 0805, square end terminal` | `C_0805` | 100n | C1 | other SMD |

## Words in links

**Gap:** the address of a link can [say something about a component](spec-post-beta.md#how-does-the-program-read-boms-and-placement-files), but its words don't stand there as in a sentence.

**Pattern:** the program takes everything after the name of the website. The characters `/`, `_`, `-`, `+`, `%`, `=`, `&`, `?` and `.` separate the words. It adds the words to the description of the component when it reads the document, so the saved components and the parts table contain them. [The rules for descriptions](#words-in-descriptions) hold for them too. If a row contains nothing except numbers and a link, the program doesn't use the link. Otherwise, a row that only contains a price would count as a component.

**What it gets wrong:** if a link leads to another version of the product, its words can be wrong. In most cases, the value or the footprint counts before that.

## Full part numbers

**Gap:** only [a full part number](spec-post-beta.md#what-can-other-modules-show) stands for exactly one product, but it doesn't look different from a short one.

**Pattern:** a number in the field `part_number` counts as full if it has at least six characters and contains both a letter and a digit. Spaces and capital letters make no difference. The fields `lcsc`, `mouser`, `digikey` and `tayda` always contain full numbers.

**What it gets wrong:** `1N4148` and `TL074CN` both count as full, but the first one is sold in several packages. If the boards of several makers show different packages, the field stays blank. But if only one board shows the product, the program takes its package.

## Numbers that don't fit the value

**Gap:** the program only fills in something from other modules if [the number fits the component's value](spec-post-beta.md#what-can-other-modules-show). But makers write the same value in different ways, and some of the other makers can be wrong too.

**Pattern:**

- **What counts as a value:** the number at the beginning with its prefix or unit, such as `4.7k` in `4.7k_0603` or `100n` in `100nF X7R`. The program compares it as in [the spelling of values](#spelling-of-values-and-references), so `4.7k_0603` is the same as `4700`. A number without a prefix or a unit only counts for a resistor, because `0.1` can mean 0.1 µF for a capacitor.
- **Which value belongs to a number:** the one that most of the other makers give for it. The component's own maker doesn't count. If two values have equally many makers, both are right.
- **If there is nothing to compare,** for example because the value is a name such as `TL072`, the number counts as fitting.

**What it gets wrong:** if only one other maker has the number, and this maker is wrong, the program fills in nothing, although the number is right.

### Examples: `number_fits(value, reference, others)`

| value | reference | others | result | Remark |
|---|---|---|---|---|
| `4.7k_0603` | R1 | 4700, 4k7 | yes | |
| `10u` | C10 | 100k, 100k | | seen in p376 |
| `1k6` | R15 | 1.5k | | seen in p369 |
| `100k` | R3 | 100k, 100k, 47k | yes | one maker is wrong |
| `10k` | R3 | 10k, 12k | yes | equally many makers |
| `0.1` | C1 | 100n | yes | can't be compared |
| `TL072` | U1 | TL072CDR | yes | can't be compared |

In `others`, there is one value for each of the other makers.

## Names of footprints on other boards

**Gap:** [boards show what the name of a footprint means](spec-post-beta.md#what-can-other-modules-show), but two makers can use the same name for different things.

**Pattern:** a name shows whether a component is SMD or THT if all of these are true:

- It contains a digit, because names such as `CAP` or `R` stand for anything.
- Boards or iBOMs of at least two makers have it. A maker is the owner of the local repo.
- The pads agree on all of these boards: they always have a flat pad, or never. Panel hardware, accessories and things that aren't components don't count.

The name of the library doesn't belong to the name of the footprint. Capital letters don't matter, and neither do punctuation marks, except for the dot. The program only uses this if a document doesn't show the pads, and not for panel hardware. If a chip or a transistor is THT because of this alone, [its kind becomes `other`](spec-post-beta.md#what-kind-of-component-is-it).

**What it gets wrong:** if two makers use a name for an SMD component, and a third one uses it for a THT component but only publishes a BOM, the program takes the third one for SMD. In our trial, this never happened: 187 more components were right and none was wrong.

### Examples: `learned(name, boards)`

| name | boards | result | Remark |
|---|---|---|---|
| `CP_Elec_6.3x7.7` | `anna: CP_Elec_6.3x7.7 SMD, ben: cp-elec-6.3x7.7 SMD` | SMD | only the spelling differs |
| `CP_Elec_6.3x7.7` | `anna: CP_Elec_6.3x7.7 SMD` | | only one maker |
| `C025-025X050` | `anna: C025-025X050 THT, ben: C025-025X050 THT, carl: C025-025X050 SMD` | | the boards contradict each other |
| `CAP` | `anna: CAP THT, ben: CAP THT` | | no digit |

Each entry in the column `boards` contains a maker, a footprint on a board of this maker, and what its pads show.

## Package names of Proteus

**Gap:** the program recognises packages by [words in the footprint](spec-post-beta.md#how-does-the-program-find-a-word-in-a-name), but the program Proteus has names of its own, in which a number shows the distance between the legs. For example, `RES40` is a resistor with 0.4 inches between its holes.

**Pattern:** if the whole footprint is `RES`, `CAP` or `DIODE` with a two-digit number that ends in 0, or `ELEC-RAD` with a number, the component is THT. The kind is `other`, unless something else shows it. This only holds for footprints, and only for the whole name, because `CAP 10uF` in a value says nothing.

The remarks of a maker who uses these names confirm this: 'Polypropylene Film (5mm Lead Spacing)' stands beside `CAP20`, and '2.5mm Lead Spacing' beside `CAP10`.

**What it gets wrong:** `CAP-10N` stays open, because its number is no distance (seen in p805). We have only seen all of these names from one maker.

### Examples: `kind(footprint, value, reference, flat_pads, drilled_pads)`

| footprint | value | reference | flat_pads | drilled_pads | result |
|---|---|---|---|---|---|
| `RES40` | 100K | R1 | | | other THT |
| `CAP10` | 100pF | C1 | | | other THT |
| `ELEC-RAD13` | 10uF | C4 | | | other THT |
| | CAP 10uF | C5 | | | other |

## Names of libraries in footprints

**Gap:** the program only uses [the name of the library in a footprint](spec-post-beta.md#how-does-the-program-find-a-word-in-a-name) if it says SMD or THT outright. It has to know which part of the footprint that is, and which words count.

**Pattern:**

- **What the name of the library is:** everything before the first colon, as in KiCad. In `Resistor_SMD:R_0805`, this is `Resistor_SMD`.
- **Which words count:** only `smd`, `smt` and `tht`. If the name contains both SMD and THT, it says nothing.
- **What counts more:** first a word in the rest of the footprint that says SMD or THT outright, then the name of the library, and then all other words.

**What it gets wrong:** if another program writes the library in another way, its name counts as a part of the footprint, and a word in it can mislead.

## BOMs that name only a few components

**Gap:** the program makes a BOM if [the maker's isn't usable](spec-post-beta.md#generated-bom). It has to notice if a maker's BOM names too few components.

**Pattern:** the program compares all BOMs and iBOMs of the module together with its boards, or with its schematics if it has no board. They are usable if they name at least half of the components there. A component counts as named if its reference is in one of the BOMs. For rows without a reference, the quantity counts. If the quantity [isn't known](spec-post-beta.md#how-many-components-does-a-row-of-a-bom-stand-for), the row doesn't count, because a list of what somebody has ordered doesn't replace a BOM. Things of the kinds `accessory`, `chip socket` and `not a component` don't count on either side.

**What it gets wrong:**

- A BOM with only the THT components, or only the SMD components, counts as usable if these are more than half of all components (seen in p758 and p1244).
- If the maker's BOM names most of the components, but leaves out one of several boards, the module gets no BOM for this board (seen in p369).

### Examples: `usable(maker, boards)`

| maker | boards | result | Remark |
|---|---|---|---|
| `R1-R10` | `R1-R20` | yes | |
| `R1-R9` | `R1-R20` | | |
| `C1-C20` | `R1-R20` | | other references |
| `12 without a reference` | `R1-R20` | yes | the quantities count |
| `6 without a reference, R1-R4` | `R1-R20` | yes | |
| `12 without a reference or a known quantity` | `R1-R20` | | only a list of what somebody has ordered |

## Boards and their placement files

**Gap:** a placement file belongs to [the board whose components it names](spec-post-beta.md#which-board-does-a-placement-file-belong-to). But a file and its board are rarely exactly the same, for example because the maker has changed the board since then. Nobody knows yet how much has to be the same.

**Pattern:** a placement file belongs to the board that has the most of its components, if that is more than half of them. Otherwise, the placement file of a board that we don't have would end up with another board.

**The side of a component:** makers write it in different ways, such as `top`, `Top`, `T`, `bottom` or `B`. The program only looks at the first letter: `T` and `F` stand for the front, and `B` stands for the back. If a file writes something else or nothing, its side isn't known, and it [can't contradict the board](spec-post-beta.md#what-if-the-documents-contradict-each-other).

**What it gets wrong:**

- When a module has two similar boards, a placement file can be given to the wrong one.
- When a board has changed a lot since its placement file was made, the file belongs to none.

# Step 4: Work out the results

## Gerbers for every board

**Gap:** gerbers only show that everything is THT if they [cover all boards of the module](spec-post-beta.md#when-do-gerbers-show-that-everything-is-tht). But nothing says how many boards a module has.

**Pattern:** the program compares two numbers. The first is the number of the module's gerbers that show holes for components. The second is the number of documents whose components [count](spec-post-beta.md#which-components-count) for the answer. If the first number is at least as high as the second, the gerbers cover all boards. For example, if two BOMs count, there have to be two such gerbers.

**What it gets wrong:**

- One BOM can describe two boards. If only one of them has gerbers, the answer can be wrongly `THT`.
- If a maker publishes the same gerbers twice, for example in a folder and in an archive (seen in p460), they count as two boards.
- If a module has more BOMs than boards, for example another one for the whole module, the answer stays blank, although the gerbers cover all boards (seen in p15).
- A board can be called 'panel', although it carries components. Then its gerbers are left out [as those of a front panel](#solder-stencils-and-front-panels). In p207, the answer stays blank because of that, although the gerbers of both boards show no flat pads.
- The gerbers can belong to another version of the board. In p31, the folder of an SMD board contains the gerbers of a THT version. The answer is right there, because the board file decides. With only a BOM, it could be wrongly `THT`.

## General names

**Gap:** for the grade, the program has to know [whether another document means the same component as the board](spec-post-beta.md#when-is-a-position-known), but the two often call the same component by different names. The same reference isn't enough, because a BOM can belong to another version of the board.

**Pattern:** another document means the same component as the board, although the values differ, if all of these are true:

- The reference is the same, and so is the name of the footprint. The library, capital letters and punctuation marks don't matter.
- One of the two values contains the other, or one of them is blank or has no digit, such as `Schottky`. Capital letters don't matter. `LM3930` doesn't contain `LM393`, because another digit follows.
- The values aren't both amounts, such as `47R` and `100R`. If one of them is an amount and the other isn't, such as `220pF` and `220pF NP0`, the other has to begin with it.
- The other document isn't a board, because the `U1` of another board is another component.

This only holds for the grade. Everywhere else, [two values have to be the same](#spelling-of-values-and-references).

**What it gets wrong:** a general name can contradict the exact one. In p188, the board says `D_Schottky`, and the BOM says `1N4148`, which isn't a Schottky diode. The number counts, and nothing is recorded as a contradiction, although one of the two must be wrong.

### Examples: `same_part(first, second)`

| first | second | result | Remark |
|---|---|---|---|
| `U1 TL072 SOIC-8` | `U1 TL072CDT SOIC-8` | yes | |
| `D1 D D_SOD-123` | `D1 1N5819 D_SOD-123` | yes | the board only says that it is a diode |
| `D1 - D_SOD-123` | `D1 1N5819 D_SOD-123` | yes | the board has no value |
| `U1 4001 SOIC-14` | `U1 CD4001 SOIC-14` | yes | |
| `U1 W25Q32FVSS SOIC-8` | `U1 GD25Q64CSIGR SOIC-8` | | two different chips |
| `R1 47R R_0805` | `R1 100R R_0805` | | two amounts |
| `C1 220pF C_0603` | `C1 220pF NP0 C_0603` | yes | |
| `C1 5n1F C0805` | `C1 4n7F or 5n1F C0805` | | the number can belong to the other capacitor (seen in p120) |
| `U1 LM393 SOIC-8` | `U1 LM3930 SOIC-8` | | two different chips |
| `U1 TL072 SOIC-8` | `U1 TL072CDT TSSOP-8` | | another package |

Each entry contains the reference, the value and the footprint. `-` means that there is no value.

## Values that say which product it is

**Gap:** without a board or a placement file, the grade needs to know [whether a BOM, an iBOM or a schematic says which product a component is](spec-post-beta.md#what-if-there-is-no-placement-file-either). Many documents only have a general name in this place, such as `Schottky` or `INDUCTOR`.

**Pattern:** the document says which product it is if the component has a part number or an order number, or if one of these is true:

- The value contains a digit, such as `10k`, `TL072` or `IDC_10`.
- The description contains a digit after sizes of packages, percentages and measures with a unit are taken out. The units are those of length, power, voltage and current, and pins, positions, ways and poles. Makers such as Mutable Instruments leave the value blank and write `1N5819HW diode` or `V2164 Quad VCA` into the description.

**What it gets wrong:** some digits don't say which product it is, such as `2-pin header` as a value, or `dual 16-bit` as a description. And some products have a name without a digit, such as `Ferrite bead`. They then need a number.

### Examples: `says_which(value, description)`

| value | description | result | Remark |
|---|---|---|---|
| `10k` | | yes | |
| `TL072` | | yes | |
| `Schottky` | | | a general name |
| | `V2164 Quad VCA` | yes | as in p705 |
| | `220K 1%` | yes | as in p377 |
| | `0.1uF 0805 SMD ceramic` | yes | as in p404 |
| | `LED holder 10mm` | | only a length |
| | `Ferrite bead 0805` | | only a size |

## Placeholders for references

**Gap:** a component that only has a placeholder [counts as a component without a reference](spec-post-beta.md#assembly-grade). The program has to recognise placeholders.

**Pattern:** a reference is a placeholder if it contains `*` or `?`, such as `REF**` or `R?`.

**What it gets wrong:** other placeholders count as references. If several components have the same one, the grade is still right, because it is the same for components with equal references.
