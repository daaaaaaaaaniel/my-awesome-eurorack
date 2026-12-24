# Updating

This page says when something is done again, what starts it, what happens when it fails, and what happens to an answer that would change.

**What must be true.** If a rule below breaks one of these, the rule is wrong:

1. Everything saved fits the documents, scripts, word lists and decisions as they are now, or the report says what doesn't.
2. Nothing is done again without a reason.
3. Nobody has to remember to start it.
4. An answer that people rely on doesn't change unseen.

# What everything is made from

**Code:** `update.MADE_FROM`

| Made | From |
|---|---|
| the saved components of a document | the document; the scripts, word lists and recorded decisions that step 2 uses for this kind of document |
| the lines of a module in `counting.tsv` | the saved components of the module's documents; the scripts, word lists and recorded decisions that step 3 uses |
| a result of a module | the lines of the module in `counting.tsv`; the saved components that the result uses; the scripts, word lists and recorded decisions that the result uses |

# When something is made again

**Code:** `update.due`

For each thing in the column 'Made', the program saves one fingerprint of everything in the column 'From'. For the saved components of a document, the fingerprint is in `documents.tsv`. For everything else, the fingerprint is in `data/components/made.tsv`: `module`; `what` (`counting`, or the name of the result); `made_from` (the fingerprint).

| When | Then | Why |
|---|---|---|
| no fingerprint is saved, or the saved fingerprint differs from today's | the thing is made again | |
| anything else | the thing stays as it is | |

- **A change without an effect stops early.** When a document is extracted again and the saved components are the same as before, step 3 and the results aren't made again.
- **A changed remark in a script counts as a change too.** The program can't tell whether a change in a script matters.
- **There are no version numbers.** **Why:** somebody would have to know what a change affects, and remember to raise the number.

**Example (invented):** a maker corrects a typing mistake in the BOM. The BOM has another fingerprint and is extracted again; board and schematic aren't opened. The parts table shows the BOM, so its lines are made again. The THT/SMD answer came from the board and stays.

# Running the program

**Code:** `update.main`

`python3 data/components/update.py` makes everything that `update.due` finds. `data/generate.py` starts the program whenever `data/generate.py` builds the main table (`eurorack-open-source.csv`). `data/commit_chunk.py` starts it for new modules, and a person or an agent can start it by hand. The program doesn't watch GitHub: when somebody records a newer commit in
`data/inventory.tsv`, the changed files have other fingerprints, and `update.due` finds them.

| Option | It does |
|---|---|
| `--ids=p1,p2` or `--repo=owner/name` | only these modules |
| `--check` | says what is due, and changes nothing |
| `--download` | also fetches files that aren't on the computer |
| `--jobs=4` | works on four repos at the same time. Without `--jobs`: two |

**The order:** the examples of these pages are tried. Then, for each repo in a process of its own, documents are found and extracted. Then, for each module, step 3 and the results are made. At the end the program prints the **report**: what changed, what is provisional, what failed, which questions are open, and everything that the rules on other pages want in the report.

**Why a process for each repo:** an error in one can't harm another, and nothing remembered from one module reaches the next.

| When | Exit code | The main table |
|---|---|---|
| an example fails, or `decisions.load` stopped the program | 2. No file was changed | isn't built |
| a rule of `update.failed` was used | 1 | is built |
| anything else | 0 | is built |

# When something fails

**Code:** `update.failed`

| When | What happens | Why |
|---|---|---|
| the repo is gone from GitHub | everything saved for the repo stays, and the report names the repo | |
| the document is no longer in the pinned commit | the document and its components are removed from the saved files. Git keeps the old state | the maker removed the document |
| the document was extracted before, and now can't be fetched or opened, or a script stops with an error | the components and the fingerprint of the old version stay, and `problem` says what failed. The next run tries again | a file that can't be fetched for a day must not make a good result blank |
| the document was never extracted, and a script stops with an error | the state is `can't be opened`, and `problem` holds the error. The other documents go on | |
| the program is broken off | finished files stay; everything else is still due. Every file is written under another name, and renamed when it is complete | no file is ever left half written |
| anything else | the document gets its state as in [step 2](extraction.md#the-state-of-a-document) | |

# When a THT/SMD answer would change

**Code:** `update.provisional`

| When | What happens | Why |
|---|---|---|
| a recorded decision gives the answer | the answer in the decision stays. When the program's own answer differs, the report names the module | |
| no answer has ever been worked out for the module | the new answer is written at once | the module is new, and whoever adds a module looks at its answer |
| the new answer is the same as the current one | the new evidence is written at once. When the evidence differs, the report names the module | |
| anything else | the new answer is **provisional**: it is written in `data/components/provisional.tsv`, and the main table keeps the current answer | the difference has to be explained first (d, 2026-12-23) |

An agent then opens the maker's document and finds out which answer is right under the rules. If the rules don't settle it, the question goes to d.

| Column of `provisional.tsv` | Meaning |
|---|---|
| `module`, `current`, `new` | both answers; `blank` for a blank one |
| `new_evidence` | the evidence for the new answer |
| `cause` | which document, script, word list or decision changed |
| `outcome` | one of the [outcomes](#names-outcomes). Blank until the difference is explained |
| `reason`, `by` | why, and who found out |

## Names: outcomes

| Name | Written by | What happens then |
|---|---|---|
| `improvement` | the agent | the next update puts the new answer in place |
| `mistake` | the agent | the current answer stays. The agent corrects the rule, word list or script. When that isn't possible yet, the agent records the right answer as a decision |
| `gone` | the program | nothing. The new answer became the same as the current one |

A line in `provisional.tsv` is never removed. **Why a file of its own:** only a few modules have a provisional answer at any time, and nobody should mistake a provisional answer for the current one.

The parts table, the generated BOMs and the assembly grade are written at once, and the report names what changed. **Why:** they show what the documents say, and aren't judgements about a module.

# Questions

**Code:** `update.questions`

`data/components/questions.tsv` holds everything that waits for a recorded decision: `module`, `repo`, `path`, `question`, `what_waits`. Every run writes the file anew, so a question disappears when somebody has answered it, or when no rule raises it any more. `what_waits` names the results that can't be
made until then, so that the important questions can go first.

**One question belongs to no other rule:** when no document of a module names components, and it has files that are `needs a transcript`, `can't open yet` or `picture`, the program asks 'does one of these hold a BOM?' With other documents it doesn't ask, or there would be a question for every photo.
