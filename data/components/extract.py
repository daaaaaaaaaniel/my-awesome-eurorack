"""Step 2. Read assigned documents without changing the document list."""
import sys
sys.dont_write_bytecode = True

from collections import defaultdict
import json

import check
import designs
import gerbers
import ibom
import kicad
import tables
from common import archive_parts
from common import (DOCS, EXTRACT, LEFT_OUT, MISSED, REPORT, SAVED, Problem, Reading, Words,
                    code_stamp, digest, index, inputs, message, options, parallel,
                    pending, read_state, read_table, saved_name, state_dir, tsv, write_state)
from sources import exclusion, extension, load_member


# spec-post-beta.md: When the program runs again
def dependencies(words):
    base = code_stamp('extract','common','sources','check')
    fields = digest([base,words.cells,words.fields,words.plain])
    unclear = sorted(words.unclear.items())
    return {
        'table': digest([fields,unclear,sorted(words.packages),words.plain,sorted(words.letters),code_stamp('tables','patterns')]),
        'gerbers':digest([base,code_stamp('patterns','gerbers')]),
        'iBOM':digest([fields,code_stamp('ibom')]),
        'kicad':digest([fields,code_stamp('kicad')]),
        'designs':digest([fields,code_stamp('designs')]),
        'sch':digest([fields,code_stamp('kicad','designs')]),
        'unknown':base,
    }


def family(kind,path):
    if kind in ('BOM','placement file'):
        return 'table'
    if kind in ('gerbers','iBOM'):
        return kind
    if kind=='layout drawing':
        return 'designs'
    if kind in ('schematic','board'):
        ext = extension(path)
        if ext in ('brd','json'):
            return 'designs'
        if ext.startswith('sch'):
            return 'sch'
        return 'kicad'
    return 'unknown'


class Reader:
    def __init__(self,root,folder,repo,rules):
        self.root,self.folder,self.rules = root,folder,rules
        self.words = Words()
        self.stamps = dependencies(self.words)
        self.index = {r['path']:r for r in index(root,repo)}
        found = read_state(folder/'find.json',{})
        if found.get('rules')!=digest(rules):
            raise Problem("agent paths changed or find state missing, run find first")
        self.layers = {m['path']:m['layer'] for s in found['sources'].values()
                       for m in s['facts'] if 'layer' in m}

    def read(self,doc):
        """spec-post-beta.md: What does the program save?"""
        path,kind = doc['document'],doc['kind']
        files = json.loads(doc['files'])
        archive = {}
        def load(name):
            if name not in files or exclusion(name,self.rules):
                raise Problem('excluded or unlisted file')
            staged = pending(self.folder,name)
            if staged.is_file():
                return staged.read_bytes()
            entry = self.index[archive_parts(name)[0]]
            return load_member(self.root,entry,name,self.rules,archive)
        seen = {}
        def opened(name):
            seen[name] = load(name)
            return seen[name]
        out = Reading(self.words)
        if doc['reason']:
            out.warnings.add(doc['reason'])
        ext = extension(path)
        if kind in ('BOM','placement file'):
            plan = read_state(pending(self.folder,path,kind),None)
            if plan is None:
                plans,_ = tables.inspect_tables(load(path),path,ext,self.words,self.rules)
                if kind not in plans:
                    raise Problem("table classification changed, run find first")
                plan = plans[kind]
            tables.extract_tables(plan,kind,out)
        elif kind=='iBOM':
            ibom.read(load(path),out)
        elif kind=='gerbers':
            members = [dict(path=f,layer=self.layers[f]) for f in files]
            result,warning = gerbers.inspect(members,load)
            out.info['gerbers'] = result
            if warning:
                out.warnings.add(warning)
        elif ext=='json':
            designs.easyeda(opened(path),kind,out)
        elif ext=='brd':
            designs.eagle(opened(path),kind,out)
        elif kind=='layout drawing':
            designs.diylc(opened(path),out)
        elif kind=='board':
            kicad.board(opened(path),out)
        elif ext.startswith('sch'):
            data = opened(path)
            if data.startswith(b'EESchema'):
                kicad.schematic(path,lambda p:data if path==p else opened(p),out)
            else:
                designs.eagle(data,kind,out)
        elif kind=='schematic':
            kicad.schematic(path,opened,out)
        else:
            raise Problem("unrecognised document")
        # spec-post-beta.md: How does the program notice that it missed a component?
        lost = check.missed([(extension(p),data) for p,data in seen.items()],kind,[r.get('references') or '' for r in out.rows])
        if lost:
            raise Problem(MISSED+': '+', '.join(lost[:10]))
        return out.finish(kind!='BOM')

    def attempt(self,doc,last):
        # spec-post-beta.md: What if a document that was read before is now missing or unreadable?
        path,kind,fp = doc['document'],doc['kind'],doc['fingerprint']
        if kind=='unknown' and last.get('saved') and doc['status']!=LEFT_OUT:
            kind = last['saved']['kind']
        stamp = self.stamps[family(kind,path)]
        key = digest([doc['status'],doc['reason'],fp,stamp,doc['files'],kind])
        if last.get('key')==key and last['status']!='unreadable':
            return last
        saved = last.get('saved')
        status,reason = doc['status'],doc['reason']
        if status=='readable':
            try:
                reading = self.read(doc)
                saved = dict(fingerprint=fp,stamp=stamp,kind=kind,reading=reading)
                reason = ''
            except Exception as err:
                status,reason = 'unreadable',message(err)
        reuse = bool(saved and (status=='missing' or
                     (status=='unreadable' and saved['fingerprint']!=fp)))
        stale = bool(reuse and (saved['fingerprint']!=fp or saved['stamp']!=stamp))
        return dict(key=key,status=status,reason=reason,saved=saved,previous=reuse,
                    out_of_date=stale,kind=kind,path=path)


