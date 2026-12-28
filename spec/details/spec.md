# Details: first notes

**This page is a collection of notes about a function that isn't designed yet, so nobody should build from it.**

## What it is for

`details` collects what isn't about components: maker, type, licence, schematic and layout, panel and HP, photos, build guides, links, notes, and whether the module is a prototype.

It reads two things from other functions:

- **From `components`:** which boards, schematics, gerbers and BOMs a module has, and which of them count. `details` adds what `components` doesn't read: schematics as PDFs or pictures, and links to shopping carts and online sheets.
- **From the `crawler`:** the full list of files of each repo. `details` needs files that `components` ignores, such as photos. That is one reason why this list has every file.

## Licences

**`details` is responsible for everything about licences** (d, 2026-12-26). No other function works out a licence.

- **It finds every statement about a licence that applies to a module:** in the README and licence files of its folder, in the folders above it, and in the text that the maker has written into the design files.
- **It works out the licence from them.** It saves the licence together with its evidence: the sentence that it comes from, and the document that contains this sentence.
- **It puts each licence into a group for the website.** Today, a script only proposes these groups.
- **It doesn't decide what follows from a licence.** d decides whether a module goes into the main table or into the commercial list, and [`modules`](../modules/spec.md#what-is-settled) records it.

d has already made rules about how to read licences. They stand in `CLAUDE.md`, under 'Table conventions'. One example is that the nearest statement counts, so a licence in the module's own folder comes before one in the main folder of the repo.

**`details` makes the spelling of a license uniform, but never guesses which license the maker meant** (d, 2026-12-28: 'We should never speculate about the license that the author intended to use, but we should also standardize language in cases where there is a clear and unambiguous answer.'). d's examples:

| The maker writes | `details` saves |
|---|---|
| `CC-BY-SA 4.0` or `CC BY-SA 4.0` | `CC BY-SA 4.0` |
| `CC-BY-SA` or `CC BY-SA` | `CC BY-SA` |

A license without a version and the same license with a version stay two different entries (d: '`CC-BY-SA 4.0` and `CC-BY-SA` should not be collapsed/conflated together'). d didn't say which spelling to use. `CC BY-SA` is the one that `data/modules.tsv` already uses.

## What is settled

- **No value is invented.** Each value comes from a file or a quoted line, and a blank is better than a guess (`CLAUDE.md`, 'Hard rules').
- **d has made many decisions about single details,** for example about panels, HP, photos, licences, build guides and the names of makers. They stand in `CLAUDE.md`, under 'The deliverable' and 'Table conventions'. A specification of `details` has to account for each of them.

