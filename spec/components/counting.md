# Step 3: which documents count, and what each component is

This step uses only the saved components of step 2, and doesn't change them.

**What must be true at the end.** If a rule below breaks one of these, the rule is wrong:

1. A component that a builder solders once is counted once.
2. A component of another module, or of a version that is no longer built, isn't counted.
3. A component gets a kind only when something in its document says so.
4. Where a module's documents don't tell which of them count, somebody was asked.

# Which documents count

**Code:** `counting.counts`

The rule looks at one document of one module. All documents of a kind that count for a module are added up, because a module can be built from several boards. The outcome is saved in `data/components/counting.tsv`: `module`, `doc`, `counts`, `reason`.

| When | `counts` | `reason` | Why |
|---|---|---|---|
| a recorded decision says that the document counts for the module | `yes` | the reason in the decision | somebody looked. One document can count for several modules, when a board holds several circuits |
| a recorded decision says that the document doesn't count, or that another document of the same kind counts for the module | `no` | the reason in the decision | |
| the state of the document isn't `extracted` | `no` | the state | |
| the folder of the document belongs to several modules | `question` | `for which module?` | a wrong guess would give a module its neighbour's components, and nothing would look wrong |
| the document has no soldered part, panel hardware or display | `no` | `nothing to solder` | makers often draw a front panel in a board program |
| `counting.choose` removed the document from its group | `no` | `copy of <name>` or `older than <name>` | |
| the group of the document has several documents left | `question` | `which is built?`, with the names | |
| the document has the relation `two builds` or `can't be told` to a document that wasn't removed | `question` | `which is built?`, with the names | |
| anything else | `yes` | `current` | |

When two or more documents of one kind count for a module without a recorded decision, a question is raised: 'are these all boards of this module?' The question holds nothing up. Until somebody answers it, the documents are added up, because the boards of one module usually lie together.

# How two documents are related

**Code:** `counting.relation`

Two documents of one kind for the same module are compared. Only soldered parts, panel hardware and displays are compared; in the table, 'components' means these. **The smaller document** is the one with fewer components. When a document has several components with the same reference, value and
footprint, one of them is compared, because some files hold a board several times, for making several at once. Values are compared by `values.same`.

## Names: relations

| Name | Meaning |
|---|---|
| `copy` | the smaller document shows the same board as the larger one, or a part of that board |
| `versions` | the documents show one circuit at different times |
| `two builds` | the documents show one circuit, soldered in different ways |
| `different` | the documents show two boards |
| `can't be told` | the documents' names and contents don't say which of these is right |

## The choice

| When | Relation | Why |
|---|---|---|
| the smaller document has fewer than 5 components, and all of them are in the larger document with the same reference, value and footprint | `copy` | |
| the smaller document has fewer than 5 components | `different` | so few components can be alike by chance |
| at least 90% of the smaller document's components are in the larger document with the same reference, value and footprint | `copy` | a copy often lacks a hole or has a corrected value |
| at least half of the smaller document's components are in the larger document with the same reference and value, and most of these are flat in one document and drilled in the other | `two builds` | |
| at least half of the smaller document's components are in the larger document with the same reference and value | `versions` | every board has an R1, but different boards rarely give R1 the same value |
| the names of both documents are the same, apart from version and date | `can't be told` | the names say 'versions', the contents say 'different boards' |
| at least 90% of the smaller document's components are in the larger document with the same value and footprint, but another reference | `can't be told` | the smaller document is a copy with other references, or a small board with only common parts |
| at least half of the smaller document's components are in the larger document with the same reference and footprint, and most of these have no value in one of the documents | `can't be told` | without values, nothing shows whether R1 is the same R1 |
| anything else | `different` | |

### Examples: `counting.relation(name_a, a, name_b, b)` (invented)

A component is written as reference, value and footprint; `-` is a blank value. Here, 0805 is flat and `axial` is drilled.

| name_a | a | name_b | b | result |
|---|---|---|---|---|
| `main` | `R1 10k 0805 ; R2 1k 0805 ; R3 47k 0805 ; C1 100nF 0805 ; C2 1uF 0805` | `all` | `R1 10k 0805 ; R2 1K 0805 ; R3 47k 0805 ; C1 0.1uF 0805 ; C2 1uF 0805 ; C3 10nF 0805` | copy |
| `vca` | `R1 10k 0805 ; R2 1k 0805 ; R3 47k 0805 ; C1 100nF 0805 ; C2 1uF 0805` | `vca new` | `R1 10k 0805 ; R2 1k 0805 ; R3 33k 0805 ; C1 100nF 0805 ; C2 10uF 0805` | versions |
| `vca smd` | `R1 10k 0805 ; R2 1k 0805 ; R3 47k 0805 ; C1 100nF 0805 ; C2 1uF 0805` | `vca tht` | `R1 10k axial ; R2 1k axial ; R3 47k axial ; C1 100nF axial ; C2 1uF axial` | two builds |
| `main` | `R1 10k 0805 ; R2 1k 0805 ; Q1 AB1 sot23 ; D1 CD2 sod123 ; U1 EF3 soic8` | `controls` | `R1 220k 0805 ; R2 4k7 0805 ; C1 1uF 0805 ; C2 1uF 0805 ; C3 22pF 0805` | different |
| `vca v1` | `R1 10k 0805 ; R2 1k 0805 ; Q1 AB1 sot23 ; D1 CD2 sod123 ; U1 EF3 soic8` | `vca v2` | `R1 220k 0805 ; R2 4k7 0805 ; C1 1uF 0805 ; C2 1uF 0805 ; C3 22pF 0805` | can't be told |
| `main` | `R1 - 0805 ; R2 - 0805 ; R3 - 0805 ; C1 - 0805 ; C2 - 0805` | `all` | `R1 10k 0805 ; R2 1k 0805 ; R3 47k 0805 ; C1 100nF 0805 ; C2 1uF 0805` | can't be told |
| `in` | `J1 in jack ; J2 out jack` | `out` | `J1 in jack ; J2 cv jack ; J3 out jack` | different |

