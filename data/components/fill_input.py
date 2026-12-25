#!/usr/bin/env python3
"""Fill the input folder of the component program (spec/components/phases.md, 'The form of the input').

  python3 data/components/fill_input.py [--input FOLDER] [--here]

Runs on the Mac or in the container, before update.py. It uses our lists (data/modules.tsv, comp_pins.tsv, skips.tsv, the
tables made from them, same-hardware.tsv, and components-skips.tsv: files that no module can use for its components) and the saved file lists and copies that data/repofile.py manages. It downloads nothing and changes
neither the file store nor the backup: it only looks where the copies are.
  --input FOLDER   default: data/components/input (git ignores it; it must never go to GitHub)
  --here           write the paths of the copies as they are on this computer. Without it, they are written as docker/run.sh
                   connects them in the container (/file-store and /backup)
It never empties the folder. It replaces its own files, and only if they have changed. Everything that it leaves out, or that it
had to decide, is named in fill-report.tsv in the input folder; the program doesn't read that file."""
import sys
sys.dont_write_bytecode = True

import argparse
import collections
import csv
import hashlib
import json
import os
import re
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path, PurePosixPath

HERE = Path(__file__).resolve().parent
DATA = HERE.parent
sys.path.insert(0, str(DATA))
import repofile

BAD_NAME = re.compile(r'[\t\r\n]')
SEPARATOR = ' | '


def table(name, quoted=False):
    # Only modules.tsv uses quotation marks as CSV does.
    csv.field_size_limit(10**9)
    with open(DATA/name, encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_MINIMAL if quoted else csv.QUOTE_NONE))


def folder_of(module_dir):
    return module_dir.strip('/') or '.'


def inside(path, folder):
    # An archive counts as a folder too, and a module's folder can be one.
    return folder == '.' or path.startswith((folder+'/', folder+'!')) or path == folder and path.endswith('.zip')


def extension(path):
    name = path.rsplit('/', 1)[-1]
    return name.rpartition('.')[2].casefold() if '.' in name else ''


class Types:
    """What the word list file-types.tsv says about an extension."""
    def __init__(self):
        with open(DATA.parent/'spec/components/lists/file-types.tsv', encoding='utf-8') as f:
            self.rows = {r['extension']: (r['what to do'], r['can be'].split(', '))
                         for r in csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE)}

    def document(self, path):
        return self.rows.get(extension(path), ('ignore',))[0] != 'ignore'

    def opened(self, path):
        return self.rows.get(extension(path), ('',))[0] == 'open'

    def only(self, path, kind):
        return self.rows.get(extension(path), ('', []))[1] == [kind]


class Copies:
    """Where our copy of exactly this version is. Never downloads, never writes."""
    def __init__(self, here):
        self.store, self.backup = repofile.STORE, repofile.BACK
        self.names = [(self.store, self.store if here else '/file-store'),
                      (self.backup, self.backup if here else '/backup')]
        self.by_hash = {}
        self.checked = {}
        if self.backup:
            with open(os.path.join(self.backup, 'ASSET-MANIFEST.json'), encoding='utf-8') as f:
                for x in json.load(f):
                    if x.get('source_git_blob'):
                        self.by_hash.setdefault(x['source_git_blob'], x['destination'])

    def right(self, file, fingerprint):
        if file not in self.checked:
            if not os.path.isfile(file) or os.path.islink(file):
                self.checked[file] = ''
            else:
                h = hashlib.sha1(b'blob %d\0' % os.path.getsize(file))
                with open(file, 'rb') as f:
                    for block in iter(lambda: f.read(1 << 20), b''):
                        h.update(block)
                self.checked[file] = h.hexdigest()
        return self.checked[file] == fingerprint

    def find(self, repo, path, fingerprint):
        places = []
        if self.backup:
            places.append(os.path.join(self.backup, 'sources', repo, path))
            if fingerprint in self.by_hash:
                places.append(os.path.join(self.backup, self.by_hash[fingerprint]))
        if self.store:
            places.append(os.path.join(self.store, 'blobs', fingerprint[:2], fingerprint))
        for file in places:
            if self.right(file, fingerprint):
                for real, shown in self.names:
                    if real and file.startswith(real+'/'):
                        return shown+file[len(real):]
        return ''


