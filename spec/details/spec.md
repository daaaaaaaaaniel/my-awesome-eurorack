# Details: first notes

**This page is a collection of notes about a function that isn't designed yet, so nobody should build from it.**

## What it is for

`details` collects what isn't about components: maker, type, licence, schematic and layout, panel and HP, photos, build guides, links, notes, and whether the module is a prototype.

It reads two things from other functions:

- **From `components`:** which boards, schematics, gerbers and BOMs a module has, and which of them count. `details` adds what `components` doesn't read: schematics as PDFs or pictures, and links to shopping carts and online sheets.
- **From the `crawler`:** the full list of files of each repo. `details` needs files that `components` ignores, such as photos. That is one reason why this list has every file.

## What is settled

- **No value is invented.** Each value comes from a file or a quoted line, and a blank is better than a guess (`CLAUDE.md`, 'Hard rules').
- **d has made many decisions about single details,** for example about panels, HP, photos, licences, build guides and the names of makers. They stand in `CLAUDE.md`, under 'The deliverable' and 'Table conventions'. A specification of `details` has to account for each of them.

## What isn't solved

- **Versions:** `details` needs the same decision as `components` about which version counts. The [overview](../README.md#where-functions-still-overlap) lists this as an overlap.
- **Panels:** the same panel is often there in several file types, and panels that are drawn inside the file of the main board aren't found ([issue 17](https://github.com/daaaaaaaaaniel/my-awesome-eurorack/issues/17)). For some modules, we name the type of a panel file but don't record the file itself ([issue 26](https://github.com/daaaaaaaaaniel/my-awesome-eurorack/issues/26)).
- **Pictures that aren't photos:** drawings made with the program Fritzing are listed as photos, and the way to build the module that they show isn't recorded ([issue 2](https://github.com/daaaaaaaaaniel/my-awesome-eurorack/issues/2)).

## What isn't decided

- Which details a program can find by itself, and which ones somebody has to read and decide.
- What happens when a web page that a detail comes from has changed ([issue 21](https://github.com/daaaaaaaaaniel/my-awesome-eurorack/issues/21)).
