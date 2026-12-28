"""Step 1. Recognise local documents and assign them to modules."""
import sys
sys.dont_write_bytecode = True

from collections import defaultdict
import json

from common import archive_parts, archive_tail
from common import (DOCS, DRAWINGS, LEFT_OUT, REPORT, TIME_RAN_OUT, Problem, Words, atomic, code_stamp,
                    digest, encode, index, inputs, message, options, parallel,
                    pending, read_state, state_dir, tsv, write_state)
from designs import json_kind
from kicad import sheet_names
from patterns import gerber_groups, layer, parent
from sources import Budget, exclusion, extension, members, read_copy
from tables import inspect_tables


class Ownership:
    # spec-post-beta.md: Which module does a document belong to?
    def __init__(self, places, skips):
        self.entries = defaultdict(set)
        self.skips = {s['path']:s['reason'] for s in skips}
        self.named = set()
        self.hardware = {p['module']:p['same_hardware'] for p in places}
        for p in places:
            if p['folder']:
                self.entries[p['folder'].rstrip('/')].add(p['module'])
            for file in p['files'].split(' | '):
                if file:
                    self.entries[file].add(p['module'])
                    self.named.add(file)

    def same_hardware(self, modules):
        groups = {self.hardware[m] for m in modules}
        return len(modules)>1 and len(groups)==1 and '' not in groups

    def lookup(self, path):
        while path:
            if path in self.entries:
                return sorted(self.entries[path]),''
            if path in self.skips:
                return [], self.skips[path] or 'skips.tsv'
            if path=='.':
                break
            cut = max(path.rfind('/'),len(archive_tail(path)[0]) or -1)
            path = path[:cut] if cut>=0 else '.'
        return [],''


