# Updating

This page says when something is done again, what starts it, and what happens to an answer that would change. The words are explained in [overview.md](overview.md).

## 1. What must be true

1. Everything that is saved fits the documents, scripts, lists and decisions as they are now, or the program says what doesn't.
2. Nothing is done again without a reason.
3. Nobody has to remember to start it.
4. An answer that people rely on doesn't change unseen.

## 2. What could go wrong

| What could go wrong | What prevents it |
|---|---|
| A rule is changed, and old results stay | each result remembers what it was made from, including the rules (section 3) |
| Somebody forgets to raise a version number | there are none; a fingerprint changes by itself (section 3) |
| One result is updated and another isn't | one program does all of them, and building the main table starts it (section 4) |
| The program is broken off halfway | what was finished is complete; the rest is still due (section 5) |
| A file can't be fetched for a day, and a good result becomes blank | what was saved stays (section 5) |
| A mistake in a script changes many answers at once | the new answers are provisional (section 6) |

## 3. The rule

**Something is done again when what it was made from has changed, and only then.**

| Made | From |
|---|---|
| the saved components of a document | the document; the script and lists for its kind; the recorded decisions about it |
| which documents count for a module | the saved components of its documents; the script and lists for counting; the recorded decisions |
| a result of a module | the saved components of the documents this result uses; which of them count; the script and lists for this result; the recorded decisions |

- For each thing that was made, the program saves one fingerprint of everything it was made from, in `data/components/made.tsv`: `module`, `what` (`counting`, `answer`, `parts table`, `generated BOM` or `assembly grade`), `made_from`. For documents it is in
  `documents.tsv`.
- **A change that makes no difference stops there.** When a document is extracted again and the same components come out, nothing after it is done again.
- **A changed remark in a script counts as a change too.** The program can't tell whether a change matters. Doing it again shows that it doesn't.

**Example (invented):** a maker corrects a typing mistake in the BOM. The BOM has another fingerprint and is extracted again. Board and schematic haven't, so nobody opens them. The parts table shows the BOM, so its lines are replaced. The THT/SMD answer came from the board and stays.

## 4. What starts it

`python3 data/components/update.py` does everything that is due.

| Started by | For |
|---|---|
| `data/generate.py`, whenever it builds the main table | all modules |
| the program that adds modules to the table | the new modules |
| a person or an agent, with `--ids=p1,p2` | those modules |

`--check` says what is due and changes nothing. The program doesn't watch GitHub: it uses the commits recorded in `data/inventory.tsv`. When somebody records a newer commit, the changed files have other fingerprints, and that starts the rest.

## 5. The order, and what happens when something fails

1. The examples of this specification are tried ([tests.md](tests.md)). If one fails, the program stops before it changes anything.
2. For each repo: find the documents, and extract those that are due. Repos don't depend on each other.
3. For each module: counting, then the results that are due.
4. The program lists what changed, what is provisional, what failed and which questions are open.

| What fails | What happens |
|---|---|
| A new version of a document can't be fetched or opened | the components of the old version stay, with the old fingerprint. `problem` says that a newer one couldn't be opened. It is tried again next time |
| A document that was never extracted can't be opened | `not opened` |
| A script stops with an error | the same for this document, with the error as the problem. The other documents go on |
| The repo is gone | what was saved stays, and the program names the repo |
| The program is broken off | a file is written under another name and put in place when it is complete. What isn't done is still due |

**The program ends with** 0 when all went well, 1 when something failed that is in its list, 2 when it stopped before changing anything. The main table is built after 0 and 1, not after 2.

**A document that is no longer in the commit** is removed with its components, and what depended on it is done again. Git keeps the old state.

## 6. When a THT/SMD answer would change

The new answer is **provisional** until the difference has been explained (d, 2026-12-23).

1. The program adds a line to `data/components/provisional.tsv`. The main table and the website keep the current answer and its evidence.
2. An agent opens the maker's document and finds out which answer is right under the rules. If the rules don't settle it, the question goes to d.
3. The agent records the outcome with its reason. `improvement`: the next update puts the new answer in place. `mistake`: the current answer stays, the script or list is corrected, and the case becomes an example in this specification. When it can't be corrected now, the right answer is
   recorded as a decision.

| Column | Meaning |
|---|---|
| `module`, `current`, `new` | both answers; `blank` for a blank one |
| `new_evidence` | the evidence for the new one |
| `cause` | which document, script, list or decision changed |
| `outcome` | blank while it is open; `improvement`, `mistake`, or `gone` when the new answer became the same as the current one |
| `reason`, `by` | why, and who found out |

- **Why a table of its own:** it is about a few modules at a time, and nobody should take a provisional answer for the answer.
- **The line stays** as a record. While it is open, it always shows the newest new answer.
- **From blank to an answer** is a change too. A module that is new in the table has no current answer: its first one is written at once, and whoever adds the module looks at it.
- **When only the evidence changes,** it is replaced at once and the module is listed.
- **An answer given by a person or an agent** is never replaced by the program. A difference is listed.

The other results aren't judgements but show what the documents say. They have no provisional state. What changed in them is listed, and git shows it line by line.

## 7. Questions

`data/components/questions.tsv` lists everything that waits for a recorded decision: `module`, `repo`, `path`, `question`, `what_waits`. The program writes it anew each time, so a question disappears when it is answered or no longer comes up.

**A decision about what is in a document** is made for one version of it and records the fingerprint. When the document changes, the decision is still used, and the question 'does this still hold?' is raised. A transcript isn't used any more, because it is a copy of the old version.

## 8. What can still go wrong after this

- **Questions pile up** and nobody answers them. The affected results stay as they were or blank. The list says what waits for each question, so that the important ones can go first.
- **Somebody records an improvement without looking.** The reason and the name are there, so it can be found.
