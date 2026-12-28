#!/usr/bin/env python3
"""Developer mode of the website: what d and agents look at, but visitors don't see (d 2026-12-28: 'like a debug interface to help me
spot issues'). build.py uses this file. There is only one website.

TURN IT ON: put ?developer at the end of any address of the website. The browser remembers it (localStorage), so it stays on from page to
page. A bar at the top says so, with the switch to turn it off and a link to developer.html. The word is then removed from the address,
so a copied link shows the normal page to somebody else. If the browser doesn't allow it to remember, the mode is on for that page only.
developer.js runs before site.js, which builds the address of the list page anew from the filters that it knows.

WHAT IT SHOWS: on a module's page, a box 'For developers' with how we know the name of the maker (creator_basis; d 2026-12-28: 'this doesn't
need to be displayed on the website at all', 'or it can remain in the developer view'), the entries of for_developers (modules.tsv and components-by-hand.tsv),
who worked out an answer by hand and what the program says instead, and the lines of data/to-look-at.tsv about this module.
developer.html lists all of data/to-look-at.tsv by kind. generate.py makes that table: the website works nothing out itself.

IT ISN'T SECRET. Everything is in developer.json, which pages only load in developer mode, and in developer.html, which no page for
visitors links to and which asks search engines not to list it. The repo is public and has the same texts."""
import csv, html, json, os
from collections import defaultdict
from urllib.parse import quote
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
e = html.escape
ONLY_LIST = ("nobody has checked it", "the program says something else than the answer by hand")      # the module's box shows these in another way
MAKER = "how we know the maker"
# what the kinds of data/to-look-at.tsv mean, for the list
EXPLAIN = {"waits for d's decision": "From data/needs-ruling.tsv. Most of these questions are about possible new modules.",
           "nobody has checked it": "Entries with 'open' in the column for_developers.",
           "the program says something else than the answer by hand": "Somebody has checked that the answer by hand is right. for_developers says why the program is wrong.",
           "a document of an answer by hand has changed": "Does the answer still hold? Then: python3 data/by_hand.py --looked with the module's number.",
           "a value and the maker's files don't fit together": "The value in the table can be wrong, or the component program doesn't know the file.",
           "the program can't read a document": "Modules without a THT/SMD answer come first, because the document could settle it.",
           "a document of which we have no copy": "Modules without a THT/SMD answer come first. A download needs d's yes.",
           "a new board or schematic that nobody has assigned": "Does it belong to this module? The answer goes into data/module-files.tsv or data/components-skips.tsv."}

JS = r"""
(function(){
const KEY="developer",me=document.currentScript.src,has=x=>x.split("=")[0]===KEY;let on=false;
const parts=location.search.slice(1).split("&").filter(Boolean),asked=parts.some(has);
try{if(asked)localStorage.setItem(KEY,"1");on=localStorage.getItem(KEY)==="1";}catch(err){}
if(asked){on=true;const rest=parts.filter(x=>!has(x)).join("&");history.replaceState(history.state,"",location.pathname+(rest?"?"+rest:"")+location.hash);}
if(!on)return;
const url=f=>new URL(f,me).href,el=(t,text,cls)=>{const x=document.createElement(t);if(text)x.textContent=text;if(cls)x.className=cls;return x;};
addEventListener("DOMContentLoaded",()=>{
 const bar=el("div","","devbar"),list=el("a","everything to look at"),off=el("button","turn off");
 list.href=url("developer.html");off.type="button";off.addEventListener("click",()=>{try{localStorage.removeItem(KEY);}catch(err){}location.reload();});
 bar.append(el("b","Developer mode"),list,off);document.body.prepend(bar);
 const page=document.querySelector("[data-module]");if(!page)return;
 fetch(url("developer.json"),{cache:"no-cache"}).then(r=>r.json()).then(D=>{
  const L=D[page.dataset.module];if(!L)return;
  const box=el("section","","box devbox");box.append(el("h2","For developers"));
  const dl=el("dl");for(const [k,t] of L)dl.append(el("dt",k),el("dd",t));
  box.append(dl);page.querySelector(".dmain").prepend(box);
 }).catch(err=>bar.append(el("span","The texts for this module couldn't be loaded: "+err)));
});
})();
"""
CSS = """.devbar{display:flex;gap:14px;align-items:center;padding:6px 16px;background:#5b3fa8;color:#fff;font-size:13px}
.devbar a{color:#fff}.devbar button{font:inherit;color:#fff;background:none;border:1px solid #fff;border-radius:5px;padding:1px 8px;cursor:pointer}
.devbox{border-color:#8f74dd}.devbox dt{font-weight:600;font-size:13px;margin-top:8px}.devbox dd{margin:2px 0 0;overflow-wrap:anywhere;white-space:pre-wrap}
.devlist td{vertical-align:top;overflow-wrap:anywhere}.devlist td:first-child{width:26%}.devlist td:nth-child(2){width:22%}"""

