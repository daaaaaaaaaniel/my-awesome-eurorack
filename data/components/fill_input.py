#!/usr/bin/env python3
"""Fill the input folder of the component program (spec/components/phases.md, 'The form of the input').

  python3 data/components/fill_input.py [--input FOLDER] [--here]

Runs on the Mac or in the container, before update.py. data/module-files.tsv says which files belong to which module. People keep
that list, and nothing here reads an old result. The other lists: data/modules.tsv (the modules, their repos, folders and pinned
commits), components-by-hand.tsv (answers that people worked out), inventory.tsv (the pinned commits of other repos), skips.tsv, components-skips.tsv and skip-panels.tsv. The saved file
lists and copies are those that data/repofile.py manages. This script downloads nothing and changes neither the file store nor
the backup: it only looks where the copies are.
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
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path, PurePosixPath

HERE = Path(__file__).resolve().parent
DATA = HERE.parent
sys.path.insert(0, str(DATA))
import by_hand
import repofile
from common import LEFT_OUT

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


def closest_folder(path, folders):
    return max((f for f in folders if inside(path, f)), key=lambda f: 0 if f == '.' else len(f)+1, default=None)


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


# skips.tsv lists folders without a row of their own. Some of them hold files that no module needs, others hold files of a module
# ('control sub-board, pooled in the X row', 'BOM of the main board'). Only the first kind is what the program means by a skip.
NOT_NEEDED = re.compile(r"supersed|\bolder|\bold\b|backup|\bbu\b|previous|obsolete|earlier|exclud|archived|experiment|\btests?\b|trial|stray|empty|"
                        r"desktop|not (a |an )?(eurorack|hardware|separate module|synth module|module)|same (module|board|passive|qplfo)|duplicate|moved copy|no row$|stub", re.I)


class Repo:
    """`listed`: the lines of module-files.tsv for this repo, {module: line}"""
    def __init__(self, name, modules, listed, types, report):
        self.name, self.modules, self.listed, self.types = name, modules, listed, types
        self.say = lambda *a: report.append((self.name, *a))
        self.files = {}          # path -> fingerprint
        self.named = {i: set() for i in listed}      # the files of the list; for a file inside an archive, the archive
        self.skips = {}
        self.shared = collections.Counter(folder_of(m['module_dir']) for m in modules)
        self.closest = {}
        self.commit = ''         # the one that the repo index comes from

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
            self.commit = self.commit or sha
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
        best = closest_folder(path, [folder_of(m['module_dir']) for m in self.modules])
        return [m['id'] for m in self.modules if folder_of(m['module_dir']) == best] if best else []

    def file_of(self, path):
        """The file itself, or the archive that it is in. A plain name can have a '!' too."""
        return path if path in self.files else path.split('!')[0]

    # ---------- does the list still fit? ----------
    def check(self):
        for i, r in self.listed.items():
            for f in [f for f in r['files'].split(SEPARATOR) if f]:
                base = self.file_of(f)
                if base in self.files:
                    self.named[i].add(base)
                else:
                    self.say('file in module-files.tsv not in the repo', f, '', i)
        for m in self.modules:
            i, folder = m['id'], folder_of(m['module_dir'])
            if m['note_repo']:
                self.say('module with files in another repo', '', m['note_repo'], i)
            if folder != '.' and not any(inside(p, folder) for p in self.files):
                self.say('folder of the module not in the repo', folder, '', i)
            if self.listed[i]['folder'] != ('' if self.shared[folder] > 1 else folder):
                self.say('folder in module-files.tsv does not fit', self.listed[i]['folder'],
                         'several modules share '+folder+', so it has to be empty' if self.shared[folder] > 1 else 'modules.tsv says '+folder, i)
            if not self.listed[i]['folder'] and not self.named[i]:
                self.say('module without files', m['module_dir'], 'nothing shows which files of the shared folder it has', i)

    def set_aside(self, skips, unusable, belongs):
        """skips.tsv: what no module needs, and what belongs to a module although it has no row of its own."""
        for s in unusable:
            if self.file_of(s['path']) in self.files:
                self.skips[s['path']] = s['reason']
            else:
                self.say('entry of components-skips.tsv not used', s['path'], 'no such file in the repo: '+s['reason'], '')
        for s in skips:
            path, reason = folder_of(s['module_dir']), s['reason']
            content = {path} if path in self.files else {p for p in self.files if inside(p, path)}
            if not content:
                self.say('entry of skips.tsv not used', path, 'no such file or folder in the repo: '+reason, '')
                continue
            users = [m['id'] for m in self.modules if m['id'] == belongs.get((self.name, s['module_dir'].strip('/')))]
            if not NOT_NEEDED.search(reason):
                users += [i for i, files in self.named.items() if files & content] or self.owners(path+'/')
            if users and path != '.':
                self.say('entry of skips.tsv is part of a module', path, reason, ' '.join(dict.fromkeys(users)))
            else:
                self.skips[path] = reason     # a file in it that the list names counts all the same

    def skipped(self, path):
        entry = max((s for s in self.skips if path == s or inside(path, s)), key=lambda s: 0 if s == '.' else len(s)+1, default=None)
        if entry is None:
            return False
        closest = closest_folder(path, [folder_of(m['module_dir']) for m in self.modules])
        return closest is None or path == entry or (0 if entry == '.' else len(entry)+1) > (0 if closest == '.' else len(closest)+1)

    def undecided(self):
        """Several modules share a folder, and the list gives one of its files to none of them."""
        named = set().union(*self.named.values())
        for path in sorted(self.files):
            if self.types.document(path) and path not in named and not self.skipped(path):
                ids = self.owners(path)
                if len(ids) > 1:
                    self.say('shared folder, module unknown', path, 'nobody has decided about this board' if self.types.only(path, 'board')
                             else 'given to no module', ' '.join(ids[:3])+(' ...' if len(ids) > 3 else ''))


# phases.md: Our list of the files of each module
def compare_lists(modules, listed, pins, report):
    """The modules of each repo, {repo: [module, ...]}. A module that `listed` lacks gets a line there, if it has its folder to itself.
    Otherwise, somebody has to decide which files it has, and the script stops."""
    known = {}
    for m in modules:
        if m['sha'].startswith('sha256:'):
            report.append((m['repo'], 'module without a repo', m['module_dir'], 'its documents are only on a web page, so the program only names it', m['id']))
        else:
            known[m['id']] = m
    missing = sorted(known.keys() - {r['module'] for r in listed}, key=lambda i: (len(i), i))
    folders = collections.Counter((m['repo'], folder_of(m['module_dir'])) for m in known.values())
    folders.update({(r['repo'], folder_of(r['folder'])) for r in listed
                    if r['folder'] and r['module'] in known and known[r['module']]['repo'] != r['repo']})
    given = collections.defaultdict(list)
    for r in listed:
        given[r['repo']] += [f for f in r['files'].split(SEPARATOR) if f]
    unclear = []
    for i in missing:
        repo, folder = known[i]['repo'], folder_of(known[i]['module_dir'])
        if folders[repo, folder] > 1 or any(closest_folder(f, [d for r, d in folders if r == repo]) == folder for f in given[repo]):
            unclear.append(i)
        else:
            listed.append(dict(module=i, repo=repo, folder=folder, files='', same_hardware='', note=''))
            report.append((repo, 'module not in module-files.tsv', folder, 'it has this folder to itself, so its boards and schematics count as new', i))
    if unclear:
        sys.exit("fill_input.py: STOPPED, nothing was changed. These modules of data/modules.tsv share their folder with other modules, or "
                 "data/module-files.tsv gives files in it to another module, so nobody knows which files are theirs: "
                 +', '.join(unclear)+". Add a line for each to data/module-files.tsv, with its repo, its folder and its files.")
    repos = collections.defaultdict(list)
    for r in listed:
        m = known.get(r['module'])
        if not m:
            report.append((r['repo'], 'module only in module-files.tsv', r['folder'], 'left out, because modules.tsv does not have it', r['module']))
            continue
        if r['same_hardware'] and r['same_hardware'] not in known:
            report.append((r['repo'], 'same hardware not used', '', r['same_hardware']+" isn't a module any more", r['module']))
        if r['repo'] == m['repo']:
            repos[r['repo']].append(dict(m, note_repo=''))
        else:
            repos[r['repo']].append(dict(m, repo=r['repo'], sha=pins.get(r['repo'], ''), module_dir=r['folder'] or '.',
                                         note_repo='modules.tsv says '+m['repo']+': '+r['note']))
    return known, repos


# phases.md: Our list of the files of each module
def check_ruled_out(listed, unusable):
    """A file that the list names counts, also if somebody has ruled it out. So no file may be in both tables."""
    ruled_out = {(s['repo'], s['path']) for s in unusable}
    both = [f"{r['module']}: {r['repo']} {f}" for r in listed for f in r['files'].split(SEPARATOR)
            if f and {(r['repo'], f), (r['repo'], f.split('!')[0])} & ruled_out]
    if both:
        sys.exit('fill_input.py: STOPPED, nothing was changed. data/module-files.tsv names these files, but data/components-skips.tsv rules them '
                 'out. Take each one out of the table where it is wrong:\n  '+'\n  '.join(both))


def pinned_commits():
    with open(DATA/'inventory.tsv', encoding='utf-8') as f:
        rows = [line.rstrip('\r\n').split('\t') for line in f][1:]
    return {r[1]: r[5] for r in rows if len(r) > 5 and r[5]}


# phases.md: The form of the input. The rules for this table are in data/by_hand.py.
def answers_by_hand(entries, modules, web):
    """The lines of by-hand.tsv. A mistake in the table stops the script, because an answer could get lost otherwise."""
    wrong = by_hand.problems(entries, modules)
    for e in entries:
        if e['documents'] and not all(by_hand.parts(e['fingerprints']) or ['']):
            wrong.append(e['module']+': has no fingerprint yet. Run python3 data/by_hand.py --write')
        m = modules.get(e['module'])
        if m and any(not re.match('https?://', d) for d in by_hand.parts(e['documents'])) and not os.path.isfile(
                os.path.join(repofile.STORE, 'trees', f"{m['repo']}@{m['sha']}")):        # by_hand.py would fetch it, but nothing here downloads
            wrong.append(e['module']+': no saved list of '+m['repo'])
    if wrong:
        sys.exit('fill_input.py: STOPPED, nothing was changed. data/components-by-hand.tsv has mistakes:\n  '+'\n  '.join(wrong))
    moved = collections.defaultdict(list)
    for e, document, _ in by_hand.changed(entries, modules, web):
        moved[e['module']].append(document)
    return [(e['module'], e['answer'], e['documents'], e['reason'], e['by'], SEPARATOR.join(moved[e['module']])) for e in entries]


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
    listed, all_modules, ruled_out = table('module-files.tsv'), table('modules.tsv', quoted=True), table('components-skips.tsv')
    check_ruled_out(listed, ruled_out)
    entries = answers_by_hand(by_hand.read(), {m['id']: m for m in all_modules}, by_hand.web_sources())
    known, modules = compare_lists(all_modules, listed, pinned_commits(), report)
    of_repo, left_out, unusable = by(listed, 'repo'), by(table('skips.tsv'), 'repo'), by(ruled_out, 'repo')
    belongs = {(r['repo'], r['skip_dir']): r['id'] for r in table('skip-panels.tsv')}
    skips, counts, made = [], collections.Counter(), {}
    pool = ThreadPoolExecutor(6)     # most of the time goes into reading the copies to check them
    for name in sorted(modules):
        repo = Repo(name, modules[name], {r['module']: r for r in of_repo[name] if r['module'] in known}, types, report)
        if not repo.load():
            for m in repo.modules:
                report.append((name, 'module left out', m['module_dir'], 'no saved list of the repo', m['id']))
            continue
        repo.check()
        repo.set_aside(left_out[name], unusable[name], belongs)
        repo.undecided()
        rows = []
        wanted = [(name, p, h) for p, h in repo.files.items() if types.document(p) and not repofile.for_agents(p)]
        found = dict(zip((p for _, p, _ in wanted), pool.map(lambda w: copies.find(*w), wanted)))
        for path, fingerprint in sorted(repo.files.items()):
            copy = ''
            if repofile.for_agents(path):
                counts['addressed to AI agents'] += 1
                report.append((name, 'copy left out', path, 'addressed to AI agents', ''))
            elif types.document(path) and repofile.left_out(name, path, h=fingerprint):
                copy = LEFT_OUT
                counts['too large'] += 1
                report.append((name, 'copy left out', path, 'a PDF or picture over 20 MB', ''))
            elif types.document(path):
                copy = found[path]
                counts['copy' if copy else 'no copy'] += 1
            rows.append((path, fingerprint, copy))
        counts['files'] += len(rows)
        made[name] = repo.commit
        write(a.input/'repo-index'/(name+'.tsv'), lines(('path', 'fingerprint', 'copy'), rows))
        skips += [(name, path, BAD_NAME.sub(' ', reason)) for path, reason in sorted(repo.skips.items())]
    # A copy of the list, without the notes
    places = [(r['module'], r['repo'], made[r['repo']], r['folder'], r['files'], r['same_hardware'] if r['same_hardware'] in known else '')
              for r in listed if r['module'] in known and r['repo'] in made]
    if not places:
        sys.exit('fill_input.py: STOPPED, no module has a saved list. Nothing was written to places.tsv')
    # The documents of these modules are only on a web page. The program can't read them, but they need a line in its results.
    places += [(m['id'], '', '', '', '', '') for m in all_modules if m['id'] not in known]
    write(a.input/'by-hand.tsv', lines(('module', 'answer', 'documents', 'reason', 'by', 'changed'), entries))
    write(a.input/'places.tsv', lines(('module', 'repo', 'commit', 'folder', 'files', 'same_hardware'), places))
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