# Which one of a group counts

**Code:** `counting.choose`

Documents with the relation `copy` or `versions`, directly or through a third document, are a **group**. The steps in the table are done one after the other, and again from step 1 until no step removes a document any more. No step removes the last document of a group.

| Step | Removed are | The step is skipped when | Why |
|---|---|---|---|
| 1 | documents in a folder whose name holds `old`, `archive`, `archived`, `obsolete`, `deprecated`, `backup` or `backups` | | the maker says that they are old |
| 2 | documents that are a `copy` of another document in the group. Of two equally large documents, the one with the longer path is removed; with equally long paths, the one later in the alphabet | both documents have a version or date, and these differ | when one file holds a whole board and two files hold its halves, the halves are copies of the whole |
| 3 | documents with a lower version than the highest in the group | a document in the group has no version | a document without a version can be the first or the newest |
| 4 | documents with an earlier date than the latest in the group | a document in the group has no date | a document without a date can be the first or the newest. The dates of the files aren't used, because git doesn't keep them |

## Version and date in a name

**Code:** `counting.version`

- **A version** is `v`, `ver`, `version` or `rev`, then perhaps a space, dot, `-` or `_`, then a number that may have dots. A capital `V` right before a number begins a version too, also inside a word. A number alone isn't a version, because the number can belong to the name.
- **A date** is a year, month and day, with or without `-` between them.
- Version and date are looked for in the file's name. When the file's name has none, they are looked for in the names of the folders above the file, the nearest folder first.

### Examples: `counting.version(name)` (invented)

The version, then the date; `-` when there is none.

| name | result |
|---|---|
| `Filter v1.2.brd` | 1.2 ; - |
| `FilterV2BOM.html` | 2 ; - |
| `filter_rev3_2024-03-01.kicad_pcb` | 3 ; 2024-03-01 |
| `Filter 3.brd` | - ; - |
| `mv2 mixer.brd` | - ; - |

## Which version is newer?

**Code:** `counting.newer`

Versions are compared number by number. A missing number counts as 0.

### Examples: `counting.newer(version_a, version_b)` (invented)

| version_a | version_b | result |
|---|---|---|
| 1.10 | 1.9 | a |
| 2 | 2.1 | b |
| 1.0 | 1 | same |

# What kind of thing a component is

**Code:** `kinds.kind_of`

The kind of a component is worked out when a rule needs it, and isn't saved. So a change in a word list never makes the program open a maker's file again.

## Names: kinds of component

The first five are the **soldered parts**.

| Name | Meaning |
|---|---|
| `SMD part` | a circuit part soldered on flat pads |
| `THT chip` | a chip with one or two rows of pins through the board (SIP, DIP), or the socket for it |
| `THT transistor` | a transistor or regulator with wires through the board |
| `THT part` | any other circuit part with wires through the board |
| `unknown` | a circuit part, but the document doesn't show how it is soldered |
| `panel hardware` | what the user of a module touches or plugs into, and what connects boards: jacks, pots, switches, LEDs, connectors, headers |
| `display` | a screen, or a row of lights in one part |
| `plug-in board` | a small ready-made board that goes on with pin headers |
| `mechanical` | screws, spacers, knobs, heatsinks |
| `wire pad` | a place to solder a wire |
| `test pad` | a place to hold a measuring pin |
| `not a component` | holes, logos and marks for the machine |
| `unsure` | a circuit part or panel hardware; the document doesn't say which |

## Names: what a reference can say

`lists/reference-letters.tsv` says what the letters of a reference mean. Capitals don't matter.

| Name | Meaning |
|---|---|
| `simple part` | a resistor, capacitor or coil |
| `other part` | another circuit part |

