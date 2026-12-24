# Website: first notes

**This page is a collection of notes about a function that isn't designed yet, so nobody should build from it.**

## What it is for

`website` shows the modules, their details and their documents. By [the rule for all functions](../README.md#one-rule-for-all-functions), it works nothing out itself. It shows what the other functions have saved.

## What is settled

- **It is published only after a full check, and only on d's own yes** (d, 2026-12-22).
- **A generated BOM is marked as ours,** never as the maker's. If both exist, they stand beside each other (d, 2026-12-22).
- **Components on the back of a board aren't shown as a problem** (d, 2026-09-28).
- **The search box already has a specification of its own,** with d's rules from 2026-12-23. It is `site/SEARCH.md` on the branch `claude/site-component-search-6b6c73`, which isn't merged yet. The search also reads the parts table.

## What isn't decided

- **Which results the website has to read.** This has to follow from what the website is for, not from what today's script does. d, 2026-12-24: 'You justified it with evidence about today's script. My claim was about the spec. They are not necessarily the same.' So the first question is who uses the website, and what they want to find out there.
- **Whether it shows files from our backup when a maker has deleted them.** [The notes on the backup](../backup/spec.md#what-isnt-decided) say what has to be settled first.
- **What the page of a module shows if the same panel is there in several file types** ([issue 17](https://github.com/daaaaaaaaaniel/my-awesome-eurorack/issues/17)).
