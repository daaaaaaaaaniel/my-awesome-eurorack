#!/usr/bin/env python3
"""The documents of new modules that have no copy here. The component program never downloads anything, so this script gets them.
Only needed until the function `download` exists (spec/README.md).

  python3 data/get_documents.py p1270,p1271              how many are missing, and how many MB. Downloads no document
  python3 data/get_documents.py p1270,p1271 --get 12     downloads them into the file store. Ask d first, with the number and the size;
                                                         12 is the number that d said yes to, and any other number stops the script
Run docker/run.sh python3 data/generate.py before it, because it finds the documents in the results, and again after it."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import backup_files as B, component_results as results, repofile

def missing(ids, docs, sha):
    """({(repo, path): modules}, the automatic copies and firmware that are left out)"""
    want, no = {}, set()
    for i in ids:
        for d in docs.get(i, []):
            if d["status"] != "missing" or d["used"] == "no": continue
            k = (d["local_repo"], d["document"])       # a file inside an archive needs the archive
            if not repofile._hash_of(repofile.tree(k[0], sha[k[0]]) or b"", k[1]): k = (k[0], k[1].split("!")[0])
            if repofile.for_agents(k[1]) or B.COPY.search(k[1]) or B.FIRM.search(k[1]): no.add(k)
            else: want.setdefault(k, []).append(i)
    return want, no

def main(a):
    if not a or len(a) not in (1, 3) or len(a) == 3 and (a[1] != "--get" or not a[2].isdigit()): sys.exit(__doc__)
    ids = a[0].split(","); docs = results.documents(); A = results.answers(); gone = [i for i in ids if i not in A]
    if gone: sys.exit(f"STOPPED: no results for {', '.join(gone)}. First {results.RUN}")
    commit = {c.rpartition("@")[0]: c.rpartition("@")[2] for i in ids for c in results.parts(A[i]["commit"])}
    want, no = missing(ids, docs, commit)
    if no: print(f"left out: {len(no)} automatic copies, firmware and files for AI agents")
    if not want: print("nothing is missing"); return 0
    if len(a) == 1:
        size = {}
        for k in want:
            try: size[k] = repofile.size(k[0], commit[k[0]], k[1])
            except (repofile.Failed, repofile.Missing) as e: size[k] = None; repofile.say(e)
        for k in sorted(want): print(f"  {(size[k] or 0) / 1e6:8.2f} MB  {k[0]} {k[1]}" + (f"   OVER 20 MB{', will be left out' if repofile.left_out(*k, size[k]) else ''}" if (size[k] or 0) > repofile.LARGE else ""))
        print(f"{len(want)} documents without a copy, {sum(v or 0 for v in size.values()) / 1e6:.1f} MB" + (f", and {sum(v is None for v in size.values())} of unknown size" if None in size.values() else "")); return 0
    if len(want) != int(a[2]): sys.exit(f"STOPPED, nothing was downloaded: {len(want)} documents are missing now, but d said yes to {a[2]}")
    bad = 0
    for r, p in sorted(want):
        try: repofile.get(r, commit[r], p)
        except (repofile.Failed, repofile.Missing, repofile.LeftOut) as e: bad += 1; repofile.say(e)
    print(f"downloaded {len(want) - bad} of {len(want)}. Now {results.RUN}"); return 1 if bad else 0
if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
