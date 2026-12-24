# Shared rules

What more than one step uses.

# Comparing names

Names of files, folders, footprints and columns are compared with word lists.

## Cut a name into pieces

**Code:** `words.pieces`

A name is cut into pieces at every character that is neither a letter nor a digit, between letters and digits, and where a small letter is followed by a capital. Capitals and small letters are then the same.

### Examples: `words.pieces(name)` (invented)

| name | result |
|---|---|
| `PinHeader_1x05` | pin header 1 x 05 |
| `SOT23` | sot 23 |
| `filter-2024-03-01.zip` | filter 2024 03 01 zip |

## Does a name hold a word?

**Code:** `words.holds`

A name holds a word when the pieces of the word stand next to each other in the name, in the same order.

**Why whole pieces:** a search inside words finds what isn't there. An order number C120641 has nothing to do with the size 1206.

### Examples: `words.holds(name, word)` (invented)

| name | word | result |
|---|---|---|
| `SOT-23-5` | `SOT23` | yes |
| `R0805` | `0805` | yes |
| `C120641` | `1206` | no |
| `SMDIP-4` | `DIP` | no |

## The word lists

**Code:** `words.load`

**A word list** is a file in `lists/`. The word lists are part of this specification, and the program uses the same files. The pages always call a word list by its file name. When a name holds several words of one word list, the word that stands highest in the file decides.

How a name is compared with the words:

| Word list | Compared |
|---|---|
| `component-words.tsv`, `package-words.tsv` | the name holds the word |
| `file-types.tsv`, `headings.tsv`, `words-in-cells.tsv`, `reference-letters.tsv` | the name has the same pieces as the word, and no others |
| `gerber-layers.tsv` | the column `where` says whether the file's ending is the word, or the file's name holds it |
| `supplier-fields.tsv`, `program-fields.tsv` | the column `compared` says how: `holds`, `same`, or `begins` (the name begins with the pieces of the word) |

Which names a word list may use:

| Word list | The column | holds only names from |
|---|---|---|
| `file-types.tsv` | `treatment` | [What may happen to a file](documents.md#names-what-may-happen-to-a-file) |
| `headings.tsv` | `meaning` | [Meanings of a column](extraction.md#names-meanings-of-a-column) |
| `words-in-cells.tsv` | `meaning` | [Meanings of a cell](extraction.md#names-meanings-of-a-cell) |
| `gerber-layers.tsv` | `layer` | [Layers](extraction.md#names-layers) |
| `component-words.tsv` | `kind` | [Kinds of component](counting.md#names-kinds-of-component) |
| `package-words.tsv` | `kind` | [Kinds of component](counting.md#names-kinds-of-component) |
| `reference-letters.tsv` | `says` | [What a reference can say](counting.md#names-what-a-reference-can-say) |
| `supplier-fields.tsv` | `column` | [Columns of the parts table](results.md#names-columns-of-the-parts-table) |

# Comparing values

**Code:** `values.same`

**An amount** is a number, perhaps with a prefix (p, n, u or µ, m, k, M, G) and a unit (R, Ω, ohm, F, H). The prefix or the R can stand in place of the decimal point.

| When | The values are | Why |
|---|---|---|
| both values are amounts, and one has the unit F or H that the other one doesn't have | different | |
| both values are amounts | the same if the amounts are equal | small and capital `k` mean the same. `m` and `M` don't: a thousandth and a million. An amount without a unit is in ohms |
| anything else | the same if the texts are equal, apart from capitals and spaces | whether `10uF` and `10uF 25V` are the same part is a judgement |

### Examples: `values.same(a, b)` (invented)

| a | b | result |
|---|---|---|
| `.1uF` | `0.1uF` | yes |
| `0.1uF` | `100nF` | yes |
| `4k7` | `4.7K` | yes |
| `4R7` | `4.7` | yes |
| `470R` | `470K` | no |
| `10M` | `10m` | no |
| `10uF 25V` | `10uF` | no |
| `AB123CP` | `ab123cp` | yes |

# Recorded decisions

**Code:** `decisions.load`

A person or an agent writes the decisions, never the program. So the program can't overwrite a decision, and nobody corrects a result by hand. The decisions are in `data/components/decisions/`, in five tables. Every table ends with the columns `reason`, `by` and `date`.

| Table | Columns before `reason` | A decision says |
|---|---|---|
| `documents.tsv` | `module`, `repo`, `path`, `decision` (`counts` or `doesn't count`) | which documents count for a module. It can name one from outside the module's folder |
| `contents.tsv` | `repo`, `path`, `fingerprint`, `what`, `answer`. `what` is `encoding`, `kind`, `heading row` or `column` | how to understand a document |
| `kinds.tsv` | `field` (`footprint`, `value` or the name of another field), `text`, `kind` | what kind of thing a component is |
| `answers.tsv` | `module`, `answer`, `rests on` | the THT/SMD answer of a module |
| `transcripts.tsv` | `repo`, `path`, `fingerprint`, `lines` | that a transcript exists, and how many lines the agent counted in the original |

| When | The program | Why |
|---|---|---|
| a decision has no reason, or two decisions in one table contradict each other | stops, and names the decisions | the program can't know which decision is right |
| a decision names a document that no longer exists | ignores the decision and raises a question | |
| a decision in `transcripts.tsv` has another fingerprint than the original | ignores the decision and raises a question | the transcript is a copy of an older version |
| a decision in `contents.tsv` has another fingerprint than the document | follows the decision and raises the question 'does this decision still hold?' | makers often change the contents of a BOM, and rarely its form |
| anything else | follows the decision | |

**Examples (invented):**

| Table | Line | Reason |
|---|---|---|
| `documents.tsv` | p9001, somebody/filter, `test/filter-big.kicad_pcb`, doesn't count | the README calls it an experiment |
| `contents.tsv` | somebody/filter, `bom.csv`, (fingerprint), column, `Where = reference` | its cells hold R1, R2 and C4 |
| `kinds.tsv` | footprint, `parts:KX-7`, panel hardware | the maker's link leads to a slide switch |
| `answers.tsv` | p9002, THT, `build guide.pdf` | the photos show only parts with wires |
