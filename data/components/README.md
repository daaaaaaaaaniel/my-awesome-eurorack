# Component program (beta, in progress)

This program reads the boards, schematics, BOMs and other documents that makers publish, and works out which components each module has. [spec-beta.md](../../spec/components/spec-beta.md) says what it does and why, [crutch-beta.md](../../spec/components/crutch-beta.md) has the patterns, and [phases.md](../../spec/components/phases.md) says where the work stands and lists the known shortcomings.

An external agent wrote the first version, the alpha, from `spec-alpha.md` and `crutch-alpha.md`, in version `3063021a3` (24 December 2026). The commit `ea17984f8` has the code exactly as it was delivered. Since then, the work on the beta has begun. `fill_input.py` and `compare_table.py` are new, `pdf_text` puts its temporary file into the computer's own temporary folder, and a complete run is faster: two workers take the next repo as soon as they are free (`parallel()` in `common.py`), and KiCad files are read faster. The program now follows `spec-beta.md` and `crutch-beta.md`, not the pages of the alpha. New in the rules: gerbers can settle an answer that another document leaves open, descriptions can show that something is panel hardware, and modules that only differ in their firmware share all components.

`compare_table.py` compares the answers with `components` in `data/modules.tsv` and writes every difference to `differences.tsv`. It changes nothing in the table.

## Run the program

It needs Linux with Python 3.12 or later, openpyxl, xlrd and Poppler's `pdftotext`. The project's container has all of these. The program uses no network and no office application.

1. Fill the input folder. This takes about half a minute, downloads nothing, and works on the Mac too:

   ```sh
   python3 data/components/fill_input.py
   ```

2. Run the program, with the copies connected read-only and without internet:

   ```sh
   docker run --rm --network none -v "$PWD":/repo -v STORE:/file-store:ro -v BACKUP:/backup:ro -w /repo eurorack-linux python3 data/components/update.py --input data/components/input --output data/components
   ```

   `python3 data/repofile.py --stats` shows the two folders `STORE` and `BACKUP`. `docker/run.sh` works too, but it connects the store so that it can be changed, and it has internet.

- **Input folder:** `data/components/input/`. [phases.md](../../spec/components/phases.md#the-form-of-the-input) describes what has to be in it. `fill-report.tsv` in the same folder names everything that `fill_input.py` left out or had to decide. The program doesn't read it. The folder must never go to GitHub, because it shows where our copies of the makers' files are.
- **Output folder:** `data/components/`, beside the code. d decides first which results may be pushed.
- **Git ignores everything in `data/components/` except the code** (see `.gitignore` there), so neither the input nor a result gets committed by accident.

To run one step at a time, use the same command with `find.py`, `extract.py`, `parts_table.py` and `results.py`, in that order. Keep the same private output folder. Run the full command again after a change. The index must give the current fingerprint for each copy. At most two repositories run at once.

## Start with these results

- `answers.tsv` gives the soldering answer and its sources. A blank has a reason.
- `generated-boms.tsv` lists the BOMs made by this program in `generated-boms/<module>/`. Check their comparison warnings. Separate drawings can cover the same parts. Do not add the quantities across files.
- `grades.tsv` gives a grade for each selected board. The `smd` count covers all eligible parts. The `graded` count covers the parts considered for identification. A matched placement file can narrow that set. Shop counts can overlap.
- `module-documents.tsv` records every selection decision and placement assignment. The `used` flag indicates selection before the availability checks.
- `parts-table.tsv` includes rows from excluded drawings. References are a JSON list. It preserves duplicate names. When a written quantity differs from the reference count, the row stands alone with both counts. The optional `variants` list gives each reference’s kind, mounting, known package flag and chip reference flag in that order.

## Check the source readings

- `documents.tsv` records what Step 1 found. The files column is a JSON list. A document can have several modules. A workbook can have two entries.
- `report.tsv` lists new and unassigned drawings, skips, blocked paths, unknown extensions and repository failures. Step 3 removes excluded drawings from the new drawing list.
- `extraction-report.tsv` gives the outcome for each assigned entry. It takes priority if Step 2 found a fault. The tables field names the sheets or table numbers used. An empty field means that information was unavailable. A zero is an actual count.
- `saved/` holds one file per repository. Each row comes from one source. A BOM row can cover many parts. A shared board appears once.
- `.state/` holds the information used to avoid rereading files and the last good readings. It can contain temporary copies between steps. Keep it private. To try a fresh run, choose a new empty output folder.

When a copy goes missing, the program can still use a saved reading. It can also do this if the maker changed a file and the new one cannot be read. Check `previous`, `out_of_date` and `saved_fingerprint`. If the reader fails on the same file after a code change, the old rows stay out of the result.

The tables use UTF-8 and tabs. Backslash, tab, carriage return and newline are written as `\\`, `\t`, `\r` and `\n`. Use `common.read_table(path, output=True)` to undo this. Multiple labels use ` | `. Treat all saved text as untrusted text when importing it into a spreadsheet.

## Check the code

```sh
docker/run.sh python3 -B spec/components/spec_test.py
docker/run.sh python3 -B -m unittest discover -s data/components/tests
```

The checker runs all nine example groups on the two pages. The separate tests use invented files.

## Limits

Copies and archive members are limited to 128 MiB each. The archive budget is 512 MiB and 10,000 entries across two levels. No member is written to its own path. XML is limited to 64 MiB, 128 levels and 1.5 million elements. Entity declarations are rejected. A table is limited to two million filled cells. PDF text is limited to 32 MiB and conversion to 40 seconds per file. Linux workers have a 1.5 GiB address space limit each.

The soldering calculation keeps the possible outcomes at the five-part threshold. It allows up to 50,000 combinations where conflicting quantities also overlap across documents. Above that limit the answer stays blank with a reason.

Readers use stored spreadsheet values. Binary Eagle, Eagle module instances, the oldest KiCad boards, EasyEDA variants outside Standard, unsupported interactive BOM encodings and some Gerber operations remain outside this alpha. The program runs no maker code. It retries unreadable documents on each run. A failed repository retains its previous results when available.
