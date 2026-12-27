#!/usr/bin/env python3
"""panel_photos.py when a picture has no copy: the table keeps its photos, and nothing new comes in unseen. On our module p566, without
any download. Needs Pillow, so it runs in the container: docker/run.sh python3 data/photo_missing_test.py"""
import contextlib, io, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.argv.append("--no-download"); import panel_photos as P
m = next(r for r in P.MODS if r["id"] == "p566"); old = m["photos"].split(); ok = []
P.fetch = lambda *a, **k: None
def photos():
    e = io.StringIO()
    with contextlib.redirect_stderr(e): out = P.row(m["id"], m["repo"], m["module_dir"], "")
    return out[3].split(), e.getvalue()
now, said = photos()
ok.append(("no picture could be read: the old value stays", len(old) > 1 and sorted(now) == sorted(old)))
ok.append(("... and each one is named", said.count("NOT CHECKED, no copy: stays in the table") == len(old)))
P.OLD_PHOTOS["p566"] = set(old[1:]); now, said = photos()
ok.append(("one that the table doesn't have is left out, and named", sorted(now) == sorted(old[1:]) and said.count("NOT CHECKED, no copy: left out") == 1))
for n, r in ok: print("ok  " if r else "FAIL", n)
sys.exit(not all(r for _, r in ok))