# ---------- what our tables say about the files of a module ----------
def counted(basis):
    """The files that today's answer comes from, as comp_basis names them: '(files=2: a.brd, b.brd): smd=...'"""
    m = re.search(r'\(files=\d+: (.*?)\): smd=', basis) or re.search(r'\(files=\d+: ([^)]*)\)', basis)
    return [x.strip() for x in m[1].split(', ') if x.strip()] if m else []


def link_path(url, repo):
    """The path in the repo that one of our links points to, or nothing if it points somewhere else."""
    m = re.match(r'https://github\.com/([^/]+/[^/]+)/(?:blob|raw)/[^/]+/([^?#]+)', url)
    return urllib.parse.unquote(m[2]) if m and m[1].casefold() == repo.casefold() else ''


def mentioned(name, text):
    return name in text and re.search(r'(?<![\w/.-])'+re.escape(name)+r'(?![\w/-])', text)


TYPE_WORDS = {'bom', 'ibom', 'schematic', 'schematics', 'sch', 'pcb', 'board', 'boards', 'main', 'control', 'ctrl', 'gerber', 'gerbers'}


def name_key(path):
    """The words of a file name that say which module it is for: 'VCLFO BOM v1.xlsx' and 'VCLFO v1.brd' have the same."""
    stem = re.sub(r'(?<![a-z0-9])(v|rev)[ ._]*\d+(\.\d+)*(?![a-z0-9])', ' ', PurePosixPath(path).stem.casefold().replace('_', ' '))
    return frozenset(w for w in re.findall(r'[^\W_]+(?:\.\d+)*', stem) if w not in TYPE_WORDS)


# skips.tsv lists folders without a row of their own. Some of them hold files that no module needs, others hold files of a module
# ('control sub-board, pooled in the X row', 'BOM of the main board'). Only the first kind is what the program means by a skip.
NOT_NEEDED = re.compile(r"supersed|older|\bold\b|backup|\bbu\b|previous|obsolete|earlier|exclud|archived|experiment|\btests?\b|trial|stray|empty|"
                        r"desktop|not (a |an )?(eurorack|hardware|separate module|module)|same (module|board|passive|qplfo)|duplicate|moved copy|no row$|stub", re.I)