def _read(name):
    path = os.path.join(ROOT, "data", name)
    with open(path, encoding="utf-8", newline="") as f: return list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))
def by_hand(): return {r["module"]: r for r in _read("components-by-hand.tsv")}
def split(cell): return [x for x in (cell or "").split(" | ") if x]

def entries(rows, answers, program_text):
    """{module: [[about, text], ...]}. program_text(row): what the program itself says about a module that was answered by hand"""
    hand, look, out = by_hand(), defaultdict(list), {}
    for l in _read("to-look-at.tsv"):
        if l["module"]: look[l["module"]].append(l)
    for r in rows:
        i, a, h = r["id"], answers[r["id"]], hand.get(r["id"]); L = []
        for l in sorted(look[i], key=lambda l: l["kind"] != "waits for d's decision"):
            if l["kind"] not in ONLY_LIST: L.append([l["kind"], l["text"]])
        for x in split(r["for_developers"]) + split((h or {}).get("for_developers")):
            about, _, text = x.partition(": "); L.append([about.replace("open ", "still open: ", 1) if about.startswith("open ") else about, text])
        if h:
            used = a["by"] != "program"          # False: the program has taken over, and the answer by hand is only a test
            L.append(["answer by hand", f"{h['answer']}, by {h['by']}, {h['date']}" + ("" if used else f". The program now finds the same, so its own evidence is on the page. The reason by hand: {h['reason']}")])
            if used: L.append(["what the program says", program_text(r)])
        if r["creator_basis"]: L.append([MAKER, r["creator_basis"]])
        if L: out[i] = L
    return out

def dump(E): return json.dumps(E, ensure_ascii=False, separators=(",", ":"))

def list_body(rows):
    """the body of developer.html"""
    by_id = {r["id"]: r for r in rows}; K = defaultdict(list)
    for l in _read("to-look-at.tsv"): K[l["kind"]].append(l)
    def line(l):
        r = by_id.get(l["module"]); where = f"https://github.com/{l['repo']}" + (f"/tree/HEAD/{quote(l['module_dir'])}" if l["module_dir"] not in ("", ".") else "")
        if r and r["sha"].startswith("sha256:"): where = r["link"]
        name = f'<a href="m/{e(r["slug"])}/">{e(r["module_name"])}</a><br><span class="mute small">{e(r["id"])} · {e(r["creator"])}</span>' if r else '<span class="mute">not in the table</span>'
        return f'<tr><td>{name}</td><td><a href="{e(where)}">{e(l["repo"])}</a><br><span class="mute small">{e(l["module_dir"])}</span></td><td>{e(l["text"])}</td></tr>'
    slug = lambda k: "k" + str(list(K).index(k) + 1)
    toc = "".join(f'<li><a href="#{slug(k)}">{e(k)}</a> ({len(L)})</li>' for k, L in K.items())
    return (f'<div class="detail" style="max-width:1100px"><h1>Everything to look at</h1><p>From <code>data/to-look-at.tsv</code>, which <code>data/generate.py</code> makes with each new version of the table.</p><ul>{toc}</ul>'
            + "".join(f'<h2 id="{slug(k)}">{e(k)} ({len(L)})</h2><p class="mute small">{e(EXPLAIN.get(k, ""))}</p><table class="t devlist"><thead><tr><th>Module</th><th>Repo and folder</th><th>What</th></tr></thead><tbody>{"".join(map(line, L))}</tbody></table>' for k, L in K.items()) + "</div>")
