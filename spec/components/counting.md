# Step 3: which documents count, and what each component is

This step uses only what was saved in step 2 and changes nothing in it. Part A decides which documents count for a module. Part B says what kind of thing a component is, so that every result means the
same by 'an SMD part' or 'panel hardware'. The words are explained in [overview.md](overview.md).

# Part A: which documents count

**Out:** `data/components/counting.tsv`, one line for each module and each of its documents: `module`, `doc`, `counts` (`yes`, `no` or `question`) and `reason`.

## A1. What must be true

1. A component that a builder solders once is counted once.
2. A component of another module, or of a version that is no longer built, isn't counted.
3. For every document it can be seen why it counts or doesn't.
4. Where the documents don't tell, somebody was asked.

## A2. What could go wrong

| What could go wrong | What prevents it |
|---|---|
| Two versions of a board are added up | documents that share most of their components are recognised as the same board, whatever their names are (A4) |
| Two different circuits are taken for versions, because one is called `v2` | names never decide whether two documents are the same thing, only which one is newer (A5) |
| The parts of a module that is built from two boards are not added up | documents with different components all count (A3) |
| Boards of two modules lie in one folder and are added up | that can't be told from the boards themselves, so somebody confirms it (A6) |
| An SMD build and a THT build of the same circuit are added up | same references, but soldered in another way: a question (A4) |
| Small boards look alike by chance | below five components, only an exact match counts (A4) |

## A3. The rules

For each module and each kind of document. The first line that applies decides:

| | When | Counts | `reason` |
|---|---|---|---|
| 1 | a recorded decision names documents of this kind for this module | exactly those it names | the reason in the decision |
| 2 | its state isn't `extracted` | no | the state |
| 3 | several modules have the same folder | question | `shared folder` |
| 4 | it holds neither soldered parts nor panel hardware (part B) | no | `nothing to solder` |
| 5 | it is the same board as another document, and the other one is chosen (A4, A5) | no | `copy of ...` or `older version of ...` |
| 6 | it is the same board as another one, and it can't be told which to choose | question | `which one is built?`, with both names |
| 7 | anything else | yes | `current` |

**All documents of a kind that count are added up,** because a module can be built from several boards.

- **Why line 1 goes first:** somebody looked. A decision can also bring in a document from outside the folder. When it names one that no longer exists, a question is raised; it isn't skipped.
- **Why line 3 asks and doesn't compare names:** a wrong guess gives a module its neighbour's components, and nothing would look wrong. One document may count for several modules, when one board holds several
  circuits. Each module then has its own decision.
- **Why line 4 is needed:** makers often draw a front panel in a board program. It holds only holes and pictures. Its contents say so, whatever its name is.

## A4. Is it the same board?

Two documents of one kind are compared, component by component. Compared are soldered parts and panel hardware. A component that occurs twice in one document with the same reference, value and footprint is
taken once: some files hold the same board several times, for making several at once.

When one document has a reference twice with different values, each of them is compared, and one that fits is enough.

'Of the smaller one' means of the document with fewer components. The first line that applies decides:

| | When | They are |
|---|---|---|
| 1 | the smaller one has fewer than 5 components: all of them are on the larger one with the same reference, value and footprint | a copy |
| 2 | the smaller one has fewer than 5 components, and line 1 doesn't apply | different |
| 3 | at least 90% of the smaller one are on the larger one with the same reference, value and footprint | a copy |
| 4 | at least half of the smaller one have the same reference and footprint there, and less than half of them have a value in both | can't be told |
| 5 | at least half of the smaller one have the same reference and value there. More than half of those are soldered in another way (flat in one, drilled in the other) | two builds |
| 6 | at least half of the smaller one have the same reference and value there | versions |
| 7 | anything else | different |

