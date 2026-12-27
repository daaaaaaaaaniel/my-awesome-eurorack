"""Test of by_hand.py. Run after a change to it: python3 data/by_hand_test.py. Reads our own tables and lists of files, and changes none of them."""
import os, sys, tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import by_hand as b
mods, web, rows = b.modules(), b.web_sources(), b.read()
bad = []
def check(name, got, want):
    if got != want: bad.append(f"{name}: got {got!r}, want {want!r}")
def one(**kw): return dict(next(e for e in rows if e["module"] == "p28"), **kw)
def says(e): return [s for _, _, s in b.changed([e], mods, web)]
check("the real table has no mistakes", b.problems(rows, mods), [])
check("the same document", says(one()), [])
check("a changed document", says(one(fingerprints="0" * 12)), ["has changed since somebody looked"])
check("no fingerprint yet", says(one(fingerprints="")), ["has no fingerprint yet: --write"])
check("a document that isn't there", says(one(documents="nothing.pdf")), ["isn't there any more, or never was"])
check("a web page that nobody saved", says(one(documents="https://example.org/x")), ["isn't there any more, or never was"])
for name, kw, want in (("answer", {"answer": "tht"}, "answer 'tht'"), ("empty answer", {"answer": ""}, "answer ''"), ("rejected", {"rejected": "THT"}, "rejected 'THT'"), ("by", {"by": "me"}, "by 'me'"),
        ("reason", {"reason": " "}, "has no reason"), ("document", {"documents": "", "fingerprints": ""}, "names no document"), ("date", {"date": "Dec 25"}, "date 'Dec 25'"),
        ("quotation mark", {"reason": 'a "b"'}, "has a straight"), ("two documents, one fingerprint", {"documents": "a | b"}, "needs one fingerprint"),
        ("module", {"module": "p99999"}, "isn't in modules.tsv")):
    got = b.problems([one(**kw)], mods); check("mistake in " + name, len(got) == 1 and want in got[0], True)
check("two entries", b.problems([one(), one()], mods), ["p28: has two entries"])
check("a rejected answer", b.problems([one(rejected="SMD")], mods), [])
check("d needs no document", b.problems([one(by="d", documents="", fingerprints="")], mods), [])
with tempfile.TemporaryDirectory() as t:
    p = os.path.join(t, "x.tsv"); b.write(rows, p); check("written and read again", b.read(p), rows)
    check("written as it is in the repo", open(p, "rb").read(), open(b.TABLE, "rb").read())
print("\n".join(bad) or "by_hand_test.py: all fine"); sys.exit(bool(bad))