class Scan:
    def __init__(self,repo,root,state,owners,rules):
        self.repo,self.root,self.state = repo,root,state
        self.owners,self.rules,self.words = owners,rules,Words()
        self.issues = []
        self.facts = []
        self.same_source = False

    def issue(self, issue,path,detail=''):
        self.issues.append(dict(local_repo=self.repo,issue=issue,path=path,detail=detail))

    def record(self,path,fp,kind,status='readable',reason='',**extra):
        self.facts.append(dict(path=path,fp=fp,kind=kind,status=status,reason=reason,**extra))

    def unavailable(self,path,fp,status,reason,old):
        # spec-post-beta.md: How does the program notice that a document is missing or unreadable?
        action,kinds = self.words.files.get(extension(path),('',[]))
        if not action or action=='ignore':
            return
        if action!="open":
            status,reason = 'unreadable','unsupported format'
        kind = kinds[0] if len(kinds)==1 else 'unknown'
        prior = next((m for m in old if m['path']==path and m['fp']==fp),{})
        args = {}
        if kind=='gerbers':
            args['layer'] = prior.get('layer',layer(path))
        if kind=='schematic':
            args['children'] = prior.get('children',[])
        self.record(path,fp,kind,status,reason,**args)
        if kind=='archive':
            names = {n for n in self.owners.named if n.startswith(path+'!')}
            names.update(m['path'] for m in old if m['path'].startswith(path+'!')
                         and m['kind'] not in ('archive','not a document','unknown'))
            for name in sorted(names):
                if exclusion(name,self.rules) or len(archive_parts(name))>3:
                    continue
                _,can = self.words.files.get(extension(name),('',[]))
                if can and 'archive' not in can:
                    child = next((m for m in old if m['path']==name),{})
                    childfp = child.get('fp') if self.same_source else None
                    self.unavailable(name,childfp or digest([fp,name]),status,
                                     'archive '+status,old)

    def accept(self,path):
        # A more specific assignment may exist inside a skipped archive.
        action,kinds = self.words.files.get(extension(path),('',[]))
        return action=='open' and ('archive' in kinds and len(archive_parts(path))<3 or
                'archive' not in kinds and (kinds==['schematic'] or not self.owners.lookup(path)[1]))

    def inspect(self,path,fp,content,old,budget,reason=''):
        ext = extension(path)
        action,can = self.words.files.get(ext,('',[]))
        skip = exclusion(path,self.rules)
        if skip:
            self.issue('ignored',path,skip)
            return
        if reason:
            self.issue('unreadable member',path,reason)
            if reason!='unsafe archive member path':
                self.unavailable(path,fp,'unreadable',reason,old)
            return
        if not action:
            self.issue('unknown extension',path,ext or '(none)')
            return
        if action=='ignore':
            return
        assigned,skipped = self.owners.lookup(path)
        if skipped and 'archive' not in can and can!=['schematic']:
            self.issue('skipped',path,skipped)
            return
        if action!='open':
            self.unavailable(path,fp,'unreadable','unsupported format',old)
            return
        if 'archive' in can and len(archive_parts(path))>=3:
            self.record(path,fp,'archive','unreadable','archive nesting limit')
            return
        if content is None:
            self.unavailable(path,fp,'missing','no local copy',old)
            return
        if content==LEFT_OUT:
            self.unavailable(path,fp,LEFT_OUT,'over 20 MB',old)
            return
        # Only open a definite, standalone board in step 2. During recognition,
        # stage the bytes already read or the parsed table so the source is read once.
        if can in (['board'],['layout drawing']) and len(archive_parts(path))==1:
            self.record(path,fp,can[0])
            return
        start = len(self.facts)
        try:
            data = content() if callable(content) else content
            if 'archive' in can:
                for name,child,reason in members(path,data,budget,self.rules,self.accept):
                    childfp = digest([fp,name]) if child is None else member_id(child)
                    self.inspect(name,childfp,child,old,budget,reason)
                return
            if can==['gerbers']:
                self.record(path,fp,'gerbers',layer=layer(path,data))
            elif ext=='json':
                kind = json_kind(json.loads(data.decode('utf-8-sig')))
                self.record(path,fp,kind or 'not a document',
                            reason='' if kind else 'not an EasyEDA drawing')
                if not kind:
                    return
            elif can==['schematic']:
                self.record(path,fp,'schematic',children=sheet_names(data,path))
            elif can in (['board'],['layout drawing']):
                self.record(path,fp,can[0])
            else:
                tables, warning = inspect_tables(data,path,ext,self.words,self.rules)
                if not tables:
                    self.record(path,fp,'not a document',reason=warning or 'no qualifying table')
                    return
                for kind,plan in tables.items():
                    self.record(path,fp,kind,reason=warning)
                    if assigned and plan is not None:
                        write_state(pending(self.state,path,kind),plan)
                if 'iBOM' not in tables:
                    return
            # Step 2 needs this file again. Only a file from an archive is kept for it, because unpacking takes time.
            if (assigned or can==['schematic']) and len(archive_parts(path))>1:
                atomic(pending(self.state,path),data)
        except Exception as exc:
            del self.facts[start:]
            self.unavailable(path,fp,'unreadable',message(exc),old)

    def files(self, entries, previous):
        # spec-post-beta.md: When the program runs again. Fingerprints are supplied by the
        # index. Look for copies on every run, even when the hashes did not change.
        common = code_stamp('common','find','sources')
        table = digest([code_stamp('patterns','tables'), self.words.fields, self.words.unclear, self.words.cells,
                        sorted(self.words.packages), self.words.plain, sorted(self.words.letters)])
        stamps = {'json':code_stamp('designs'),'schematic':code_stamp('kicad'),
                  'gerbers':code_stamp('patterns')}
        skips = self.owners.skips
        current = {}
        for row in sorted(entries,key=lambda r:r['path']):
            path,fp = row['path'],row['fingerprint']
            if not path or path in current:
                raise Problem('invalid or duplicate repo path')
            ext = extension(path)
            action,can = self.words.files.get(ext,('',[]))
            if action=='ignore':
                continue
            exists = LEFT_OUT if row['copy']==LEFT_OUT else bool(row['copy']) and (self.root/row['copy']).is_file()
            assigned,skip = self.owners.lookup(path)
            if 'archive' in can:
                special = [table,stamps,self.words.files,skips,sorted(
                    n for n in self.owners.named if n.startswith(path+'!'))]
            elif 'BOM' in can or 'placement file' in can:
                special = table
            else:
                special = stamps.get(ext,stamps.get(can[0] if can else ''))
            key = digest([common,action,can,special,self.rules,fp,exists,skip])
            prev = previous.get(path,{})
            self.same_source = prev.get('fp')==fp
            if prev.get('key')==key and not any(m['status']=='unreadable' for m in prev['facts']):
                current[path]=prev
                self.facts.extend(prev['facts'])
                self.issues.extend(prev['issues'])
                continue
            start,i = len(self.facts),len(self.issues)
            self.inspect(path,fp,(lambda:read_copy(self.root,row,self.rules)) if exists is True else exists or None,
                         prev.get('facts',[]),Budget())
            current[path] = dict(key=key,fp=fp,facts=self.facts[start:],issues=self.issues[i:])
        return current

    def documents(self):
        # spec-post-beta.md: What is in the document list?
        docs = []
        unassigned = defaultdict(list)
        def put(path,kind,group,owner_path):
            modules,skip = self.owners.lookup(owner_path)
            if skip:
                return
            if kind=='not a document':
                modules = []
            is_new = kind in DRAWINGS and modules and path not in self.owners.named
            files = [m['path'] for m in group]
            status = next((s for s in ('missing','unreadable',LEFT_OUT) if any(
                m['status']==s for m in group)), 'readable')
            reason = ' | '.join(dict.fromkeys(m['reason'] for m in group if m['reason']))
            fp = group[0]['fp'] if len(group)==1 else digest([m['fp'] for m in group])
            docs.append(dict(local_repo=self.repo, document=path,kind=kind,fingerprint=fp,
                             files=encode(files), status=status,reason=reason,
                             modules=' | '.join(modules),
                             same_hardware='yes' if self.owners.same_hardware(modules) else 'no',new='yes' if is_new else 'no'))
            if kind in DRAWINGS and not modules:
                unassigned[parent(path)].append(path)
            if is_new:
                self.issue('new drawing',path,' | '.join(modules))
        drawings = {m['path']:m for m in self.facts if m['kind']=='schematic'}
        children = {n for m in drawings.values() for n in m.get('children',[])}
        seen = set()
        for root in sorted(drawings,key=lambda p:(p in children,p)):
            if root in seen and root in children:
                continue
            group = {}
            def visit(path,ancestors):
                if path in ancestors or len(ancestors)>64:
                    group[root] = dict(group[root],status='unreadable',reason='cyclic or excessive sheet nesting')
                    return
                if path in group:
                    return
                m = drawings.get(path)
                if not m:
                    m = dict(path=path,fp='',status='unreadable',reason='sheet absent from index or excluded: '+path)
                group[path] = m
                seen.add(path)
                for child in m.get('children',[]):
                    visit(child,ancestors+(path,))
            visit(root,())
            owner = self.owners.lookup(root)[0]
            for child in list(group)[1:]:
                other,_ = self.owners.lookup(child)
                if child in self.owners.skips and child not in self.owners.entries:
                    group[child] = dict(group[child],status='unreadable',
                                        reason='explicitly excluded sheet: '+child)
                elif other and owner!=other:
                    self.issue('sheet assignment differs',child,'main sheet: '+root)
            put(root,'schematic',list(group.values()),root)
        for m in self.facts:
            if m['kind'] not in ('gerbers','schematic'):
                put(m['path'],m['kind'],[m],m['path'])
        for name,group in gerber_groups(m for m in self.facts if m['kind']=='gerbers'):
            # GAP: If individual Gerber paths have different owners, split by ownership
            # so a module cannot use a drill file assigned only to another module.
            parts = defaultdict(list)
            for m in group:
                parts[tuple(self.owners.lookup(m['path'])[0])].append(m)
            for i,(_,items) in enumerate(sorted(parts.items())):
                put(name if len(parts)==1 else name+f' [set {i+1}]','gerbers',
                    sorted(items,key=lambda m:m['path']),items[0]['path'])
        for folder, paths in unassigned.items():
            self.issue('unassigned drawings',folder,' | '.join(sorted(paths)))
        return sorted(docs,key=lambda d:(d['document'],d['kind']))