class Repo:
    def __init__(self, name, modules, types, report):
        self.name, self.modules, self.types = name, modules, types
        self.say = lambda *a: report.append((self.name, *a))
        self.files = {}          # path -> fingerprint
        self.named = collections.defaultdict(dict)   # module -> {path: why}
        self.skips = {}
        self.shared = collections.Counter(folder_of(m['module_dir']) for m in modules)
        self.closest = {}

    # ---------- the repo index ----------
    def load(self):
        """The saved list of the commit that our modules are pinned to. Files that only an older pinned commit has are kept
        for the modules pinned to it (phases.md: deleted modules stay)."""
        pins = collections.defaultdict(list)
        for m in self.modules:
            pins[m['sha']].append(m)
        for sha in sorted(pins, key=lambda s: max(m['date'] for m in pins[s]), reverse=True):
            try:
                with open(os.path.join(repofile.STORE, 'trees', f'{self.name}@{sha}'), 'rb') as f:
                    lines = f.read().split(b'\n')
            except OSError:
                self.say('no saved list of the repo', '', 'commit '+sha, ' '.join(m['id'] for m in pins[sha]))
                continue
            if b' partial:' in lines[0]:
                self.say('saved list is only partial', '', lines[0].decode('utf-8', 'replace').strip('# '), '')
            first = not self.files
            for line in lines[1:]:
                fingerprint, _, raw = line.partition(b'\t')
                if not raw:
                    continue
                try:
                    path = raw.decode('utf-8')
                except UnicodeDecodeError:
                    self.say('file name left out', repr(raw)[2:-1], 'the name is not valid UTF-8', '')
                    continue
                if BAD_NAME.search(path):
                    self.say('file name left out', repr(path)[1:-1], 'the name contains a tab or a line break', '')
                    continue
                fingerprint = fingerprint.decode()
                if first:
                    self.files[path] = fingerprint
                elif any(inside(path, folder_of(m['module_dir'])) for m in pins[sha]):
                    if self.files.setdefault(path, fingerprint) != fingerprint:
                        self.say('older version of a file left out', path, 'only the newest pinned commit counts', ' '.join(m['id'] for m in pins[sha]))
        return bool(self.files)

    def owners(self, path):
        """The modules whose folder is closest to the file, by folders alone."""
        if path not in self.closest:
            self.closest[path] = self.find_owners(path)
        return self.closest[path]

    def find_owners(self, path):
        best = max((folder_of(m['module_dir']) for m in self.modules if inside(path, folder_of(m['module_dir']))),
                   key=lambda f: 0 if f == '.' else len(f)+1, default=None)
        return [m['id'] for m in self.modules if folder_of(m['module_dir']) == best] if best else []

    def name_file(self, module, path, why):
        self.named[module].setdefault(path, why)

    def locate(self, names, module, known):
        """The paths that the names in comp_basis stand for. comp_basis can shorten a path to its end."""
        found = {}
        for name in names:
            short, _, member = name.partition('!')
            hits = [p for p in self.files if p == short or p.endswith('/'+short)]
            hits = [p for p in hits if inside(p, folder_of(module['module_dir']))] or hits
            found[name] = [p for p in hits if not any(inside(p, s) for s in self.unneeded)] or hits
        result = {}
        for name, hits in found.items():
            exact = [k for k in known if k.split('!')[0] in hits]
            if len(hits) > names.count(name) and '!' in name:
                hits = [p for p in hits if any(k.split('!')[0] == p for k in exact)] or hits
            elif len(hits) > names.count(name):
                hits = [p for p in hits if p in module['told']] or [p for p in hits if 'backup' not in p.casefold()] or hits
            if len(hits) > names.count(name):
                # Several files have this name. The one beside the module's other files is meant.
                beside = {p.rpartition('/')[0] for other, h in found.items() if other != name and len(h) == 1 for p in h}
                hits = [p for p in hits if p.rpartition('/')[0] in beside] or hits
                if len(hits) > names.count(name):
                    self.say('name fits several files', name, 'all of them are given to the module: '+SEPARATOR.join(sorted(hits)), module['id'])
            if '!' in name:
                if not exact:
                    self.say('file inside an archive not named', name, 'its exact path is not in part-observations.tsv; the archive is given to the module', module['id'])
                hits = exact or hits
            result[name] = hits
        return result

    # ---------- which files does a module have? ----------
    def files_named_by_hand(self, more):
        """A file in the repo of the module, which a person has named in data/more-places.tsv"""
        for r in more:
            if r['repo'] == self.name and any(m['id'] == r['module'] and folder_of(m['module_dir']) != folder_of(r['folder']) for m in self.modules):
                if r['folder'] in self.files:
                    self.name_file(r['module'], r['folder'], 'more-places.tsv')
                else:
                    self.say('entry of more-places.tsv not used', r['folder'], 'no such file in the repo', r['module'])

    def evidence(self, tables):
        for m in self.modules:
            i, folder = m['id'], folder_of(m['module_dir'])
            own = self.shared[folder] == 1
            if folder != '.' and not any(inside(p, folder) for p in self.files):
                self.say('folder of the module not in the repo', folder, '', i)
            observed = [r for r in tables['observed'][i] if not r['superseded']]
            m['told'] = {r['path'] for r in tables['html'][i]}
            names = [] if i in tables['pins'] else counted(m['comp_basis'])
            for name, hits in self.locate(names, m, dict.fromkeys(r['source_file'] for r in observed)).items():
                if not hits:
                    self.say("source of today's answer not in the repo", name, 'named in comp_basis', i)
                for p in hits:
                    self.name_file(i, p, "today's answer comes from it")
            if i in tables['pins']:
                pin, basis = tables['pins'][i]
                hits = [p for p in self.files if re.search(pin, p, re.I)]
                hits = [p for p in hits if inside(p, folder)] or hits
                for p in hits:
                    self.name_file(i, p, 'comp_pins.tsv')
                # A pin says which of several files is the module. So somebody has decided that the others aren't.
                same = {extension(p) for p in hits}
                for p in self.files:
                    if own and p not in hits and extension(p) in same and self.owners(p) == [i]:
                        self.skips[p] = 'comp_pins.tsv: '+basis
            # part-observations.tsv has every board in the folder, also those that nobody counts. So only its other files help.
            for p in dict.fromkeys(r['source_file'] for r in observed if r['source_type'] not in ('kicad', 'eagle', 'easyeda-pcb')):
                if p.split('!')[0] in self.files:
                    self.name_file(i, p, 'part-observations.tsv')
            links = [(m['schematic'], 'our link to the schematic'), (m['link'], 'our link to the module')]
            links += [(r['url'], 'bom-links.tsv') for r in tables['links'][i] if not r['kind'].startswith('generated')]
            links = [(link_path(u, self.name), why) for u, why in links] + [(r['path'], 'html-boms.tsv') for r in tables['html'][i]]
            for p, why in links:
                if not p:
                    continue
                if p not in self.files:
                    if extension(p) in self.types.rows:
                        self.say('linked file not in the repo', p, why, i)
                elif self.types.document(p):
                    self.name_file(i, p, why)
            done = {n.split('!')[0].rsplit('/', 1)[-1] for n in names}      # settled above
            for p in self.files:
                if self.types.document(p) and p not in self.named[i] and p.rsplit('/', 1)[-1] not in done and (
                        mentioned(p, m['comp_basis']) or inside(p, folder) and mentioned(p.rsplit('/', 1)[-1], m['comp_basis'])):
                    if 'not counted' in m['comp_basis'] and p.rsplit('/', 1)[-1] in m['comp_basis'].split('not counted', 1)[1]:
                        continue
                    self.name_file(i, p, 'comp_basis names it')

    def set_aside(self, tables):
        """skips.tsv: what no module needs, and what belongs to a module although it has no row of its own."""
        for s in tables['unusable'][self.name]:
            if s['path'] not in self.files:
                self.say('entry of components-skips.tsv not used', s['path'], 'no such file in the repo: '+s['reason'], '')
                continue
            self.skips[s['path']] = s['reason']
            for files in self.named.values():
                files.pop(s['path'], None)
        for s in tables['skips'][self.name]:
            path, reason = folder_of(s['module_dir']), s['reason']
            content = [path] if path in self.files else [p for p in self.files if inside(p, path)]
            if not content:
                self.say('entry of skips.tsv not used', path, 'no such file or folder in the repo: '+reason, '')
                continue
            if path == '.':
                self.skips[path] = reason
                continue
            mine = self.owners(path+'/')
            entry = tables['belongs'].get((self.name, s['module_dir'].strip('/')))
            users = [entry] if entry else []
            if not NOT_NEEDED.search(reason):
                users += [i for i in self.named for p, why in self.named[i].items()
                          if why.startswith('today') and p.split('!')[0] in content]
            users = [i for i in dict.fromkeys(users) if i in {m['id'] for m in self.modules}]
            if users and not set(users) <= set(mine):
                for p in content:
                    if self.types.document(p):
                        for i in users:
                            self.name_file(i, p, 'skips.tsv says that it belongs to the module')
                self.say('entry of skips.tsv is part of a module', path, reason, ' '.join(users))
            elif users or mine and not NOT_NEEDED.search(reason):
                self.say('entry of skips.tsv is part of a module', path, reason, ' '.join(users or mine))
            else:
                self.skips[path] = reason

    def schematics_of_other_boards(self):
        """A pin sets a board aside, because it is another version or another design. The same holds for its own schematic,
        if the boards that count have schematics of their own."""
        stem = lambda p: p.rsplit('.', 1)[0]
        drawn = {stem(p) for p in self.files if self.types.only(p, 'schematic')}
        for board, reason in list(self.skips.items()):
            if reason.startswith('comp_pins.tsv: ') and self.types.only(board, 'board'):
                counted_boards = [p for i in self.owners(board) for p in self.named[i] if self.types.only(p, 'board')]
                if not counted_boards or not all(stem(p) in drawn for p in counted_boards):
                    continue
                for p in self.files:
                    if self.types.only(p, 'schematic') and stem(p) == stem(board):
                        if any(p in files for files in self.named.values()):
                            self.say('schematic of a board that a pin sets aside stays', p, 'another table names it', '')
                        else:
                            self.skips[p] = reason

    def skipped(self, path):
        entry = max((s for s in self.skips if path == s or inside(path, s)), key=lambda s: 0 if s == '.' else len(s)+1, default=None)
        if entry is None:
            return False
        folders = [folder_of(m['module_dir']) for m in self.modules if inside(path, folder_of(m['module_dir']))]
        closest = max(folders, key=lambda f: 0 if f == '.' else len(f)+1, default=None)
        return closest is None or path == entry or (0 if entry == '.' else len(entry)+1) > (0 if closest == '.' else len(closest)+1)

    def schematics(self):
        """phases.md: all schematics that exist today are named, so that only later ones are reported as new."""
        for p in self.files:
            if self.types.only(p, 'schematic') and not self.skipped(p):
                owners = self.owners(p)
                if len(owners) == 1:
                    self.name_file(owners[0], p, 'schematic in the folder of the module')

    def divide(self):
        """Several modules in one folder: each document goes to the module whose files it stands beside, or whose board has the
        same name. What fits none is named and belongs to no module."""
        for folder, n in self.shared.items():
            if n == 1:
                continue
            ids = [m['id'] for m in self.modules if folder_of(m['module_dir']) == folder]
            sure = collections.defaultdict(set)
            for i in ids:
                for p in self.named[i]:
                    sure[p.split('!')[0]].add(i)
            drawings = {p: o for p, o in sure.items() if self.types.only(p, 'board') or self.types.only(p, 'schematic')}
            for p in sorted(self.files):
                if p in sure or not self.types.document(p) or self.owners(p) != ids or self.skipped(p):
                    continue
                if self.types.only(p, 'board'):
                    self.say('shared folder, module unknown', p, 'nobody has decided about this board', ' '.join(ids[:3])+(' ...' if n > 3 else ''))
                    continue
                stem, key = PurePosixPath(p).stem.casefold(), name_key(p)
                fits = {}
                for q, o in sure.items():
                    if key and name_key(q) == key:
                        fits.setdefault(1000, set()).add(frozenset(o))
                for q, o in drawings.items():
                    other = PurePosixPath(q).stem.casefold()
                    if stem.startswith(other) and not stem[len(other):len(other)+1].isalnum():
                        fits.setdefault(len(other), set()).add(frozenset(o))
                found = fits[max(fits)] if fits else set()
                parent = str(PurePosixPath(p).parent)
                while not found and parent != folder and inside(parent+'/', folder) and parent != '.':
                    found = {frozenset(o) for q, o in sure.items() if inside(q, parent)}
                    parent = str(PurePosixPath(parent).parent)
                if not found and len({frozenset(o) for o in sure.values()}) == 1:
                    found = {frozenset(next(iter(sure.values())))}     # these modules have all their files in common
                if len(found) == 1:
                    for i in next(iter(found)):
                        self.name_file(i, p, 'shared folder: same name or same subfolder')
                else:
                    self.say('shared folder, module unknown', p, 'given to no module', ' '.join(ids[:3])+(' ...' if n > 3 else ''))

    def neighbours(self):
        """If a module uses a file from another module's folder, the other one keeps it too. Otherwise, naming the file for the
        first module would take it away from the second one."""
        for i in list(self.named):
            for p in list(self.named[i]):
                base = p.split('!')[0]
                others = [o for o in self.owners(base) if o != i]
                if i in self.owners(base) or not others or self.skipped(base):
                    continue
                if self.shared[next(folder_of(m['module_dir']) for m in self.modules if m['id'] == others[0])] > 1:
                    continue
                self.name_file(others[0], p, 'also used by '+i)
                self.say('file used from the folder of another module', p, self.named[i][p], i+' '+others[0])


