# Step 1: finding the documents

This step decides for each file of a module whether the file is opened. The step looks only at names and fingerprints, never inside a file.

**The step needs** the modules with repo and folder (`data/modules.tsv`), the commit each repo is pinned to (`data/inventory.tsv`), the folders that were set aside (`data/skips.tsv`), and the list of a repo's files at that commit with their fingerprints
(`data/repofile.py`).

**What must be true at the end.** If a rule below breaks one of these, the rule is wrong:

1. Every file of the module that could name components is opened, or the reason why not is saved.
2. No file of another module is opened for this module.
3. The same commit always gives the same treatments.

# Which files belong to a module

**Code:** `documents.of_module`

Every module has a recorded folder; for a module at the top of the repo, that is the whole repo. A folder can also be recorded as set aside.

| When | The file belongs to | Why |
|---|---|---|
| the nearest recorded folder above the file is the folder of one or more modules | those modules | a module inside another module's folder keeps its files for itself. A folder that nobody has recorded belongs to the module around it, because leaving it out could hide a document |
| anything else | no module | no recorded folder is above the file, or the nearest one was set aside |

A document that a recorded decision names for a module belongs to that module as well. Links to other repos (git submodules) aren't followed, and raise a question.

### Examples: `documents.of_module(path, folders, set_aside)` (invented)

`folders` are written as `module=folder`, `.` is the top of the repo.

| path | folders | set_aside | result |
|---|---|---|---|
| `vca/bom.csv` | `p9001=.` | | p9001 |
| `vca/bom.csv` | `p9001=. ; p9002=vca` | | p9002 |
| `vca/bom.csv` | `p9002=vca ; p9003=vca` | | p9002 p9003 |
| `test/bom.csv` | `p9001=.` | `test` | |
| `readme.txt` | `p9002=vca` | | |

# What happens to a file

**Code:** `documents.treatment`

## Names: what may happen to a file

| Name | Meaning |
|---|---|
| `drawing` | opened. The file comes from a drawing program |
| `look inside` | opened, because only the contents show whether the file is a document |
| `archive` | unpacked. The files inside are treated like files in a folder |
| `transcript` | the transcript of the file is opened in place of the file |
| `needs a transcript` | not opened. A script can't use the file, but an agent can copy a BOM from the file |
| `can't open yet` | not opened. The file comes from a drawing or packing program that this program doesn't know |
| `picture` | not opened |
| `no document` | not opened. Files of this type can't name a module's components, such as program code or sound |
| `not known` | not opened. The file's ending isn't in `lists/file-types.tsv` |
| `automatic copy` | not opened. A program made the file from another file of the module |
| `same as another` | not opened. Another file of the module has the same fingerprint |
| `for AI agents` | never opened |

## The choice

| When | Treatment | Why |
|---|---|---|
| `data/repofile.py` says that the file is addressed to AI agents | `for AI agents` | such a file holds instructions, and nobody opens one, not even to see what it is (d, 2026-12-22) |
| the file is an automatic copy, by `documents.is_copy` | `automatic copy` | |
| another file of the module has the same fingerprint, and its path is shorter, or equally long and earlier in the alphabet | `same as another` | the file says nothing new |
| a transcript of the file is recorded | `transcript` | |
| the name has a form from the table of `documents.is_copy`, but the original isn't there | the treatment that `lists/file-types.tsv` gives to the ending of the original | the copy may be the only one (d, 2026-09-28) |
| the file's ending is in `lists/file-types.tsv` | the treatment in `lists/file-types.tsv` | an ending only says whether to open a file. The contents say what the file is, because makers choose names freely |
| anything else | `not known` | |

The report names the files that are `not known`, so that somebody can add their ending to `lists/file-types.tsv`.

### Examples: `documents.treatment(path)` (invented)

Only by the ending, as if there were no other files.

| path | result |
|---|---|
| `hardware/filter.kicad_pcb` | drawing |
| `Filter v2.BRD` | drawing |
| `docs/what to buy.xlsx` | look inside |
| `production/filter.zip` | archive |
| `docs/build guide.pdf` | needs a transcript |
| `photos/front.jpg` | picture |
| `hardware/filter.newcad` | not known |

# Automatic copies

**Code:** `documents.is_copy`

Programs save copies of a file by themselves. The rule compares the file's name with the names of the module's other files. The second column names the **original**. A file is an automatic copy when its original is one of the module's files.

| When the file's name has this form | The original is | Why |
|---|---|---|
| `~$<name>` or `.~lock.<name>#` | none needed: the file is always an automatic copy | it is an office program's note that `<name>` is open, and never holds the contents |
| `_autosave-<name>` | `<name>` | KiCad writes it while somebody works |
| `<name>-bak` | `<name>` | KiCad writes it when a file is saved |
| `<project>-<date>_<time>.zip` in a folder `<project>-backups` | any file called `<project>` with the treatment `drawing` | KiCad writes it now and then |
| `<name>.b#<number>` | `<name>.brd` | Eagle writes it when a board is saved |
| `<name>.s#<number>` | `<name>.sch` | Eagle writes it when a schematic is saved |
| anything else | none: the file is no automatic copy | copies that a person made, such as a folder `old`, are compared by their contents in [step 3](counting.md) |

### Examples: `documents.is_copy(path, other_files)` (invented)

| path | other_files | result |
|---|---|---|
| `_autosave-filter.kicad_pcb` | `filter.kicad_pcb` | yes |
| `_autosave-filter.kicad_pcb` | `README.md` | no |
| `filter-backups/filter-2024-03-01_101500.zip` | `filter.kicad_pcb` | yes |
| `filter-backups/filter-2024-03-01_101500.zip` | `README.md` | no |
| `~$parts.xlsx` | | yes |
| `old/filter.kicad_pcb` | `filter.kicad_pcb` | no |

# Archives

**Code:** `documents.unpack`

The files inside an archive follow all rules of this page. The path of a file inside an archive is written with `!`: `production.zip!bom/filter.csv`.

| When | What happens | Why |
|---|---|---|
| the archive needs a password, or is damaged | the archive isn't opened, and its state says so | |
| the archive would unpack to more than 500 MB, or lies more than five archives deep | the archive isn't opened, and its state says so | such an archive could fill the computer |
| anything else | the archive is opened | |

# Getting the files

**Code:** `documents.fetch`

| When | What happens | Why |
|---|---|---|
| the file is on the computer | the file is used | |
| the program was started with `--download` | the file is downloaded | |
| anything else | the report names the file and its size, and the program goes on with the other files | every download needs d's yes |

# What this step doesn't notice

- Documents outside the pinned commit: other branches, releases, the maker's website.
- A module's folder that was recorded wrongly.
