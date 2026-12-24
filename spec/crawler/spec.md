# Crawler: first notes

**This page is a collection of notes about a program that isn't designed yet, so nobody should build from it.** The crawler is the program that will crawl and download the makers' repos (d, 2026-12-24).

## What the crawler is for

The crawler keeps two things up to date for each maker's repo: the local repo, which is our copy of the files, and the repo index, which is our saved list of the files. Other programs only read them.

The first of these programs is the component program. [Its plan](../components/phases.md#what-the-component-program-needs-from-our-other-scripts) lists what it needs.

## What has to happen when a maker changes something

1. **Something notices that the maker's repo has changed.** Nothing does this yet for the repos of our modules.
2. **The new and changed files that can be documents are downloaded.** The component program never asks for a file, so the crawler has to find out by itself what to download.
3. **The newer list replaces our saved list of that repo, together with the files.** If the newer list came first, a new board would count as missing, and the component program would leave results blank that were fine before.

## What d has decided

- Every download needs d's yes, with the number of files and the size.
- If a maker deletes a whole repo, or all documents of a module, the files stay in the local repo and in the repo index. If a maker removes only a single file, it is taken out of both (d, 2026-12-23).
- Files that are addressed to AI agents are never opened, and never downloaded in order to look at them. The path alone shows whether a file is one of them (d, 2026-12-22).

## What isn't solved

A saved list doesn't show everything that a maker has published. The [known shortcomings of the component program](../components/phases.md) name the gaps under 'What our saved list can't show', for example documents on a website, files in repos that are only linked, and large `.zip` files.

## What isn't decided

- How often to look for changes.
- What happens if d says no to a download, or if a file can't be downloaded. The list and the files could then no longer change together.
- Whether the crawler should close any of the gaps under 'What isn't solved'.

## Where to look today

Today's scripts do parts of this work, but how they work isn't a model for the crawler: `data/clone_all.sh` saves the lists of files, `data/repofile.py` downloads single files, `data/backup_files.py` tops up the private backup, and `data/recheck.py` looks for changes in repos that we have left out. [Issue 1](https://github.com/daaaaaaaaaniel/my-awesome-eurorack/issues/1) has the work that is planned.