- **Why reference and value together:** every board has an R1, and most resistors of a maker have the same footprint. Only the value shows whether it is the same R1. Values are compared by `values.same` (A7).
- **Why half:** makers use a few values, such as 10k and 100nF, again and again, so different boards agree here and there by chance. Agreeing in half of all places by chance is very unlikely.
- **Why 90% and not all:** a copy often lacks a hole or has one corrected value. Which of the two is chosen then makes hardly any difference.

`copy` and `versions` go on to A5. `Two builds` and `can't be told` are a question at once.

### Examples: `counting.relation(a, b)` (invented)

Each component is written as reference, value and footprint, with ` ; ` between them. Here, 0805 is flat and `axial` is drilled.

| a | b | result |
|---|---|---|
| `R1 10k 0805 ; R2 1k 0805 ; R3 47k 0805 ; C1 100nF 0805 ; C2 1uF 0805` | `R1 10k 0805 ; R2 1K 0805 ; R3 47k 0805 ; C1 0.1uF 0805 ; C2 1uF 0805 ; C3 10nF 0805` | copy |
| `R1 10k 0805 ; R2 1k 0805 ; R3 47k 0805 ; C1 100nF 0805 ; C2 1uF 0805` | `R1 10k 0805 ; R2 1k 0805 ; R3 33k 0805 ; C1 100nF 0805 ; C2 10uF 0805` | versions |
| `R1 10k 0805 ; R2 1k 0805 ; R3 47k 0805 ; C1 100nF 0805 ; C2 1uF 0805` | `R1 10k axial ; R2 1k axial ; R3 47k axial ; C1 100nF axial ; C2 1uF axial` | two builds |
| `R1 10k 0805 ; R2 1k 0805 ; R3 47k 0805 ; C1 100nF 0805 ; C2 1uF 0805` | `R1 220k 0805 ; R2 4k7 0805 ; R3 1M 0805 ; C1 100nF 0805 ; C2 22pF 0805` | different |
| `R1 - 0805 ; R2 - 0805 ; R3 - 0805 ; C1 - 0805 ; C2 - 0805` | `R1 10k 0805 ; R2 1k 0805 ; R3 47k 0805 ; C1 100nF 0805 ; C2 1uF 0805` | can't be told |
| `J1 in jack ; J2 out jack` | `J1 in jack ; J2 cv jack ; J3 out jack` | different |

`-` stands for a blank value.

## A5. Which one is chosen

All documents of a kind that are copies or versions of each other, directly or through a third one, form a group. One of them counts. The first line that leaves exactly one decides:

| | Kept in the group |
|---|---|
| 1 | those outside a folder for old things, if there are any. It is such a folder when its name holds `old`, `archive`, `archived`, `obsolete`, `deprecated`, `backup` or `backups`: the maker's own word for it |
| 2 | those with the highest version, if all have a version in their name, or else in the name of a folder |
| 3 | those with the latest date, if all have a date there |
| 4 | when all that are left are copies of each other: the one with the most components, then the shortest path, then the first by the alphabet |
| 5 | otherwise it can't be told: a question |

- **A version** is `v`, `ver`, `version` or `rev` with a number behind it, which may have dots: `v1.2`, `Rev3`. A capital `V` right before a number is one too, also inside a word: `FilterV2BOM`. A number alone isn't, because
  it can belong to the name. A space, dot, `-` or `_` may stand before the number. Versions are compared number by number, and
  a missing number counts as 0: 1.10 is newer than 1.9, and 1 is the same as 1.0.
- **A date** is a year, month and day: `2024-03-01` or `20240301`. The dates of the files themselves aren't used: git doesn't keep them.
- **Why the version has to be on all of them:** when only one of two has a number, the other can be the first version or the newest.

### Examples: `counting.version(name)` (invented)

The version, then the date; `-` when there is none.

| name | result |
|---|---|
| `Filter v1.2.brd` | 1.2 ; - |
| `FilterV2BOM.html` | 2 ; - |
| `filter_rev3_2024-03-01.kicad_pcb` | 3 ; 2024-03-01 |
| `Filter 3.brd` | - ; - |
| `mv2 mixer.brd` | - ; - |

