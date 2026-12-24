# Backup: first notes

**This page is a collection of notes about a function that isn't designed yet, so nobody should build from it.**

## What it is for

`backup` keeps private copies of makers' files, because a file can disappear from GitHub. d, 2026-12-23: 'when a whole repo or whole module gets deleted or goes offline, we use our backup to substitute the lost modules.'

It is still needed if the crawler keeps a Git clone of each repo. [The notes on the crawler](../crawler/spec.md#ideas-not-decided) say why.

## What is settled

- **The backup is private,** because it holds other people's files. The programs that use it only read it.
- **It doesn't depend on the component program.** d, 2026-12-23: 'I think ideally, features like caching and backups would be mostly independent from the spec.' But `backup` could be the same program as the download (d, 2026-12-24).
- **What belongs in it:** the design files, the iBOMs, and every file that one of our answers was read from (d, 2026-12-22).
- **Firmware stays out.** If a maker's repo goes down, we try to save the firmware from other people's copies (d, 2026-12-20).
- **Files that are addressed to AI agents stay out.** [The notes on the crawler](../crawler/spec.md#what-d-has-decided) have the rule.

## What isn't solved

- **A design can be left out without anybody noticing,** if it is saved as `.json` in a form that the script doesn't know ([issue 24](https://github.com/daaaaaaaaaniel/my-awesome-eurorack/issues/24)).
- **The saved web pages aren't covered.** Some modules rest on a web page and not on a repo. We keep a copy of these pages as evidence, but the script for the backup doesn't include them.

## What isn't decided

- Whether panels belong in the backup ([issue 17](https://github.com/daaaaaaaaaniel/my-awesome-eurorack/issues/17)).
- How `backup` and `download` share the work, because both keep files that a maker has deleted. The [overview](../README.md#where-functions-still-overlap) lists this.
