#!/usr/bin/env python3
"""Fetch a module's web page (or a file it links) and record what was read - the off-GitHub evidence for
web-sourced rows (retirement step 3, d 2026-10-23: 'if they have linked websites outside of github, its ok
to use that').

  python3 data/web_fetch.py PAGE_URL                  fetch a page; record it and every link / image on it
  python3 data/web_fetch.py --from PAGE_URL FILE_URL  fetch a file the page links (schematic, photo, ...);
                                                      refused unless FILE_URL was found on that page
  An address already in web-sources.tsv is not downloaded again: the script says where the saved copy is. --again
  downloads it anyway (d, 2026-12-22); if it changed, the row that rests on it needs another look.

Writes data/web-sources.tsv (url, final_url, status, content_type, bytes, sha256, fetched, found_on) and, for
HTML pages, data/web-links.tsv (page, link) - every a href / img src, resolved against the page. A re-fetch (--again)
replaces the url's lines. The bytes go to data/web-cache/<sha256> in the MAIN checkout, whichever worktree runs this
(GitHub issue #10: they used to end up spread over old worktrees), git-ignored: these pages are other people's
copyright work; the hash proves which bytes the row's evidence was read from. They are evidence, not a cache to
clear: a page can change or disappear. Where the main checkout is out of reach (the Linux container, started from a
worktree) nothing is downloaded and the script stops.

A web row in modules.tsv copies from here, never types: repo = the host, module_dir = the path, sha =
'sha256:' + the first 12 hex, date = the fetch date. generate.py checks all three, and that every URL in
schematic / photos / build is a fetched link of the row's page.
"""
import csv, datetime, hashlib, html, os, re, sys, urllib.parse, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import repofile

HERE = os.path.dirname(os.path.abspath(__file__))
SRC, LINKS = (os.path.join(HERE, n) for n in ("web-sources.tsv", "web-links.tsv"))
SRC_COLS = ["url", "final_url", "status", "content_type", "bytes", "sha256", "fetched", "found_on"]


def cache_dir():
    """data/web-cache in the main checkout; None in a worktree whose main checkout is out of reach"""
    main = repofile._main_checkout()
    return None if repofile._lost[0] else os.path.join(main, "data", "web-cache")


def missing():
    """[(url, sha256)] of web-sources.tsv whose saved copy is not in cache_dir(), or None when that is out of reach"""
    d = cache_dir()
    return None if d is None else [(r["url"], r["sha256"]) for r in read(SRC, SRC_COLS) if not os.path.isfile(os.path.join(d, r["sha256"]))]


def read(path, cols):
    if not os.path.exists(path): return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def write(path, cols, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, cols, delimiter="\t", lineterminator="\n")
        w.writeheader(); w.writerows(rows)


def links_of(body, base, ctype):
    m = re.search(r"charset=([\w-]+)", ctype or "")
    t = body.decode(m.group(1) if m else "utf-8", errors="replace")
    t = re.sub(r"(?is)<script.*?</script>|<!--.*?-->", "", t)
    out = []
    for u in re.findall(r"""(?i)<(?:a|img)\b[^>]*?\b(?:href|src)\s*=\s*["']?([^"'\s>]+)""", t):
        u = urllib.parse.urljoin(base, html.unescape(u)).split("#")[0]
        if u.startswith(("http://", "https://")) and u not in out: out.append(u)
    return out


def fetch(url, found_on="", again=False):
    cache = cache_dir()
    if cache is None:
        sys.exit("web_fetch.py: STOPPED, nothing downloaded: saved pages belong in data/web-cache/ of the main project folder, and that "
                 f"folder can't be reached from here ({repofile._lost[0]}). Run it on the Mac itself, not in the Linux container.")
    old = next((r for r in read(SRC, SRC_COLS) if r["url"] == url), None)
    if old and not again:
        f = os.path.join(cache, old["sha256"])
        print(f"not downloaded, already read on {old['fetched']}: {url}\n  " + (f"saved copy: {f}" if os.path.isfile(f) else
              f"its saved copy is missing from {cache}: look for {old['sha256']} first, the page may have changed") + "\n  to download it again anyway: --again")
        return
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (eurorack-open-source table; evidence fetch)"})
    with urllib.request.urlopen(req, timeout=60) as r:
        body, status, final, ctype = r.read(), r.status, r.geturl(), r.headers.get("Content-Type", "")
    if urllib.parse.urlsplit(final).hostname == "release-assets.githubusercontent.com": final = final.split("?")[0]   # a file of a GitHub release (p375): the rest is a signature that expires within the hour
    sha = hashlib.sha256(body).hexdigest()
    repofile._add(os.path.join(cache, sha), body)   # whole or not at all; a copy already there is left as it is
    rec = {"url": url, "final_url": final, "status": str(status), "content_type": ctype, "bytes": str(len(body)),
           "sha256": sha, "fetched": datetime.date.today().isoformat(), "found_on": found_on}
    src = [r for r in read(SRC, SRC_COLS) if r["url"] != url] + [rec]
    write(SRC, SRC_COLS, sorted(src, key=lambda r: (r["found_on"] or r["url"], r["found_on"] != "", r["url"])))
    if "html" in ctype.lower():
        lk = [r for r in read(LINKS, ["page", "link"]) if r["page"] != url]
        lk += [{"page": url, "link": u} for u in links_of(body, final, ctype)]
        write(LINKS, ["page", "link"], lk)
    print(f"{status} {len(body)} sha256:{sha[:12]} {url}")


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if x != "--again"]; again = "--again" in sys.argv[1:]
    if a[:1] == ["--from"]:
        page, files = a[1], a[2:]
        known = {r["link"] for r in read(LINKS, ["page", "link"]) if r["page"] == page}
        if not known: sys.exit(f"web_fetch.py: fetch the page first: {page}")
        for u in files:
            if u not in known: sys.exit(f"web_fetch.py: not a link on {page}: {u}")
            fetch(u, page, again)
    else:
        for u in a: fetch(u, again=again)