### Examples: `counting.newer(version_a, version_b)` (invented)

| version_a | version_b | result |
|---|---|---|
| 1.10 | 1.9 | a |
| 2 | 2.1 | b |
| 1.0 | 1 | same |

## A6. Two or more different boards

Different boards in one module's folder are added up, and the module is listed: 'are these all boards of this module?' The answer is a recorded decision. Until then the sum is used, because in a folder of
its own a module's boards usually belong together; but it is a guess, and the list says so.

## A7. When are two values the same?

A value can be written in several ways. `values.same` reads a number, a prefix (p, n, u or µ, m, k, M, G) and a unit (R, Ω, ohm, F, H) as an amount. The prefix or the R can stand in place of the decimal point.

- A small or capital `k` is the same. `m` and `M` aren't: one is a thousandth, the other a million.
- A number alone is the same as the same number with R, Ω or ohm.
- When there is anything else in the text, such as a voltage or a part number, the texts have to be the same, apart from capitals and spaces. Reason: whether `10uF` and `10uF 25V` are the same part is a judgement.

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

# Part B: what kind of thing a component is

The kind is worked out when it is needed and isn't saved. So a better word list never makes the program open a file again.

## B1. What must be true

1. A component gets a kind only when something in the document says so.
2. When it can't be told, the component says so itself, and no result rests on a guess.
3. The same component gets the same kind in every kind of file.

## B2. What could go wrong

| What could go wrong | What prevents it |
|---|---|
| The name of a library is misleading: a resistor in a library called `usb` | the component's own name goes before the library's |
| The name describes a purpose: a resistor with the value 'LED' | for resistors, capacitors and coils, the value isn't asked |
| A hole or logo is counted as a component | the pads say that there is nothing to solder (line 2) |
| A name that nobody has seen before | the kind is `unsure`, and a result only stands when it doesn't matter (section B5) |
| A display that has the shape of a chip is taken for one | a chip's shape alone isn't enough (line 4) |

## B3. The kinds

| Kind | Meaning |
|---|---|
| `SMD part` | a circuit part soldered on flat pads |
| `THT chip` | a chip with one or two rows of pins through the board (SIP, DIP), or the socket for it |
| `THT transistor` | a transistor or regulator with three wires through the board |
| `THT part` | any other circuit part with wires through the board |
| `unknown` | a circuit part, but the document doesn't show how it is soldered |
| `panel hardware` | what the user of a module touches or plugs into, and what connects boards: jacks, pots, switches, LEDs, displays, connectors, headers |
| `plug-in board` | a small ready-made board on pin headers |
| `mechanical` | screws, spacers, knobs, heatsinks |
| `wire or test pad` | a place to solder a wire or hold a measuring pin |
| `not a component` | holes, logos and marks for the machine |
| `unsure` | a circuit part or panel hardware; the document doesn't say which |

The first five are the **soldered parts**. Panel hardware is soldered as well. It is kept apart because nearly every module has it, so it doesn't tell a builder how one module differs from another (d).

## B4. How the kind is found

Words are compared as in [documents.md](documents.md), section 8. A footprint has a library and an **own name**: in `usb:R_0805` the own name is `R_0805`. The lists are `component-words.tsv`, `package-words.tsv` (sizes and shapes) and `reference-letters.tsv`.
`display` in the first list means panel hardware; it is kept apart for line 4.

The first line that applies decides:

