# The assembly grade after the beta

**Status (28 December 2026):** these rules are for the version that comes after the beta. d, 2026-12-28: 'We've finished the beta, so new changes should go in the next version that comes after alpha and beta.' So [spec-beta.md](spec-beta.md) and [crutch-beta.md](crutch-beta.md) don't change.

**This page is only about the assembly grade,** and what it needs. It isn't the specification of the next version, and other plans for that version don't belong here. Everything that this page doesn't mention stays as in the beta, and the words mean the same as there.

| What changes | What it replaces |
|---|---|
| [Assembly grade](#assembly-grade) | [the section with this name](spec-beta.md#assembly-grade), except for the grade of the whole module and the examples `grade_from_placement`, which stay |
| [Solder jumpers](#solder-jumpers) aren't components | adds to [the kinds of components](spec-beta.md#what-kind-of-component-is-it) |
| [Patterns](#patterns) | add to those in [crutch-beta.md](crutch-beta.md) |

## Assembly grade

A factory that solders SMD components by machine needs to know two things about each of them: where it sits on the board, and which part it is. The assembly grade says how much of this is in the maker's documents.

The program gives each board that it uses a grade of its own (d, 2026-12-24), because a factory order is made for a board and not for a module. For this, it uses what all documents of the module say. The BOM, the board and the placement file can 'contain different bits of information that together form the most comprehensive picture. We should use all of them' (d, 2026-12-28). So the program first brings together what each document says about each SMD component, then it records where they contradict each other, and only then it works out the grade.

### Which components does the grade count?

It counts all SMD components that are on the board and that the factory has to place. The number of SMD components in `grades.tsv` is always the number that the grade is about.

- **What the program leaves out:** everything of the kinds `accessory` and `not a component`, and everything that the board marks as `not fitted`, `not in BOM` or `not in placement file`.
- **Components that are `SMD or THT`** only count if the board also has other SMD components for the factory. Otherwise, the builder can use THT parts for all of them, as in the THT/SMD answer, and the grade is `no-smd` (proposal).
- **If the placement file doesn't name a component of the board,** the component counts all the same. The maker can have left it out on purpose, the file can belong to an older version of the board, or the design file contains several circuit boards and the placement file is only for one of them (seen in p188, p189, p191, p192 and p193). The program can't tell which of these is true.
- **If the placement file names a component that the board doesn't have,** it doesn't count, because the factory can't solder something for which the board has no pads. In most cases, the file then belongs to another version of the board (seen in p1237). If nothing shows what kind of component it is, the program doesn't record it, because it can be a heading or a row that isn't a component (seen in p503 and p1225).
- It doesn't matter whether the components are on the front or the back of the board (d, 2026-09-28).

### What does the factory need to know about each component?

It needs the position and the number of each component. Both can come from another document, but only if this document means the same component as the board. For the grade, that is the case if all of these are true:

- **The reference and the value** are the same, as [everywhere in the program](spec-beta.md#when-do-two-documents-name-the-same-component). It is also enough if one of the two values is only a more general name for the other. Makers often write the exact type into the BOM and only a general name on the board, such as `TL072CDT` and `TL072`, or `1N4148` and `D`. [This pattern](crutch-beta.md#general-names-of-parts) says when this holds.
- **The document doesn't name [another package](#sizes-of-packages).** Otherwise, it means another part.

**Its position.** The board has the position of every component, so a placement file can be made from it. But in three cases, this file can leave out the component, or nobody can tell which component it means. Then the position isn't certain:

- `no reference`: the component has none, or only [a placeholder](crutch-beta.md#placeholders-for-references).
- `same reference twice`: another one of these components has the same reference.
- `not marked as SMD`: it is a KiCad board, and the field `mounting` doesn't say `SMD` for this component. KiCad can then leave it out.

A placement file of the maker can fill this gap, but only if it belongs to this board and names the same component on the same side. If several components have the same reference and value, one file has to name them as often as the board. Otherwise, the position stays uncertain. The program works this out for each component by itself. So one placement file can fill the gap for some components, and leave it open for others.

**Its number.** This is a part number or an order number.

- It can come from any document that the program uses for the module: the board itself, a schematic, a BOM, an iBOM, or a placement file that belongs to this board (d, 2026-12-24).
- If two documents give different numbers, that doesn't change the grade, because one number is enough. The program saves both.
- It doesn't matter which manufacturer or shop a number comes from (d, 2026-09-28).

### How does the program work out the grade?

| What the program finds | Grade |
|---|---|
| The board has no SMD components that a factory has to place | `no-smd` |
| A placement file made from the board can leave out at least one component, or nobody can tell which component it means, and no placement file of the maker fills this gap | `needs-cleanup` |
| All positions are certain, but at least one component has no number | `cpl-ready` |
| All positions are certain, and every component has a number | `parts-identified` |

**What is missing:** for each component that keeps the grade from being higher, the program saves what is missing, and its contradictions if it has any, such as `R2: no number · not in the placement file`. If several of them have the same reference, the list says how many, such as `R1 (2x)`. The list also names the missing numbers if the grade is `needs-cleanup`. It shows what the maker would have to add, and whether the grade depends on contradictions. For example, p191 gets `cpl-ready`, because 14 components have no number, and its placement files name none of these 14.

If a board is missing or unreadable, it has no grade, and this reason stands in its place. The other boards of the module keep their grades.

### What if the documents contradict each other?

The program can't tell which document is right. So it saves what each of them says, with its source, and doesn't choose. d said about this: 'if the program can't tell, the confusion/ambiguity should be recorded' (2026-12-28). There are six kinds of contradictions:

| Contradiction | Example | What it means for the grade |
|---|---|---|
| `not in the placement file`: the board has the component, but none of the board's placement files names its reference | 14 of 68 SMD components in p191 | It counts |
| `not on the board`: a placement file names a component that the board doesn't have, or a BOM or an iBOM names an SMD component that no board of the module has | `C9` in p453 | It doesn't count |
| `another value`: a document names the same reference with another value, and neither value is only a more general name for the other | four resistors in p447 are `1R` on the board and `10R` in the placement file | It counts. The document gives it neither a position nor a number |
| `another package`: a document names the same reference and value, but a package of [another size](#sizes-of-packages) | `R45` in p284 is `0603` on the board and `0402` in the BOM | It counts. The document gives it neither a position nor a number |
| `another side`: a placement file has the component on the other side of the board | `C4` and `U3` in p191 | It counts. The file gives it no position |
| `another mark`: a document names a component although the mark on the board says that it isn't there, or another document marks a component that the board doesn't mark | `R26` in p376 is `not fitted` on the board, but the placement file names it. `C2` in p189 is only marked in a BOM | The mark on the board decides whether it counts |

- **Components that are never called `not in the placement file`:** those without a reference, because the program can't look for them there, and those with a mark on the board, because the mark already says why they are missing.
- **Placement files:** if several belong to the board, the program compares each of them with it. A component is only `not in the placement file` if none of them names it, because one file can be for the front and another one for the back.
- **BOMs, iBOMs and schematics:** they can cover several boards, and each board can have its own `R1`. So another value or another package is only a contradiction if no other board of the module has this component. If such a document doesn't name a component at all, the program doesn't call that a contradiction, because many BOMs only list a part of the components.
- **Components that only a BOM or an iBOM names:** if an SMD component has a reference there that no board of the module has, the document is probably for another version of the board, or for another board (in p888, this concerns 92 components). The program records the component, but this doesn't change the grade. Everything else that only a BOM names isn't a contradiction, because BOMs also list things such as knobs. The program records nothing if a board of the module is missing or unreadable, or if the BOM belongs to several modules with different hardware (as in p429), because the component can then be on one of these boards. For schematics, [the generated BOMs](spec-beta.md#generated-bom) warn about such components.
- **Marks:** the mark on the board counts even if a placement file names the component, because a placement file only says where it is. `not fitted` contradicts a placement file that names the component, and a BOM or an iBOM that lists it without a mark. `not in BOM` only contradicts a BOM or an iBOM, and `not in placement file` only a placement file. If only another document has a mark, the component counts, because this document can belong to another version of the board.

**The lower grade counts** (proposal). If the components with a contradiction count, the grade can only become lower and never higher. So the program doesn't promise more than all documents together show. [The list of what is missing](#how-does-the-program-work-out-the-grade) shows whether the grade depends on them.

### Examples: `board_grade(board, placement_file, with_number)`

| board | placement_file | with_number | result | missing | Remark |
|---|---|---|---|---|---|
| `R1 10k, R2 10k` | | `R1 10k, R2 10k` | parts-identified | | a placement file can be made from the board |
| `R1 10k, R2 10k` | | `R1 10k` | cpl-ready | R2: no number | |
| `R1 10k, R2 10k` | `R1 10k` | `R1 10k` | cpl-ready | R2: no number · not in the placement file | as in p191 |
| `R1 10k, R2 10k` | `R1 10k` | `R1 10k, R2 10k` | parts-identified | | the contradiction doesn't matter for the grade |
| `R1 10k, R2 10k, R3 10k` | `R1 10k` | `R1 10k` | cpl-ready | R2, R3: no number · not in the placement file | |
| `R1 10k, Q1 J112 not marked as SMD` | | `R1 10k, Q1 J112` | needs-cleanup | Q1: not marked as SMD | |
| `R1 10k, Q1 J112 not marked as SMD` | `R1 10k, Q1 J112` | `R1 10k, Q1 J112` | parts-identified | | the placement file has the position |
| `R1 10k, Q1 J112 not marked as SMD` | `R1 10k` | `R1 10k, Q1 J112` | needs-cleanup | Q1: not marked as SMD · not in the placement file | |
| `R1 10k, R2 10k, Q1 J112 not marked as SMD` | `R1 10k` | `R1 10k, Q1 J112` | needs-cleanup | Q1: not marked as SMD · not in the placement file; R2: no number · not in the placement file | as in p363 |
| `R1 10k, Q1 J112 not marked as SMD` | `R1 10k, Q1 BC847` | `R1 10k, Q1 J112` | needs-cleanup | Q1: not marked as SMD · another value | the position belongs to another part |
| `R1 10k, Q1 J112 not marked as SMD` | `R1 10k, Q1 J112 back` | `R1 10k, Q1 J112` | needs-cleanup | Q1: not marked as SMD · another side | |
| `R1 10k, R1 10k` | | `R1 10k` | needs-cleanup | R1 (2x): same reference twice | |
| `R1 10k, R1 10k` | `R1 10k, R1 10k` | `R1 10k` | parts-identified | | |
| `R1 10k, R1 10k` | `R1 10k / R1 10k` | `R1 10k` | needs-cleanup | R1 (2x): same reference twice | two placement files, and each names only one |
| `R1 10k, R3 1R` | `R1 10k, R3 10R` | `R1 10k, R3 1R` | parts-identified | | another value, as in p447, but it doesn't matter for the grade |
| `R1 10k, R4 4.8k` | | `R1 10k, R4 2.4k` | cpl-ready | R4: no number · another value | the number belongs to another part (seen in p71) |
| `R1 10k, R4 1k 0603` | | `R1 10k, R4 1k 0402` | cpl-ready | R4: no number · another package | as `R45` in p284 |
| `R1 10k` | `R1 10k, C9 300pF` | `R1 10k` | parts-identified | | `C9` isn't on the board |
| `R1 10k, R26 400k not fitted` | `R1 10k, R26 400k` | `R1 10k` | parts-identified | | the mark on the board counts |
| `R1 10k not fitted` | `R1 10k` | | no-smd | | |

All components are SMD components on the front of a KiCad board, unless they say something else. `with_number` is a BOM with a number for each of its components. ` / ` separates two placement files.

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

If there is a placement file, the module gets one grade from the placement files, because a factory can work with them. The program then looks at the components that they name, and takes from the other documents which of them are SMD and which have a number.

- **Components of which nobody knows whether they are SMD:** often, no document says how a component is soldered. Unless it is panel hardware, it then needs a number for the grade `parts-identified`, just like an SMD component, because it could be one. But `grades.tsv` counts it separately as unclear, and not as SMD.
- **The same reference in two placement files:** these are two components, because each file belongs to another board or to another side of it.
- **SMD components that only a BOM or a schematic names** don't count, because nothing shows that they are on the same board (seen in p218). The program records them as `not in the placement file`, although there is no board to compare with, but it doesn't list them under what is missing.
- **If the program doesn't know of any component that it is SMD,** there is no grade, unless all of them are THT, which leads to `no-smd`. The reason is then that nothing says whether the components are SMD.

If a module has neither a readable board with components nor a placement file, there is nothing to grade. The reason is then `not available`, or that the board is missing or unreadable.

### What is in `factory-parts.tsv` and `grades.tsv`?

**`factory-parts.tsv` shows what the grade is made from.** It has the components that the grade counts, and also those that it doesn't count because of a contradiction. Components of a board that are equal in everything except their references share one line. Each line contains:

- the module, the board, the references and their number, and what the board says: value, footprint, side and marks. If the component isn't on a board, the line has what the other document says
- whether the component counts for the grade
- where its position comes from: the board, or the path of a placement file. If the position isn't certain, the reason stands here: `no reference`, `same reference twice` or `not marked as SMD`
- every part number and order number that counts for it, each with the document that names it
- every contradiction, with the document and what it says, such as `another value: 10R [pos.csv]`

`factory-parts.tsv` stays on this computer, like `parts-table.tsv`. The website only uses `grades.tsv`. The program makes both from the same lines, so they can't disagree.

**`grades.tsv` has one line for each board,** and one for each module without a board that the program can read. It contains:

- the name of the board, the grade or the reason why there is none, and whether the board is new
- the number of SMD components, the number of components that are unclear, and how many of them have a number and from which shop
- the placement files that belong to the board
- `contradictions`: the contradictions between the board and its placement files, with the references of the components and what each file says
- `lacking`: [what is missing](#how-does-the-program-work-out-the-grade) for a better grade. The field `missing` has the missing files, as in all other results

The contradictions with BOMs, iBOMs and schematics are only in `factory-parts.tsv`, unless they concern a component in the list of what is missing. There are so many of them that nobody would read them in `grades.tsv`.

## Solder jumpers

A solder jumper connects several points of the circuit, but it only consists of bare pads that somebody can connect with solder. Nobody has to buy or place it. So it is `not a component`, although a real component otherwise is something that connects at least two points.

## Patterns

They have the same form as those in [crutch-beta.md](crutch-beta.md), and what they get wrong stands with them.

### How the program recognises solder jumpers

**Pattern:** the name of the footprint contains the word `jumper`, and it has only flat pads, such as `JUMPER-3` (seen in p273). A pin header for a jumper has drilled pads.

**What it gets wrong:**

- Solder jumpers whose footprint has another name, such as `SJ_2S-NO`, still count as components if they have two or more pads and the word list doesn't have their name.
- An SMD pin header whose footprint is called `jumper` would be left out. We haven't seen this in any module.

### Examples: `kind(footprint, value, reference, flat_pads, drilled_pads)`

| footprint | value | reference | flat_pads | drilled_pads | result | Remark |
|---|---|---|---|---|---|---|
| JUMPER-3 | JUMPER-3 | JP1 | 3 | 0 | not a component | a solder jumper |
| `PAD-JUMPER-2-NC_BY_TRACE_NO_SILK` | | A->B | 2 | 0 | not a component | |
| `parts:Jumper_1x02` | | JP2 | 0 | 2 | panel hardware THT | a pin header |

### More spellings that count as the same value

These add to [the spelling of values and references](crutch-beta.md#spelling-of-values-and-references):

- **Underscores:** they count as spaces, because KiCad writes `_` instead of a space into its placement files (seen in p392). So `Fuse 2A` is the same as `Fuse_2A`.
- **Commas between two digits:** they count as a decimal point, also in the middle of a name (seen in p949). So `LM4040AIM3-5,0` is the same as `LM4040AIM3-5.0`.
- **Symbols that were saved in the wrong encoding:** if a maker opens a UTF-8 file as Windows-1252 and saves it again, `µ` turns into `Âµ` (seen in p681). If the value can be written in Windows-1252, and the bytes are valid UTF-8, the program compares the text that these bytes stand for. It does this before it ignores capitals, because `Â` would otherwise turn into `â`. The parts table keeps what the maker wrote.

**What it gets wrong:**

- `TL084` and `TL084D` count as two values. If a document names no footprint, the [grade](#what-if-the-documents-contradict-each-other) records this as a contradiction, although it can be the same chip (seen in p780).
- `1,000` counts as `1`, and `4,700p` as `4.7p`, because a comma always counts as a decimal point. The BOM of p361 has `4,700p` for the 4.7n on the board. It names no reference there, so it does no harm.

### Examples: `same_value(first, second)`

| first | second | result |
|---|---|---|
| Fuse 2A | Fuse_2A | yes |
| `LM4040AIM3-5.0/NOPB` | `LM4040AIM3-5,0/NOPB` | yes |
| 10µF | 10ÂµF | yes |

### Sizes of packages

**Gap:** a number doesn't count for a component if the other document names [another package](#what-if-the-documents-contradict-each-other). But makers write the names of packages in very different ways. For example, `SO-8` and `SOIC-8` are the same package.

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

### The side of a component

Makers write it in different ways, such as `top`, `Top`, `T`, `bottom` or `B`. The program only looks at the first letter: `T` and `F` stand for the front, and `B` stands for the back. If a file writes something else or nothing, its side isn't known, and it [can't contradict the board](#what-if-the-documents-contradict-each-other).

### General names count for more than the number

[The pattern for general names](crutch-beta.md#general-names-of-parts) stays the same. In the beta, it only says whether a number counts. Now it also says whether a placement file gives the position, and whether another value is a contradiction. In p188, for example, the board says `D_Schottky` and the BOM says `1N4148`, which isn't a Schottky diode. Nothing is recorded as a contradiction there, although one of the two must be wrong.
