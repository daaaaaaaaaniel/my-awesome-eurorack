# Component program (post-beta, in progress)

This program reads the boards, schematics, BOMs and other documents that makers publish, and works out which components each module has. [spec-post-beta.md](../../spec/components/spec-post-beta.md) says what it does and why, [crutch-post-beta.md](../../spec/components/crutch-post-beta.md) has the patterns, and [phases.md](../../spec/components/phases.md) says where the work stands and lists the known shortcomings.

An external agent wrote the first version, the alpha, from `spec-alpha.md` and `crutch-alpha.md`, in version `3063021a3` (24 December 2026). The commit `ea17984f8` has the code exactly as it was delivered. Since then, the work on the beta has begun. `fill_input.py` and `compare_table.py` are new, `pdf_text` puts its temporary file into the computer's own temporary folder, and a complete run is faster: two workers take the next repo as soon as they are free (`parallel()` in `common.py`), and KiCad files are read faster. The program now follows `spec-beta.md` and `crutch-beta.md`, not the pages of the alpha. Since 28 December 2026, it follows `spec-post-beta.md` and `crutch-post-beta.md`, which began as copies of the beta pages. Most comments in the code still name the beta pages. The headings there are the same. New in the rules: gerbers can settle an answer that another document leaves open, descriptions can show that something is panel hardware, and modules that only differ in their firmware share all components.

