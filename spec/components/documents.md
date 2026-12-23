# Step 1: finding the documents

This step makes the list of files that could say something about a module's components. It looks only at names and fingerprints, never inside a file. The words are explained in
[overview.md](overview.md).

**In:** a repo, the commit it is pinned to, and the module's folder. **Out:** for each file of the module, whether it will be opened and how, or why not.

## 1. What must be true when this step is done

1. Every file of the module that could name components is on the list.
2. Nothing on the list belongs only to another module.
3. For every file that isn't going to be opened, the reason is known.
4. The same commit always gives the same list.

## 2. What could go wrong

| What could go wrong | What prevents it |
|---|---|
| A document is overlooked because of an unusual name, and the module seems to have no BOM | names don't decide whether a file is a document, its contents do (section 4). A type of file nobody thought of is listed, not skipped (section 5) |
| A document is overlooked because it is in an archive, or in another folder or repo | archives are opened like folders (section 6); a recorded decision can add a file; a link to another repo raises a question (section 3) |
| The same file is extracted twice | files with the same fingerprint are extracted once (section 5) |
| Another module's files are taken in | the folders are recorded, and never guessed (section 3) |
| Hundreds of automatic copies are opened for nothing | those are recognised by the name the program gives them, and only left out when the original is there (section 5) |
| A file that isn't allowed to be opened is opened | the check comes before everything else (section 5) |
| Something is downloaded without permission | the program never downloads by itself (section 7) |

## 3. Which files belong to a module

- **The folder is recorded** when a module is added to the table. All files in it, and in the folders inside it, belong to the module.
- **When the module is at the top of the repo,** everything belongs to it except the folders recorded for other modules. A folder nobody has recorded is taken in, because leaving it out could hide
  a document. If it holds a board of another module, step 3 notices two different boards and asks.
- **A file outside the folder** belongs to the module only when a recorded decision says so.
- **A link to another repo** (a git submodule) isn't followed. It raises a question, because there may be documents that we don't see.
- **Only the pinned commit is looked at.** Other branches, releases and the maker's website aren't. A document that is only there has to be recorded by somebody.
- **Two modules can share a folder,** or one can lie inside the other. A file is still extracted only once; step 3 says for which module it counts.

## 4. How a file is opened

The ending says only **how to open** a file. **What it is, is decided by its contents** in step 2. Reason: makers choose names freely, but a table with references and values is a BOM, whatever it is
called.

`lists/file-types.tsv` gives each ending one of these:

| Opened as | What happens in step 2 |
|---|---|
| `board`, `schematic`, `gerbers` | extracted as that |
| `json`, `html`, `table`, `text` | opened to see whether it is a document |
| `archive` | its files are treated like files in a folder (section 6) |
| `needs a transcript` | not opened. See below |
| `can't open yet` | not opened: a drawing program or archive that the program doesn't know yet |
| `picture` | not opened. See below |
| `no document` | not opened: it can't name a module's components, such as program code, sound or a 3D model |

- **An ending that isn't in the list** is `not recognised`. The program lists these files, so that somebody can add the ending.
- **A software table or a settings file** is opened too and turns out to be no document. That is remembered, so it happens once.
- **PDFs, pictures and files we can't open yet** only raise a question when the module has no document that names its components. Then somebody should look at them. Otherwise there would be a question for
  every photo.

### Examples: `documents.opened_as(path)` (invented)

| path | result |
|---|---|
| `hardware/filter.kicad_pcb` | board |
| `Filter v2.BRD` | board |
| `docs/what to buy.xlsx` | table |
| `firmware/scales.csv` | table |
| `README.md` | text |
| `production/filter.zip` | archive |
| `docs/build guide.pdf` | needs a transcript |
| `photos/front.jpg` | picture |
| `hardware/filter.newcad` | not recognised |
| `LICENSE` | not recognised |

A file without an ending is `not recognised` too, but isn't listed when its name is `LICENSE`, `COPYING`, `Makefile` or `Dockerfile`.

## 5. What isn't opened, although it could be

In this order:

