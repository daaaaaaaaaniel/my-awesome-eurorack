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

## What is settled

- **No value is invented.** Each value comes from a file or a quoted line, and a blank is better than a guess (`CLAUDE.md`, 'Hard rules').
- **d has made many decisions about single details,** for example about panels, HP, photos, licences, build guides and the names of makers. They stand in `CLAUDE.md`, under 'The deliverable' and 'Table conventions'. A specification of `details` has to account for each of them.

## What isn't solved

- **`cards.py` misses a CC licence without a version** (found on 2026-12-27 with p1058). For 'Panels and PCBs licensed cc-by-sa', the card says 'unclear - see card' and doesn't show the sentence. Until it's corrected, read the README's text in `data/readme-extracts/`, and never add a version that the maker doesn't state.
- **Versions:** `details` needs the same decision as `components` about which version counts. The [overview](../README.md#where-functions-still-overlap) lists this as an overlap.
- **Panels:** the same panel is often there in several file types, and panels that are drawn inside the file of the main board aren't found ([issue 17](https://github.com/daaaaaaaaaniel/my-awesome-eurorack/issues/17)). For some modules, we name the type of a panel file but don't record the file itself ([issue 26](https://github.com/daaaaaaaaaniel/my-awesome-eurorack/issues/26)).
- **Pictures that aren't photos:** drawings made with the program Fritzing are listed as photos, and the way to build the module that they show isn't recorded ([issue 2](https://github.com/daaaaaaaaaniel/my-awesome-eurorack/issues/2)).
- **Licences that their evidence doesn't show:** nothing compares a saved licence with the sentence that was saved as its evidence. On 2026-12-26, we found four modules with the version 4.0 whose READMEs only say 'cc-by-sa'. d: 'if the repo that contains a module doesn't say `4.0` and there is no other reason given to assign `4.0`, then it seems likely that the earlier `4.0` designation was an error.' For six other modules, the saved sentence wasn't about the licence at all.
- **Evidence and our own notes are mixed** (d, 2026-12-27: 'we've conflated what belong in two routines'). The column `followup` in `data/modules.tsv` has both, the website shows all of it, and schematic and layout have no column for their evidence. [The plan](evidence-and-notes-plan.md) says how to separate them.
- **Licences of part libraries:** a design file can also contain the licence of a library that its parts come from, for example SparkFun's. That isn't the licence of the module.

## What isn't decided

- Whether `details` saves a licence only if the evidence shows every part of it, also the version. This is a proposal. If something isn't shown, the program would name the module and leave the licence blank.
- Which details a program can find by itself, and which ones somebody has to read and decide.
- What happens when a web page that a detail comes from has changed ([issue 21](https://github.com/daaaaaaaaaniel/my-awesome-eurorack/issues/21)).