A reference can also say one of the [kinds of component](#names-kinds-of-component).

## The choice

- **The own name** of a footprint is the part after the library: in `usb:R_0805` the library is `usb`, and the own name is `R_0805`.
- **Chip-shaped** is a component when the own name holds a word that `lists/package-words.tsv` gives the kind `THT chip`, the component has no flat pads, and the component has at least 4 drilled pads or its document shows no pads.

| When | Kind | Why |
|---|---|---|
| a recorded decision names the component's footprint, value or part number | the kind in the decision | |
| the document shows pads, and the component has no flat and no drilled pads | `not a component` | there is nothing to solder |
| the own name holds a word that `lists/component-words.tsv` gives the kind `test pad`, or the reference says `test pad` | `test pad` | |
| the component has exactly one pad | `wire pad` | a circuit part connects at least two points |
| the component is chip-shaped, and the footprint or value holds a word that `lists/component-words.tsv` gives the kind `display` or `plug-in board` | that kind | some displays and plug-in boards have the shape of a chip |
| the component is chip-shaped, and the reference says `panel hardware` | `panel hardware` | some connectors have the shape of a chip |
| the component is chip-shaped, and the own name holds neither `array` nor `network` | `THT chip` | arrays and networks are rows of resistors. The socket of a chip counts as a chip, because the socket is what gets soldered |
| the own name holds a word of `lists/component-words.tsv` | the kind in `lists/component-words.tsv` | the own name describes the component itself |
| the own name holds a word of `lists/package-words.tsv` | the kind that `kinds.soldered` gives | |
| the reference says `simple part`, and the component has at most 2 pads or its document shows no pads | the kind that `kinds.soldered` gives | a resistor with more pads can be a trimmer. The value isn't asked, because the value 'LED' of a resistor names a purpose |
| the value, else the library, else the symbol holds a word of `lists/component-words.tsv` | the kind in `lists/component-words.tsv` | the library is asked late, because a library called `usb` can also hold resistors |
| the reference says `other part` | the kind that `kinds.soldered` gives | |
| the reference says a kind of component | the kind that the reference says | the reference is asked last, because makers use some letters for several things |
| anything else | `unsure` | |

## How a circuit part is soldered

**Code:** `kinds.soldered`

| When | Kind | Why |
|---|---|---|
| the component has a flat pad | `SMD part` | drilled pads beside the flat pad don't matter: the flat pad needs SMD soldering |
| the component has drilled pads, and the own name holds a word that `lists/package-words.tsv` gives the kind `THT transistor` | `THT transistor` | |
| the component has 3 drilled pads, and the reference is Q, U or IC with a number | `THT transistor` | |
| the component has drilled pads | `THT part` | a component with the reference U and many pins can be a power converter. Only the own name makes a component a chip (d, 2026-10-24) |
| the saved field `mounting` is `SMD` | `SMD part` | |
| the saved field `mounting` is `THT` | `THT part` | |
| the footprint holds words of `lists/package-words.tsv`; or the footprint holds none, and the value and `other` together do | the kind of the word that stands highest in `lists/package-words.tsv`. But when some of the words say `SMD part` and some another kind: `unknown` | |
| anything else | `unknown` | |

### Examples: `kinds.kind_of(footprint, reference, value, flat, drilled)` (invented)

A blank `flat` and `drilled` means that the document doesn't show pads.

| footprint | reference | value | flat | drilled | result |
|---|---|---|---|---|---|
| `parts:R_0805` | R1 | 10k | 2 | 0 | SMD part |
| `usb:R_0805` | R1 | 10k | 2 | 0 | SMD part |
| `parts:R_axial` | R1 | LED | 0 | 2 | THT part |
| `parts:DIL16` | U1 | AB123 | 0 | 16 | THT chip |
| `parts:DIP-8_Socket` | U2 | AB123 | 0 | 8 | THT chip |
| `displays:DIL12` | U3 | | 0 | 12 | display |
| `parts:DIL10` | J2 | | 0 | 10 | panel hardware |
| `parts:R_Array_SIP9` | RN1 | 10k | 0 | 9 | THT part |
| `parts:SMDIP-4` | U4 | AB123 | 4 | 0 | SMD part |
| `parts:TO-92` | Q1 | AB123 | 0 | 3 | THT transistor |
| `parts:PowerBrick` | U5 | 5V | 0 | 6 | THT part |
| `parts:PinHeader_1x05` | J1 | | 0 | 5 | panel hardware |
| `parts:Slider60` | R9 | B10K | 0 | 3 | panel hardware |
| `parts:Hole3mm` | H1 | | 0 | 0 | not a component |
| `parts:TestPoint_2mm` | TP1 | | 1 | 0 | test pad |
| `parts:TEENSY_DIL28` | U6 | | 0 | 28 | plug-in board |
| `parts:TallTrim` | R7 | 10k | 0 | 5 | unsure |
| `parts:Something` | X1 | | 0 | 4 | unsure |
| `0603` | C1 | 10nF | | | SMD part |
| | R4 | 10k | | | unknown |
| | | red knob | | | mechanical |

# What this step doesn't notice

- That the only version in a folder is no longer built.
- Two builds of one circuit with different references. The program takes them for different boards, and asks whether they are all boards of the module.
- A word that one maker uses in another sense than most makers. A recorded decision settles such a case.