def member_id(data):
    import hashlib
    return hashlib.sha1(b'blob %d\0'%len(data) + data).hexdigest()


def discover(repo,root,out,places,skips,rules):
    folder = state_dir(out,repo)
    folder.mkdir(parents=True,exist_ok=True)
    old = read_state(folder/'find.json',{})
    scan = Scan(repo,root,folder,Ownership(places,skips),rules)
    sources = scan.files(index(root,repo),old.get('sources',{}))
    docs = scan.documents()
    state = dict(sources=sources,docs=docs,issues=scan.issues,rules=digest(rules))
    write_state(folder/'find.json',state)
    return docs,scan.issues


def run(root,out):
    places,skips,rules,repos = inputs(root)
    jobs = [(repo,root,out,[p for p in places if p['repo']==repo],
             [s for s in skips if s['repo']==repo],rules) for repo in repos]
    found = {}
    def search(jobs,**how):
        for repo,result,error in parallel(discover,jobs,**how):
            failed = []
            if error:
                old = read_state(state_dir(out,repo)/'find.json',{})
                result = old.get('docs',[]),old.get('issues',[])
                failed = [dict(local_repo=repo,issue='repo failed',path='find',detail=error)]
            found[repo] = result[0],failed+result[1]
    def late():
        return [(repo,d) for repo,(docs,_) in found.items() for d in docs if TIME_RAN_OUT in d['reason'].split(' | ')]
    search(jobs)
    if again:=dict(late()):
        # Everything else in these repos is already read. One at a time, the files get the whole computer.
        search([job for job in jobs if job[0] in again],workers=1)
    documents = [d for docs,_ in found.values() for d in docs]
    issues = [i for _,problems in found.values() for i in problems]
    issues += [dict(local_repo=repo,issue=TIME_RAN_OUT,path=d['document'],detail='tried twice. The document itself can be fine, so run the program again') for repo,d in late()]
    tsv(out/'documents.tsv',DOCS,documents)
    # Carry even repos with no documents forward. Only find reads places.tsv.
    write_state(out/'.state'/'repos.json',repos)
    homes = {p['module']:{} for p in places}
    for p in places:
        if p['repo']:
            homes[p['module']].setdefault(p['repo'],p['commit'])
    write_state(out/'.state'/'modules.json',{m:list(r) for m,r in homes.items() if r})
    # Step 4 copies the commits into answers.tsv. A module without a repo has its documents only on a web page.
    write_state(out/'.state'/'commits.json',{m:[repo+'@'+commit for repo,commit in r.items()] for m,r in homes.items()})
    tsv(out/'report.tsv',REPORT,sorted(issues,key=lambda r:tuple(r[k] for k in REPORT)))
    print(f'{len(repos)} repos, {len(documents)} document list entries, {len(issues)} report entries')
    if late():
        print(len(late()),'documents could not be read, because',TIME_RAN_OUT+'. report.tsv names them. Run the program again.')


if __name__=='__main__':
    try:
        run(*options())
    except (OSError,ValueError) as e:
        sys.exit(message(e))
