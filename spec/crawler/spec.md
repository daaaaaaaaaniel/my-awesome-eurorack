# Crawler: first notes

**This page is a collection of notes about a program that isn't designed yet, so nobody should build from it.** The crawler would be a program that finds changes in the makers' repos and downloads the files. In the [overview](../README.md), these are two functions, `crawler` and `download`, because d's yes stands between them. It isn't decided whether one program does both, or whether the crawler will be written at all. d, 2026-12-24: 'We may rewrite that one via a spec too, eventually, or we may not.'

## What the crawler is for

The crawler would keep two things up to date for each maker's repo: the local repo, which is our copy of the files, and the repo index, which is our saved list of all files in the repo. Other programs would only read them, by [the rule for all functions](../README.md#one-rule-for-all-functions).

The first of these other programs is the component program. [Its plan](../components/phases.md#what-the-component-program-needs-from-our-other-scripts) lists what it needs.

The crawler would look for changes in the repos of our modules and in those that we have left out. It would also find repos that d has newly starred on GitHub (d, 2026-12-24). It would only find them. The function `modules` records whether we take a repo.

## What has to happen when a maker changes something

1. **Something notices that the maker's repo has changed.** Nothing does this yet for the repos of our modules.
2. **The new and changed files that can be documents are downloaded.** The component program never asks for a file, so the crawler would have to find out by itself what to download.
3. **The newer list replaces our saved list of that repo, together with the files.** If the newer list came first, a new board would count as missing, and the component program would leave results blank that were fine before.

## What d has decided

- Every download needs d's yes, with the number of files and the size.
- If a maker deletes a whole repo, or all documents of a module, the files stay in the local repo and in the repo index. If a maker removes only a single file, it is taken out of both (d, 2026-12-23).
- Files that are addressed to AI agents are never opened, and never downloaded in order to look at them. The path alone shows whether a file is one of them (d, 2026-12-22).

## What isn't solved

A saved list doesn't show everything that a maker has published. The [known shortcomings of the component program](../components/phases.md) name the gaps under 'What our saved list can't show', for example documents on a website, files in repos that are only linked, and large `.zip` files.

**We don't notice when a maker publishes a new version of a module in our table.** Seen with IRONMix (p355) on 2026-12-27: our row was fixed to the state of July, when only version 1 existed. By December the maker had added 2.0 and 3.0 and marked 1.0 as faulty, and we found out by accident. d, 2026-12-27: 'this is a specific case of a much bigger question. The bigger question involves developing the program for the spec for the relevant program.' The program has to answer three questions:

1. **Noticing changes:** it checks regularly whether a maker's repo has changed. On 2026-12-20, 26 of 392 had.
2. **Deciding what a change means:** many changes don't matter to us, for example new firmware. If there is a new version of the board, who or what decides that our table moves to it?
3. **Keeping old versions:** what does the backup keep when a maker replaces a version?

Until a program does this: at each star-list top-up, look at IRONMix again until the maker reports the first build of version 3.0. Its row is marked as a prototype until then.

**The reminder about new stars can miss a repo** (found on 2026-12-28, d agreed to the repair). `data/recheck.py` saves only the number of starred repos in `data/recheck-done.tsv`, and `data/generate.py` compares this number. If one repo is removed from the list and another one is added, nobody notices. The script should save the names. Until it's repaired, run `recheck.py` after every line that is removed from `data/inventory.tsv`.

## What isn't decided

- How often to look for changes.
- What happens if d says no to a download, or if a file can't be downloaded. The list and the files could then no longer change together.
- Whether fetching only the newer list of files also needs d's yes, or just the download of the files.
- Whether the crawler should close any of the gaps under 'What isn't solved'.
- Whether the crawler also gets the files of modules that come from a web page and not from a repo.

## Ideas, not decided

**Keep each maker's repo as a Git clone, and fetch what is new in every run.** This is an idea of d's (2026-12-24) for finding new modules in repos that we already have. d also asked whether a clone could contain only the files that we need. Git can do that. Our lists of files are already made with step 1, by `data/repofile.py`. We have tried the other steps only with a small invented repo.

1. A partial clone (`git clone --filter=blob:none --no-checkout`) has all file names and fingerprints, but no contents.
2. A sparse checkout downloads only the files with the extensions that we need. It can leave out files addressed to AI agents by their path.
3. `git fetch` brings the newer list in every run, still without contents. If we compare it with the version that we use, we see which files are new, changed or deleted.

`git fetch` suits us better than `git pull`. It leaves the files in our folder as they are, so d can see the changes before saying yes to a download. `git pull` changes the files at once, and those that the maker has deleted disappear from the folder.

What to watch out for:

- **Git downloads contents without asking** when a command needs them. A plain `git diff` does this, because it looks for renamed files that are similar. So the comparison must use only names and fingerprints (`--no-renames` or `-M100%`), and Git can be told not to download anything by itself (`GIT_NO_LAZY_FETCH=1`). A renamed file is then only recognised if its contents are the same.
- **The list has no file sizes,** and asking Git for them downloads the files. For d's yes, the sizes have to come from GitHub in another way.
- **Git LFS:** some makers keep large files in Git LFS, a separate store. For such a file, Git only brings a small pointer and not the file itself.
- **A file can't be downloaded later if the repo is gone.** So every file that we need has to be downloaded right away, and the backup is still needed.
- **A maker can rewrite the history of a repo.** The version that we use has to be marked, so that Git doesn't clean it up.

What the idea doesn't solve: Git shows that a board is new, but not whether it is a new module, a new version or a second board. So the report on undecided boards is still needed. Documents outside the repo stay invisible.

## Where to look today

Today's scripts do parts of this work, but how they work isn't a model for the crawler: `data/clone_all.sh` saves the lists of files, `data/repofile.py` downloads single files, `data/backup_files.py` tops up the private backup, and `data/recheck.py` looks for changes in repos that we have left out. [Issue 1](https://github.com/daaaaaaaaaniel/my-awesome-eurorack/issues/1) has the work that is planned.