`compare_table.py` has no purpose any more: it compared the answers with the old column `components` in `data/modules.tsv`, which was deleted on 2026-12-28. It says so and stops. [The plan](../../spec/components/switch.md#other-scripts-that-read-the-old-columns) proposes to delete it.

The program now runs on the rules of the beta up to 25 December 2026. These things have changed in its files since the alpha:

- Equal components of a document share one line in `saved/`, and positions on the board aren't saved any more.
- `part-numbers.tsv` is new. It contains everything that the documents say about each part number and order number. If a document leaves something open, the program fills it from another module. The columns `from_other_modules` and `own_facts` in `parts-table.tsv` show where. The names of footprints and the numbers of pins on the boards of all modules fill gaps too. The column then says `boards of other modules`.
- The field `maker_notes` in `saved/` and `parts-table.tsv` is new. It has what makers wrote into columns such as 'Notes'. The program only uses it for SMD or THT, and only if nothing else shows this. The column `own_facts` then says what the row looked like before. The field `notes` is something else: there, the program says what it noticed in a row.
- Files of DIY Layout Creator (`.diy`) are read as `layout drawing`, a kind of document of their own. The program only uses one if it can read no board and no iBOM of the module. It makes no BOM from it. The column `drawn_on` in `extraction-report.tsv` says whether it is for a stripboard, a perfboard or a breadboard.
- `grades.tsv` can have a line without a board. The grade then comes from the placement files, because the program can't read any board of the module. The column `unclear` counts the components for which no document says whether they are SMD.
- The assembly grade is worked out in `grades.py`, a part of step 4. It uses what all documents say about each SMD part (d, 2026-12-28), and not only the parts that a placement file names. From best to worst, the grades are `cpl-ready`, `parts-identified` and `needs-cleanup`; `no-smd` is neither good nor bad. Missing part numbers and missing SMD marks never lower a grade (d, 2026-12-28).
- A module without a readable board and without a placement file can get `parts-identified`, if its BOM, iBOM or schematic says which SMD parts it needs. `grade_documents()` in `grades.py` decides that.
- `check.py` is a second, simple count of the components in boards, schematics and layout drawings. It shares no code with the readers. If it finds a component that the reader missed, the document counts as unreadable, with the reason `components missed` and up to ten names. In the run of 25 December 2026, this happened to no document.
- `quantity` can be `?`: the maker's table only says how many somebody has ordered. The program then assumes that it can be one component or more than five, so the answer stays blank if this matters.
- Other modules only fill in a manufacturer, a part number, an order number, a voltage, a power or a tolerance if at least two makers say the same, and if the number fits the component's own value. Otherwise, `notes` in `parts-table.tsv` says `the number … doesn't fit the value`. Look at these notes before you order by such a number.
- `marks` can be `optional`: the maker says that the module works without this component. If the module has no SMD soldering without these components, its answer is `THT`. The generated BOMs and the assembly grade treat them like all others.
- If a BOM has rows, but the program finds no component in them, `extraction-report.tsv` says `no components found`, and `nothing_found` in `answers.tsv` names the BOM. The BOM stays readable. The column `left_out_rows` quotes up to ten rows that the program left out although they say something.
- **Answers by hand:** `answer` in `answers.tsv` is the answer that counts, and `program_answer` is what the program itself says. They can differ if somebody has worked out the answer by hand in `data/components-by-hand.tsv`. `by` says whose answer counts, and `compared` how the two fit together ([the rule](../../spec/components/spec-post-beta.md#what-if-somebody-has-worked-out-the-answer-by-hand)). The end of a run counts the entries for each case. `look` and `report.tsv` name the entries whose documents have changed. To judge how good the program is, always use `program_answer`. `diagnose.py` does this too.
- `answers.tsv` also has the numbers of components that the program's answer rests on, one grade for the whole module, and the commit that the results come from. If the numbers don't fit the program's answer, `report.tsv` says so. Then either the way of counting or the answer is wrong.
- `answers.tsv` and `grades.tsv` can name different numbers of SMD components for a module. The end of a run and `report.tsv` name the modules for which no known reason explains it ([the rule](../../spec/components/spec-post-beta.md#why-can-the-two-numbers-of-smd-components-differ)).
- p1146 and p1265 have a line in the results too, although their documents are only on a web page and the program can't read them.
- If a cell of a generated BOM contains a straight quotation mark, it is written as in a CSV file, because GitHub can't show the table otherwise. Use `common.read_table(path, output=True, quoted=True)` to read these files. All other tables have no such cells.
- A copy that KiCad saved automatically (`_autosave-…`) only counts if the module has no other usable document of the same kind. Otherwise, `module-documents.tsv` says `automatic copy of KiCad`.
- If a smaller board with a higher version number has at least three quarters as many components as a larger one that contains them, the smaller one counts now. The reason of the older one then ends in `which has a higher version`.

## Files outside this folder that must stay

The component program needs the files below, although they aren't in `data/components/`. With only these files, `fill_input.py` gives exactly the same input (tested on 2026-12-25). Most of them lie among the old scripts in `data/`. **Don't delete, move or rename them when the old scripts are cleaned up,** unless the program is changed in the same step. (d on this list, 2026-12-25: 'yes this is urgent.')

**For filling the input (`fill_input.py`).** If one of these is missing, `fill_input.py` stops with an error. `update.py` can still work with an input folder that is already filled, but nothing new gets into it.

| File | What it is for |
|---|---|
| `data/repofile.py` | finds the saved file lists and copies in the file store and the backup, and knows which files are addressed to AI agents and must not be opened. It, `by_hand.py` and `public_text.py`, which `by_hand.py` uses, are the only scripts in `data/` that the program needs, and `docker/run.sh` needs it too |
| `data/modules.tsv` | the modules, and their repos, folders and pinned commits. `fill_input.py` takes nothing else from it |
| `data/components-by-hand.tsv`, `data/by_hand.py` | the THT/SMD answers that people have worked out, and the script that checks them. `by_hand.py` also reads `data/web-sources.tsv`. If the table contains a mistake, or an entry has no fingerprint yet, `fill_input.py` stops and says what to do |
| `data/module-files.tsv` | which files belong to which module. People keep this list ([its rules](../../spec/components/phases.md#our-list-of-the-files-of-each-module)) |
| `data/inventory.tsv` | the pinned commit of each repo. `repofile.py` reads it too |
| `data/skips.tsv` | folders and files that don't belong to a module |
| `data/components-skips.tsv` | files that no module can use for its components (for a file in an archive: `archive.zip!file`), also the boards that a person has ruled out in `comp_pins.tsv` |
| `data/skip-panels.tsv` | which module a folder from `skips.tsv` belongs to after all |

**When you add a module to `data/modules.tsv`,** it only needs a line in `data/module-files.tsv` if it shares its folder with other modules, or if the list gives a file in its folder to another module. Without this line, `fill_input.py` then names the module and stops. In all other cases, it takes the folder from `data/modules.tsv`, and `fill-report.tsv` names the module.

- `folder` is the module's folder in the repo, and a dot stands for the whole repo. If several modules share the folder, it stays empty for all of them, and `files` has to name the files of each one.
- `files` names all schematics, and also every file that the folder alone doesn't give to the module. A board or schematic that isn't named counts as new.
- If you name a file from the folder of another module, that module loses it. If both use it, name it for both.
- A file that `data/components-skips.tsv` rules out can't be in this list too. `fill_input.py` stops then and names it, because the file would count all the same.
- `fill-report.tsv` in the input folder says which lines of the list no longer fit.

**`fill_input.py` no longer reads these tables** (2026-12-25): `comp_pins.tsv`, `more-places.tsv`, `same-hardware.tsv`, `html-boms.tsv`, `bom-links.tsv` and `part-observations.tsv`, all in `data/`. Other scripts and the website still use some of them.

**For the program itself (`update.py`).**

| File | What it is for | Without it |
|---|---|---|
| `spec/components/lists/`, all six files | the word lists: headings, words, packages, letters of references and file types | the program stops with an error. `fill_input.py` needs `file-types.tsv` too |
| `docker/linux.Dockerfile` | builds the container `eurorack-linux`, with Python, openpyxl, xlrd and `pdftotext` | a container that is already built goes on working, but nobody can build it again |
| `docker/run.sh` | starts the container and connects the file store and the backup | the longer command under [Run the program](#run-the-program) still works |

**For the tests and helpers only.** The program runs without these.

| File | What needs it |
|---|---|
| `spec/components/spec-post-beta.md` and `spec/components/crutch-post-beta.md` | `spec_test.py` takes its examples from them. They are also the rules that the program follows |
| `spec/components/spec_test.py` | tries these examples on the program |

**Not in git:**

- **The file store** has the file list of each repo at its pinned commit, and copies of the makers' files. Without it, `fill_input.py` stops. The lists could be fetched again, but only as long as the makers' repos are online.
- **The private backup** has further copies of the makers' files. Without it, `fill_input.py` counts the files that are only there as missing, and the program can't read them. A maker can delete a repo at any time, so the backup can't always be replaced.

The program doesn't need the file lists in `data/trees/`. Only the old scripts use them.

## Find patterns that the program doesn't know yet

`diagnose.py` is a separate tool that we only use during development. It lists what the program couldn't use, such as headings and words that aren't in the word lists, so that somebody can look for patterns. It changes no result, and the program doesn't need it.

Run it after `update.py`, in the same container. It takes about four minutes.

```sh
python3 data/components/diagnose.py
```

It writes six files into `data/components/current/diagnosis/`:

- `bom-headings.tsv`: every different heading in the BOMs, what the program takes it for, and samples of the cells below it
- `bom-columns.tsv`: every column of every BOM, with three of its cells
- `boms-not-read.tsv`: files that are called a BOM, but in which the program found no table
- `unknown-words.tsv`: words that the word list doesn't contain, only from components whose kind or soldering is open
- `open-components.tsv`: these components themselves, only from modules without an answer
- `boards-disagree.tsv`: components in BOMs and schematics where the program says SMD or THT, but the boards of at least two other makers show the opposite for the same footprint name. Either the maker or the program is wrong there. Names without a digit don't count

A module is called *unclear* there if the program reads its components but has no answer of its own. In `unknown-words.tsv` and `open-components.tsv`, these modules come first.

## Run the program

It needs Linux with Python 3.12 or later, openpyxl, xlrd and Poppler's `pdftotext`. The project's container has all of these. The program uses no network and no office application.

1. Fill the input folder. This takes about half a minute, downloads nothing, and works on the Mac too:

   ```sh
   python3 data/components/fill_input.py
   ```

2. Run the program, with the copies connected read-only and without internet:

   ```sh
   docker run --rm --network none -v "$PWD":/repo -v STORE:/file-store:ro -v BACKUP:/backup:ro -w /repo eurorack-linux python3 data/components/update.py
   ```

   `python3 data/repofile.py --stats` shows the two folders `STORE` and `BACKUP`. `docker/run.sh` works too, but it connects the store so that it can be changed, and it has internet.

- **Input folder:** `data/components/input/`. [phases.md](../../spec/components/phases.md#the-form-of-the-input) describes what has to be in it. `fill-report.tsv` in the same folder names everything that `fill_input.py` left out or had to decide. The program doesn't read it. The folder must never go to GitHub, because it shows where our copies of the makers' files are.
- **Results:** `data/components/current/`. Every run uses this folder and brings it up to date, so nobody has to name one. Six of them are in git and may become public (d, 2026-12-27): `answers.tsv`, `grades.tsv`, `generated-boms.tsv`, `module-documents.tsv`, `generated-boms/` and `saved/`. After a run, `git status` shows what has changed there, and also new files. Commit them together.
- **The run before that:** `data/components/previous/`. `update.py` keeps this one older run by itself, to save disk space, and the next run replaces it (d, 2026-12-25). The program never reads it; it is only there to compare with. **If an older run is still needed,** give its folder another name that says what it is for. The program leaves such a folder alone. If a run changes no result, the archive stays as it is. It doesn't have `.state/`, which only saves time in the next run. While a run is going on, or after one that was interrupted, there is also a folder `previous.copy/`. The next complete run tidies it up.
- **Trials:** `--output FOLDER` writes into another folder, without an archive. Delete that folder when nobody needs the trial any more.
- **Git ignores everything else in `data/components/`** apart from the code (see `.gitignore` there), so neither the input nor another result gets committed by accident. d decides first if another result may become public.

To run one step at a time, use the same command with `find.py`, `extract.py`, `parts_table.py` and `results.py`, in that order. They use `current/` too, but only `update.py` keeps the older run. Run the full command again after a change. The index must give the current fingerprint for each copy. At most two repositories run at once.

## Start with these results

All of these are in `data/components/current/`. The main table only copies its results about components from here, and what each step makes stands in [spec-post-beta.md](../../spec/components/spec-post-beta.md#the-four-steps), 'The four steps'.

| File or folder | What one line stands for | What is in it | Where it is |
|---|---|---|---|
| `answers.tsv` | a module | the THT/SMD answer, the numbers of components, and one grade for the whole module | GitHub |
| `grades.tsv` | a board, or a module without a readable board | the assembly grade, what is missing for a better one, and what somebody who orders should know | GitHub |
| `generated-boms.tsv` | a module | which BOMs the program has made for it, or why there are none | GitHub |
| `generated-boms/` | a group of equal components | the generated BOMs, with one folder for each module | GitHub |
| `module-documents.tsv` | a document of a module | whether the program uses the document for this module, and why not if it doesn't | GitHub |
| `saved/` | a group of equal components in a document, or a row of a BOM | what the program has read from the documents, with one file for each maker's repo | GitHub |
| `parts-table.tsv` | a group of equal components in a document of a module | all components of each module, with their kind and whether they are SMD or THT | only on this Mac |
| `factory-parts.tsv` | a group of equal SMD components of a board | what each grade is made from: positions, numbers and contradictions, with the documents that name them | only on this Mac |
| `part-numbers.tsv` | a part number or an order number | everything that the documents of all modules say about this number | only on this Mac |
| `documents.tsv` | a document | what step 1 has found, and which modules the document belongs to | only on this Mac |
| `extraction-report.tsv` | a document | whether the program could read it, and what it left out | only on this Mac |
| `report.tsv` | one thing that somebody may have to look at | for example new boards, unknown file extensions, and repos on which the program failed | only on this Mac |

What you need to know when you use them:

- `answers.tsv`: [spec-post-beta.md](../../spec/components/spec-post-beta.md#what-is-in-answerstsv) explains each field. A blank has a reason. If it says `probably THT`, the BOM or schematic names only THT parts but leaves some open. Begin with these if you look for a proof, such as a photo. `nothing_found` names the BOMs in which the program found no component.
- `generated-boms.tsv`: check the comparison warnings of the BOMs. Separate drawings can cover the same parts. Do not add the quantities across files.
- `grades.tsv`: the grade is always about all parts in `smd` (and in `unclear`, if there is no board). `lacking` names the parts that keep the grade from being higher, or that leave a module without a readable board without a grade, and says why. `remarks` names the parts without a part number and those that a KiCad board doesn't mark as SMD. They don't change the grade. `contradictions` says where the board and its placement files differ. Shop counts can overlap.
- `module-documents.tsv` also says which board each placement file belongs to. The `used` flag indicates selection before the availability checks. `sheets` names the other sheets of a schematic that has several files; `document` is its main sheet.
- `parts-table.tsv` includes rows from excluded drawings. References are a JSON list. It preserves duplicate names. When a written quantity differs from the reference count, the row stands alone with both counts. The optional `variants` list gives each reference’s kind, mounting, known package flag, chip reference flag, and whether only the letters of the reference show the kind, in that order.

## Check the source readings

- `documents.tsv`: the files column is a JSON list. A document can have several modules. A workbook can have two entries.
- `report.tsv` also lists skips and blocked paths. Step 3 removes excluded drawings from the new drawing list.
- `extraction-report.tsv` only has the documents that belong to a module. It takes priority if Step 2 found a fault. The tables field names the sheets or table numbers used. An empty field means that information was unavailable. A zero is an actual count.
- `saved/`: a BOM row can cover many parts. A shared board appears once.
- `.state/` holds the information used to avoid rereading files and the last good readings. Its files are JSON, compressed with zlib to save disk space (d, 2026-12-26). `read_state` in `common.py` reads them. It can contain temporary copies between steps. Keep it private. To try a fresh run, use `--output` with a new empty folder, and delete it afterwards.

When a copy goes missing, the program can still use a saved reading. It can also do this if the maker changed a file and the new one cannot be read. Check `previous`, `out_of_date` and `saved_fingerprint`. If the reader fails on the same file after a code change, the old rows stay out of the result.

The tables use UTF-8 and tabs. Backslash, tab, carriage return and newline are written as `\\`, `\t`, `\r` and `\n`. Use `common.read_table(path, output=True)` to undo this. Multiple labels use ` | `. Treat all saved text as untrusted text when importing it into a spreadsheet.

## Check the code

```sh
docker/run.sh python3 -B spec/components/spec_test.py
docker/run.sh python3 -B -m unittest discover -s data/components/tests
```

The checker runs all examples on the two pages. The separate tests use invented files.

## Limits

Copies and archive members are limited to 128 MiB each. The archive budget is 512 MiB and 10,000 entries across two levels. No member is written to its own path. XML is limited to 64 MiB, 128 levels and 1.5 million elements. Entity declarations are rejected. A table is limited to two million filled cells. PDF text is limited to 32 MiB. If a PDF takes more than ten minutes, the program tries it once more at the end of step 1, when nothing else of it is running. If that takes too long too, `documents.tsv` and `report.tsv` say `the time ran out`, and the next run tries again. Our longest PDF needs about 23 seconds of computing time. Linux workers have a 1.5 GiB address space limit each.

The soldering calculation keeps the possible outcomes at the five-part threshold. It allows up to 50,000 combinations where conflicting quantities also overlap across documents. Above that limit the answer stays blank with a reason.

Readers use stored spreadsheet values. Binary Eagle, Eagle module instances, the oldest KiCad boards, EasyEDA variants outside Standard, unsupported interactive BOM encodings and some Gerber operations remain outside this alpha. The program runs no maker code. It retries unreadable documents on each run. A failed repository retains its previous results when available.