| | When | Kind |
|---|---|---|
| 1 | a recorded decision names this footprint or part number | as decided |
| 2 | the document shows pads, and there are neither flat nor drilled ones | not a component |
| 3 | there is exactly one pad | wire or test pad. A component connects at least two points |
| 4 | the own name says DIP, SIP or DIL, there are at least 4 drilled pads or none are shown, and no flat ones. **And** the footprint or value holds a word for a display, or the reference is one of panel hardware | panel hardware |
| 5 | the same shape, and the own name doesn't say that it is a row of resistors (`array`, `network`) | THT chip. Three pins aren't more work than a transistor, so it takes four |
| 6 | the own name holds a word of `component-words.tsv` | what the list says |
| 7 | the own name holds a word of `package-words.tsv` | a soldered part, B5 |
| 8 | the reference is one of a resistor, capacitor or coil | a soldered part, B5 |
| 9 | the value, else the library, else the symbol, holds a word of `component-words.tsv` | what the list says |
| 10 | the letters of the reference are in `reference-letters.tsv`; capitals don't matter | what the list says: a soldered part, panel hardware or mechanical |
| 11 | nothing says anything | unsure |

**Why this order:** pads are facts. The footprint's own name describes the thing itself. The reference is the maker's own classification, but some letters are used for several things. When a name holds words for two kinds, the one that stands
higher in the list counts: a 'header for a display board' is plugged in.

## B5. How a soldered part is soldered

| | When | Kind |
|---|---|---|
| 1 | it has a flat pad | SMD part. With flat and drilled pads too, because it needs flat soldering |
| 2 | its own name holds a word for the size of a transistor, such as TO-92; or it has three drilled pads and the reference Q, U or IC | THT transistor |
| 3 | it has drilled pads | THT part |
| 4 | no pads are shown, and the document says `mounting` | SMD part or THT part |
| 5 | no pads are shown, and the footprint, else the value and the other fields together, hold words of `package-words.tsv` for only one way of soldering | that kind. When several THT words are found, a chip goes before a transistor, and a transistor before a part: the more exact word counts |
| 6 | anything else | unknown |

**A chip only counts as a THT chip when the name of its shape says so** (d, 2026-10-24). A display or a power converter can have many pins and the reference U.

**Panel hardware and `unsure` things** with a flat pad are called **flat**. That matters for the THT/SMD answer.

### Examples: `kinds.kind_of(footprint, reference, value, flat, drilled)` (invented)

A blank `flat` and `drilled` means that the document doesn't show pads.

| footprint | reference | value | flat | drilled | result |
|---|---|---|---|---|---|
| `parts:R_0805` | R1 | 10k | 2 | 0 | SMD part |
| `usb:R_0805` | R1 | 10k | 2 | 0 | SMD part |
| `parts:R_axial` | R1 | LED | 0 | 2 | THT part |
| `parts:DIL16` | U1 | AB123 | 0 | 16 | THT chip |
| `parts:DIP-8_Socket` | U2 | AB123 | 0 | 8 | THT chip |
| `displays:DIL12` | U3 | | 0 | 12 | panel hardware |
| `parts:R_Array_SIP9` | RN1 | 10k | 0 | 9 | THT part |
| `parts:SMDIP-4` | U4 | AB123 | 4 | 0 | SMD part |
| `parts:TO-92` | Q1 | AB123 | 0 | 3 | THT transistor |
| `parts:PowerBrick` | U5 | 5V | 0 | 6 | THT part |
| `parts:PinHeader_1x05` | J1 | | 0 | 5 | panel hardware |
| `parts:Slider60` | R9 | B10K | 0 | 3 | panel hardware |
| `parts:Hole3mm` | H1 | | 0 | 0 | not a component |
| `parts:Something` | X1 | | 0 | 4 | unsure |
| `0603` | C1 | 10nF | | | SMD part |
| | R4 | 10k | | | unknown |
| | | red knob | | | mechanical |

# What can still go wrong after this step

- **A version that is no longer built counts,** because it is the only one in the folder. Nothing in the files shows that.
- **Two builds have different references.** Then they look like two different boards and are added up. The list of A6 brings somebody to look.
- **A word in a list is right for one maker and wrong for another.** The recorded decisions settle single cases. When they pile up, the list is wrong.