def output(repo,results):
    reports,rows = [],[]
    for entry in results:
        d = dict(local_repo=repo, document=entry['path'],kind=entry['kind'])
        rep = dict(d,status=entry['status'],reason=entry['reason'],
                   previous='yes' if entry['previous'] else 'no',
                   out_of_date='yes' if entry['out_of_date'] else 'no')
        if entry['status']=='readable' or entry['previous']:
            saved = entry['saved']
            reading = saved['reading']
            rep.update({k:v for k,v in reading.items() if k!='rows'})
            rep.update(components=sum(r['quantity'] if entry['kind']!='BOM' else 1 for r in reading['rows']),saved_fingerprint=saved['fingerprint'])
            rows.extend(dict(d,**r) for r in reading['rows'])
        elif entry['kind']=='gerbers':
            rep['gerbers']='unknown'
        reports.append(rep)
    return reports,rows


def extract_repo(repo,root,out,rules,docs):
    folder = state_dir(out,repo)
    reader = Reader(root,folder,repo,rules)
    old = read_state(folder/'extract.json',[])
    by_path = defaultdict(list)
    for entry in old:
        by_path[entry['path']].append(entry)
    results = []
    for doc in docs:
        if not doc['modules'] or doc['kind']=='not a document':
            continue
        candidates = by_path[doc['document']]
        if doc['kind']=='unknown' and any(e['saved'] for e in candidates):
            for entry in candidates:
                if entry['saved']:
                    results.append(reader.attempt(doc,entry))
        else:
            previous = next((e for e in candidates if e['kind']==doc['kind']),{})
            results.append(reader.attempt(doc,previous))
    reports,rows = output(repo,results)
    tsv(out/'saved'/saved_name(repo),SAVED,rows)
    write_state(folder/'extract.json',results)
    for temp in (folder/'pending').glob('*'):
        temp.unlink(missing_ok=True)
    return reports


def run(root,out):
    repos = read_state(out/'.state'/'repos.json',None)
    if repos is None or not (out/'documents.tsv').is_file():
        raise Problem('missing document list or repo list, run find.py first')
    _,_,rules,repos = inputs(root,repos)
    docs = defaultdict(list)
    for row in read_table(out/'documents.tsv',DOCS,output=True):
        docs[row['local_repo']].append(row)
    issues = [r for r in read_table(out/'report.tsv',REPORT,output=True)
              if not (r['issue']=='repo failed' and r['path']=='extract')]
    failed = {i['local_repo'] for i in issues if i['issue']=='repo failed'}
    jobs = [(repo,root,out,rules,docs[repo]) for repo in repos if repo not in failed]
    reports = {}
    for repo,result,error in parallel(extract_repo,jobs):
        if error:
            failed.add(repo)
            issues.append(dict(local_repo=repo,issue='repo failed',path='extract',detail=error))
        else:
            reports[repo]=result
    for repo in failed:
        entries = read_state(state_dir(out,repo)/'extract.json',[])
        reports[repo] = output(repo,entries)[0]
    rows = [r for repo in repos for r in reports[repo]]
    tsv(out/'extraction-report.tsv',EXTRACT,rows)
    manifest = out/'.state'/'saved-files.json'
    names = [saved_name(r) for r in repos]
    for name in set(read_state(manifest,[]))-set(names):
        if '/' not in name and name.endswith('.tsv'):
            (out/'saved'/name).unlink(missing_ok=True)
    write_state(manifest,names)
    tsv(out/'report.tsv',REPORT,sorted(issues,key=lambda r:tuple(r[k] for k in REPORT)))
    count = sum(r.get('components',0) for r in rows)
    print(f'{len(rows)} assigned entries, {count} saved rows, {len(failed)} failed repos')


if __name__=='__main__':
    try:
        run(*options())
    except (OSError,ValueError) as e:
        sys.exit(message(e))