def move_modules(modules, more, report):
    """Some modules have their boards in another repo of the same maker, and their own repo holds only the firmware. comp_basis
    then names the other repo, so places.tsv names the one with the boards. If the boards are in several repos, a person has named
    them in data/more-places.tsv, and the module gets a line for each."""
    with open(DATA/'inventory.tsv', encoding='utf-8') as f:
        rows = [line.rstrip('\r\n').split('\t') for line in f][1:]
    pins = {r[1]: r[5] for r in rows if len(r) > 5 and r[5] and os.path.isfile(os.path.join(repofile.STORE, 'trees', f'{r[1]}@{r[5]}'))}
    known = {m['id']: m for ms in modules.values() for m in ms}
    more = [r for r in more if not (r['module'] in known and r['repo'] == known[r['module']]['repo'])]     # a file of the own repo
    several = {r['module'] for r in more}
    for r in more:
        if r['module'] not in known or r['repo'] not in pins:
            report.append((r['repo'], 'entry of more-places.tsv not used', r['folder'], 'no such module, or no saved list of the repo', r['module']))
        else:
            modules[r['repo']].append(dict(known[r['module']], repo=r['repo'], sha=pins[r['repo']], module_dir=r['folder']))
    for name in list(modules):
        others = [r for r in pins if r not in modules and r.split('/')[0] == name.split('/')[0]]
        for m in [m for m in modules[name] if m['id'] not in several]:
            named = [r for r in others if mentioned(r.split('/')[1], m['comp_basis'])]
            if len(named) > 1:
                report.append((name, 'module with boards in several repos', '', 'not in data/more-places.tsv: '+', '.join(named), m['id']))
            elif named:
                report.append((name, 'module moved to the repo with its boards', '', named[0], m['id']))
                modules[name].remove(m)
                modules[named[0]].append(dict(m, repo=named[0], sha=pins[named[0]], module_dir='.'))
        if not modules[name]:
            del modules[name]


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    data = data.encode('utf-8')
    if path.is_file() and path.read_bytes() == data:
        return
    temporary = path.with_name(path.name+f'.{os.getpid()}.tmp')
    temporary.write_bytes(data)
    os.replace(temporary, path)