- **Each kind of text has its own place** (d, 2026-12-28: 'there seem to be 3 different kinds of things mixed together: info about the genealogy of a module + tips for builders + notes for developers'). The relatives of a module are in `notes`, warnings in `build_notes`, evidence in the columns ending in `_basis`, and our own remarks in `for_developers`. The top of `data/public_text.py` has the rules. That `build_notes` is empty for most modules is right (d: 'These are notes for extenuating circumstances. Most modules shouldn't have them.').
- **Every value has a column for its evidence, and a program may overwrite its own evidence,** because the remarks of people stand in `for_developers`, which no program writes. For layout and schematic, the evidence comes from the results of `components` (`data/file_evidence.py`).

## What still needs an agent or a person for a new module

d, 2026-12-28: 'I want the updated programs to aim for minimal agent reliance.' So nothing stops if `build_notes` or `for_developers` is empty, and nothing asks for them. Today, these steps aren't done by a program:

| Step | Who does it today | Why no program does it |
|---|---|---|
| maker, type, licence, prototype mark, and the evidence for them | an agent, from the card that `cards.py` prepares | they come from sentences in READMEs. `cards.py` already proposes some of them. The program `details` could take over the clear cases |
| the values in `layout` and `schematic?` | an agent, who takes over what the card proposes | the component program already knows most of the files, but nobody has built the step from the files to the value yet. The evidence for both is written by `data/file_evidence.py` in every run of `generate.py` |
| relatives of the module (`notes`) | an agent | they stand in free text, often at the end of a README |
| warnings for builders (`build_notes`) | an agent, only if there is one | no program can see that a sentence in a README is a warning. Without an agent, the cell stays empty, which is right for most modules |
| our own remarks (`for_developers`) | whoever has something to record | they are about decisions by people |
| the list of everything to look at | nobody. `generate.py` makes it | |

## What isn't solved

- **No program notices when a text by hand may be out of date** (2026-12-28). `notes`, `build_notes` and the columns ending in `_basis` can name a file that the maker changes later. For answers by hand, this works already: they have fingerprints. A way to build it: a table written by `generate.py` has the fingerprint of each text and of each file that it names. If the file has changed and the text hasn't, the module is on the list `data/to-look-at.tsv`. Until then, whoever takes in a newer version of a module checks its texts ([step 4](../components/switch.md#a-newer-version-of-a-module)).

- **`cards.py` misses a CC licence without a version** (found on 2026-12-27 with p1058). For 'Panels and PCBs licensed cc-by-sa', the card says 'unclear - see card' and doesn't show the sentence. Until it's corrected, read the README's text in `data/readme-extracts/`, and never add a version that the maker doesn't state.
- **Versions:** `details` needs the same decision as `components` about which version counts. The [overview](../README.md#where-functions-still-overlap) lists this as an overlap.
- **Panels:** the same panel is often there in several file types, and panels that are drawn inside the file of the main board aren't found ([issue 17](https://github.com/daaaaaaaaaniel/my-awesome-eurorack/issues/17)).
- **For 80 modules, `panel_photos.py` would write another text into `panel_basis` today** (2026-12-28). None of the values in `Panel` would change. 40 of these texts have sentences that somebody wrote by hand, and the script would delete them, for example 'The file 2hp-bpf-panel.kicad_pcb is the panel' (p890). For 39 modules, it gives another reason for the same width: for Exits (p300), the text says 'stated in README', and today the script measures 20.00 x 128.50 mm in the panel's PDF. The last one is p1098, whose name has changed. Nobody has looked into the reasons yet, so the texts were left as they are. If you run the script again for a module that is already in the table, compare the texts before you copy them.
- **Pictures that aren't photos:** drawings made with the program Fritzing are listed as photos, and the way to build the module that they show isn't recorded ([issue 2](https://github.com/daaaaaaaaaniel/my-awesome-eurorack/issues/2)).
- **Licences that their evidence doesn't show:** nothing compares a saved licence with the sentence that was saved as its evidence. On 2026-12-26, we found four modules with the version 4.0 whose READMEs only say 'cc-by-sa'. d: 'if the repo that contains a module doesn't say `4.0` and there is no other reason given to assign `4.0`, then it seems likely that the earlier `4.0` designation was an error.' For six other modules, the saved sentence wasn't about the licence at all.
- **53 values and the files of their modules don't fit together** (2026-12-28). `data/to-look-at.tsv` names them, with the kind 'a value and the maker's files don't fit together'. Most have 'gerbers' in `layout`, but the component program lists no gerbers for the module. 24 of them belong to GroundGrown (p778 to p801): their modules share one folder, and the word 'gerbers' seems to come from the archives of other modules there. Nobody has looked at the others one by one yet.
- **Evidence for the maker and the type can still say too little.** The check only finds internal wording. It can't find a sentence that doesn't show the value.
- **The names of designers aren't recorded as a value** (2026-12-28). If the maker is a company or a brand, the designer often stands only in `creator_basis`, in a sentence that an agent wrote. For example, the description of the repo `Cs4System/Eurorack` says 'Designed by Lorenz Neumann' (p413, p414, p415, p776), and the README of SYSTEM80's JOVE says 'Hardware design by minisystem' (p280). `creator` only has 'Blattwerk' and 'SYSTEM80'. Visitors no longer see these names, because `creator_basis` is only shown in developer mode. The names aren't moved to `notes` by hand, because that would be more work for agents. `details` should read them from the makers' files, with the evidence. Until then, they stay in the developer view (d, 2026-12-28, about this proposal: 'ok, record this in the appropriate part of the `details` records').
- **The same license is spelled in two ways today** (2026-12-28). `data/modules.tsv` has `CC0-1.0` for 13 modules and `CC0 1.0` for one. The versions of the CERN licenses are also written differently, for example `CERN-OHL-W-2.0` and `CERN-OHL-P v2`.
- **Licences of part libraries:** a design file can also contain the licence of a library that its parts come from, for example SparkFun's. That isn't the licence of the module.

## What isn't decided

- Whether `details` saves a licence only if the evidence shows every part of it, also the version. This is a proposal. If something isn't shown, the program would name the module and leave the licence blank.
- Which details a program can find by itself, and which ones somebody has to read and decide.
- What happens when a web page that a detail comes from has changed ([issue 21](https://github.com/daaaaaaaaaniel/my-awesome-eurorack/issues/21)).
