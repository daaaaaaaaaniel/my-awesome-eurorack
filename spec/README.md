# What the project's programs have to do

This page gives an overview of the functions that the project needs, with one line for each (d, 2026-12-24). It lists functions, not programs. It isn't decided whether each function gets a program of its own, or whether one program does several of them.

| Function | What it does | Page |
|---|---|---|
| **components** | reads documents and extracts component information. From this, it works out the parts table, the THT/SMD answer, the generated BOMs and the assembly grade | [specification](components/spec.md), [versions](components/phases.md) |
| **crawler** | gets the makers' files, keeps our saved lists of these files up to date, and notices what has changed | [first notes](crawler/spec.md) |
| **backup** | keeps private copies of files that could disappear | no page yet |
| **list of modules** | records which repos we look at, finds possible modules in them, and records what is a module, what isn't, and where the files of each module are | no page yet |
| **module details** | collects what isn't about components: maker, type, licence, schematic and layout, panel and HP, photos, build guides and links | no page yet |
| **main table** | puts the information about all modules together and makes `eurorack-open-source.csv` from it | no page yet |
| **website** | shows the modules, their details and their documents | no page yet |