def lines(head, rows):
    return ''.join('\t'.join(map(str, r))+'\n' for r in [head, *rows])


def agent_paths():
    # The one list for all our programs is in repofile.py. for_agents() has four rules in its code; they are written out here.
    rows = [('file', x) for x in repofile.NAMES] + [('end of file name', x) for x in repofile.SUFFIX] + [('folder', x) for x in repofile.DIRS]
    rows += [('begin of name', '.aider'), ('folders', 'docs/agents')]
    rows += [('end of file name in folder', folder+'/'+end) for folder in repofile.TEXTS_IN for end in repofile.TEXTS]
    rows += [('folders', '.github/'+x) for x in ('prompts', 'instructions', 'agents', 'skills', 'chatmodes')]
    return sorted(rows)


def same_hardware(rows, modules, report):
    """Modules that only differ in their firmware (data/same-hardware.tsv): the lowest number of its group for each of them."""
    known = {m['id'] for ms in modules.values() for m in ms}
    groups = {}
    for r in rows:
        if r['module'] in known and r['same_as'] in known:
            groups[r['module']] = r['same_as']
        else:
            report.append(('', 'same hardware not used', '', f"{r['module']} or {r['same_as']} isn't a module any more", r['module']))
    return groups


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--input', type=Path, default=HERE/'input')
    p.add_argument('--here', action='store_true')
    a = p.parse_args()
    if not repofile.STORE or not os.path.isdir(os.path.join(repofile.STORE, 'trees')):
        sys.exit('fill_input.py: no file store at '+str(repofile.STORE))
    if not repofile.BACK:
        print('note: the backup is not connected, so its files count as missing', file=sys.stderr)
    types, copies, report = Types(), Copies(a.here), []

    def by(rows, key):
        d = collections.defaultdict(list)
        for r in rows:
            d[r[key]].append(r)
        return d
    tables = dict(observed=by(table('part-observations.tsv'), 'row_id'), html=by(table('html-boms.tsv'), 'id'),
                  skips=by(table('skips.tsv'), 'repo'), unusable=by(table('components-skips.tsv'), 'repo'), pins={r['id']: (r['file_filter'], r['basis']) for r in table('comp_pins.tsv')},
                  belongs={(r['repo'], r['skip_dir']): r['id'] for r in table('skip-panels.tsv')},
                  links=by([r for r in csv.DictReader((x for x in open(DATA/'bom-links.tsv', encoding='utf-8') if not x.startswith('#')),
                                                      delimiter='\t', quoting=csv.QUOTE_NONE)], 'id'))
    modules = collections.defaultdict(list)
    for m in table('modules.tsv', quoted=True):
        if m['sha'].startswith('sha256:'):
            report.append((m['repo'], 'module left out', m['module_dir'], 'its documents are on a web page, not in a repo', m['id']))
        else:
            modules[m['repo']].append(m)
    more = table('more-places.tsv')
    move_modules(modules, more, report)
    hardware = same_hardware(table('same-hardware.tsv'), modules, report)
    places, skips, counts, made = [], [], collections.Counter(), set()
    pool = ThreadPoolExecutor(6)     # most of the time goes into reading the copies to check them
    for name in sorted(modules):
        repo = Repo(name, modules[name], types, report)
        if not repo.load():
            for m in repo.modules:
                report.append((name, 'module left out', m['module_dir'], 'no saved list of the repo', m['id']))
            continue
        repo.unneeded = [folder_of(s['module_dir']) for s in tables['skips'][name] if NOT_NEEDED.search(s['reason']) and folder_of(s['module_dir']) != '.']
        repo.evidence(tables)
        repo.files_named_by_hand(more)
        repo.set_aside(tables)
        repo.schematics_of_other_boards()
        repo.schematics()
        repo.divide()
        repo.neighbours()
        rows = []
        wanted = [(name, p, h) for p, h in repo.files.items() if types.document(p) and not repofile.for_agents(p)]
        found = dict(zip((p for _, p, _ in wanted), pool.map(lambda w: copies.find(*w), wanted)))
        for path, fingerprint in sorted(repo.files.items()):
            copy = ''
            if repofile.for_agents(path):
                counts['addressed to AI agents'] += 1
                report.append((name, 'copy left out', path, 'addressed to AI agents', ''))
            elif types.document(path):
                copy = found[path]
                counts['copy' if copy else 'no copy'] += 1
            rows.append((path, fingerprint, copy))
        counts['files'] += len(rows)
        made.add(name)
        write(a.input/'repo-index'/(name+'.tsv'), lines(('path', 'fingerprint', 'copy'), rows))
        for m in repo.modules:
            folder = folder_of(m['module_dir'])
            files = sorted(repo.named[m['id']])
            for f in [f for f in files if SEPARATOR in f]:
                files.remove(f)
                report.append((name, 'file not named', f, "its name contains ' | '", m['id']))
            if repo.shared[folder] > 1:
                folder = ''
                if not files:
                    report.append((name, 'module without files', m['module_dir'], 'nothing shows which files of the shared folder it has', m['id']))
            places.append((m['id'], name, folder, SEPARATOR.join(files), hardware.get(m['id'], '')))
        skips += [(name, path, BAD_NAME.sub(' ', reason)) for path, reason in sorted(repo.skips.items())]
    further = {(r['module'], r['repo']) for r in more}
    places.sort(key=lambda p: p[:2] in further)     # the module's own repo comes first
    if not places:
        sys.exit('fill_input.py: STOPPED, no module has a saved list. Nothing was written to places.tsv')
    write(a.input/'places.tsv', lines(('module', 'repo', 'folder', 'files', 'same_hardware'), places))
    write(a.input/'skips.tsv', lines(('repo', 'path', 'reason'), skips))
    write(a.input/'agent-paths.tsv', lines(('kind', 'text'), agent_paths()))
    stale = [p for p in (a.input/'repo-index').glob('*/*.tsv') if p.relative_to(a.input/'repo-index').as_posix()[:-4] not in made]
    report += [(p.relative_to(a.input/'repo-index').as_posix()[:-4], 'old list in the input folder', '', 'no module of this repo any more; the program ignores it', '') for p in stale]
    report = sorted({tuple(BAD_NAME.sub(' ', str(x)) for x in r) for r in report}, key=lambda r: (r[1], r))
    write(a.input/'fill-report.tsv', lines(('repo', 'what', 'path', 'detail', 'modules'), report))
    print(f"{len(places)} modules in {len(made)} repos, {len(skips)} skips")
    print(f"{counts['files']} files; {counts['copy']} files that can be documents have a copy here, {counts['no copy']} have none")
    for what, n in sorted(collections.Counter(r[1] for r in report).items()):
        print(f'  {n:5} {what}')
    print('All of them by name:', a.input/'fill-report.tsv')


if __name__ == '__main__':
    main()