1. **Files addressed to AI agents** (d, 2026-12-22). They hold instructions, and nobody opens one, not even to see what it is.
2. **A file with the same fingerprint as another file of the module.** It says nothing new. The one with the shorter path is extracted; of two equally long ones, the first by the alphabet.
3. **Automatic copies.** Programs save copies of a file by themselves. The copy is left out when the file it was made from is there; otherwise it is opened in the way of its original, because it may be the only one (d,
   2026-09-28: 'check that the backup isn't the only board').

| Form of the name | Made from | Written by (to check) |
|---|---|---|
| `_autosave-<name>` | `<name>` | KiCad, while somebody works |
| `<name>-bak` | `<name>` | KiCad, when a file is saved |
| `<project>-<date>_<time>.zip` in the folder `<project>-backups` | any board or schematic called `<project>` | KiCad, now and then |
| `<name>.b#<number>`, `<name>.s#<number>` | `<name>.brd`, `<name>.sch` | Eagle, when a file is saved |
| `~$<name>`, `.~lock.<name>#` | `<name>` | office programs, while a file is open. Always left out: they never hold the contents |

**Not left out here:** copies that a person made, such as a folder called `old`. Whether those say something new can only be told from the contents, so step 3 decides.

### Examples: `documents.left_out(path, other_files)` (invented)

`other_files` are the other files of the module, separated by ` ; `. A blank result means that the file is opened.

| path | other_files | result |
|---|---|---|
| `_autosave-filter.kicad_pcb` | `filter.kicad_pcb` | automatic copy |
| `_autosave-filter.kicad_pcb` | `README.md` | |
| `filter-backups/filter-2024-03-01_101500.zip` | `filter.kicad_pcb` | automatic copy |
| `filter-backups/filter-2024-03-01_101500.zip` | `README.md` | |
| `~$parts.xlsx` | | automatic copy |
| `old/filter.kicad_pcb` | `filter.kicad_pcb` | |

## 6. Archives

- An archive is a folder in another form. The files inside follow the rules of sections 4 and 5, and an archive inside an archive is opened too.
- The path of a file inside is written with `!`: `production.zip!bom/filter.csv`.
- **Nothing is skipped silently.** There is no limit to the number of archives. An archive that would unpack to more than 500 MB, or lies more than five archives deep, isn't opened and is named: it could fill
  the computer.
- An archive with a password can't be opened and is named.

## 7. Getting the files

- A file's fingerprint is known from the commit without opening the file. So the program can tell what is new before it gets anything.
- **The program doesn't download by itself,** because every download needs d's yes. It lists what isn't on the computer, with the number of files and their size, and goes on with the rest. With `--download` it fetches them.

## 8. How a name is compared with a word list

Later steps look for words in the names of files, folders and footprints. They all do it in the same way.

- A name is cut into **pieces**: at every character that is neither a letter nor a digit, between letters and digits, and where a small letter is followed by a capital. Capitals then no longer matter.
- An entry of a list is cut in the same way. The name **holds** the entry when the entry's pieces stand next to each other in the name, in the same order.

**Why whole pieces:** a search inside words finds what isn't there. An order number C120641 has nothing to do with the size 1206.

### Examples: `words.pieces(name)` (invented)

| name | result |
|---|---|
| `PinHeader_1x05` | pin header 1 x 05 |
| `SOT23` | sot 23 |
| `filter-2024-03-01.zip` | filter 2024 03 01 zip |

### Examples: `words.holds(name, entry)` (invented)

| name | entry | result |
|---|---|---|
| `SOT-23-5` | `SOT23` | yes |
| `R0805` | `0805` | yes |
| `C120641` | `1206` | no |
| `SMDIP-4` | `DIP` | no |

## 9. What can still go wrong after this

- **The maker keeps the BOM outside the repo,** or only in a PDF. The program can't see it. The question of section 4 brings somebody to look, but only when the module has no other document.
- **A folder is recorded wrongly.** Then everything after this step is about the wrong files. Step 3 notices it when the boards differ, but not when the wrong folder holds a single board.
