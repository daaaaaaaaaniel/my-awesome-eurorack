"""Shared input rules, output format and document diagnostics."""
import argparse
from functools import cache
from itertools import takewhile
import hashlib
import json
import os
import re
import tempfile
import zlib
from pathlib import Path
from xml.parsers import expat
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
LISTS = HERE.parents[1] / "spec/components/lists"
MIB = 1024 * 1024
MAX_FILE = 128 * MIB
MAX_TOTAL = 512 * MIB
MAX_ENTRIES = 10000
MAX_CELLS = 2_000_000
DRAWINGS = ("board", "schematic")
SAVED = ("local_repo document kind references quantity value footprint flat_pads drilled_pads connected "
         "mounting marks side manufacturer part_number lcsc mouser digikey "
         "tayda other_order_number title description maker_notes tolerance voltage power notes").split()
NOT_KNOWN = '?'                  # the quantity of a row that only says how many pieces somebody has ordered
MISSED = 'components missed'
TIME_RAN_OUT = 'the time ran out'     # it says nothing about the document itself
NOTHING_FOUND = 'no components found'
LEFT_OUT = 'left out'      # instead of a copy: a PDF or picture over 20 MB, see data/repofile.py
DOCS = "local_repo document kind fingerprint modules same_hardware new status files reason".split()
REPORT = "local_repo issue path detail".split()
EXTRACT = ("local_repo document kind status reason components skipped_rows omitted warnings "
           "gerbers drawn_on previous out_of_date saved_fingerprint tables left_out_rows").split()


class Problem(ValueError):
    """Only put public, relative information in a Problem."""


def message(error):
    if isinstance(error, Problem):
        return str(error)
    if isinstance(error,FileNotFoundError):
        return "file or required reader was not found"
    if isinstance(error,PermissionError):
        return "permission denied while reading a file"
    return {
        "ModuleNotFoundError":"required spreadsheet reader is not installed",
        "UnicodeDecodeError":"invalid text encoding",
        "OSError": "could not read file",
        "MemoryError": "memory limit",
        "ParseError": "damaged XML",
        "ExpatError": "invalid or unsafe XML",
        "BadZipFile": "damaged ZIP",
        "JSONDecodeError": "invalid JSON",
        "TimeoutExpired": TIME_RAN_OUT,
    }.get(type(error).__name__, "could not decode file (" + type(error).__name__ + ")")


def encode(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(',', ':'))


def digest(obj):
    return hashlib.sha256(encode(obj).encode()).hexdigest()


# The files in .state are compressed, because they repeat themselves a lot. The same content always gives the same bytes.
def read_state(path, default):
    if not path.exists():
        return default
    data = path.read_bytes()
    # Until 2026-12-26, they were plain JSON. The next run writes them again, compressed.
    if data[:1] in (b'{',b'['):
        return json.loads(data)
    try:
        return json.loads(zlib.decompress(data))
    except zlib.error as e:
        raise ValueError(f'{path} is damaged ({e})')


def write_state(path, obj):
    atomic(path, zlib.compress(encode(obj).encode(),6))


def atomic(path, data):
    # Commit each repo checkpoint and each TSV by rename. Do not touch equal files.
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(data, str):
        data = data.encode()
    if path.exists() and path.stat().st_size == len(data) and path.read_bytes() == data:
        return
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        try:
            tmp.write(data)
            tmp.flush()
            os.replace(tmp.name, path)
        finally:
            Path(tmp.name).unlink(missing_ok=True)


def tsv(path, fields, rows, quoted=False):
    # README.md, end of 'Check the source readings'. Backslashes and control characters are reversible.
    # `quoted`: a cell with a straight quotation mark is written as in a CSV file. Only generated BOMs are.
    def esc(v):
        text = plain(v)
        return '"'+text.replace('"','""')+'"' if quoted and '"' in text else text
    def plain(v):
        return str(v).replace("\\", "\\\\").replace("\n", "\\n").replace("\r", "\\r").replace("\t", "\\t")
    # Write a stream, not the whole collection of modules in memory.
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as tmp:
        try:
            tmp.write(('\t'.join(fields)+'\n').encode())
            for row in rows:
                tmp.write(('\t'.join(esc(row.get(k,'')) for k in fields)+'\n').encode())
            tmp.flush()
            if path.is_file() and path.stat().st_size==tmp.tell():
                tmp.seek(0)
                with path.open('rb') as before:
                    if all(chunk==before.read(len(chunk)) for chunk in iter(lambda:tmp.read(MIB),b'')):
                        return
            os.replace(tmp.name,path)
        finally:
            Path(tmp.name).unlink(missing_ok=True)


def read_table(path, required=(), output=False, quoted=False):
    """`output`: one of our own results. `quoted`: a generated BOM"""
    def decode(s):
        if quoted and s.startswith('"'):
            s = s[1:-1].replace('""','"')
        return re.sub(r'\\([nrt\\])', lambda m: dict(n='\n', r='\r', t='\t').get(m[1], '\\'), s)
    with path.open(encoding="utf-8-sig") as f:
        head = next(f, '').rstrip('\n').split('\t')
        if not set(required) <= set(head):
            raise Problem("missing headings in " + path.name)
        for n, line in enumerate(f, 2):
            if line == '\n':
                continue
            cols = line.rstrip('\n').split('\t')
            if len(cols) != len(head):
                raise Problem(f"wrong column count in {path.name}, row {n}")
            yield dict(zip(head, map(decode, cols) if output else cols))


def norm(s):
    return ''.join(c for c in s.replace('#','number').casefold() if c.isalnum())


# crutch-post-beta.md: Words in names
def outright_words(rows):
    """The words that say SMD or THT outright. They are at the top of the word list."""
    return [r['word'] for r in takewhile(lambda r:r['soldered'] and not r['kind'] and not r['package'],rows)]


def loose(text):
    """Points and brackets don't matter."""
    return ' '.join(re.findall(r'[^\W_]+',text.replace('.','')))


def tidy(text):
    """Without invisible characters, and with the usual hyphen"""
    return re.sub('[\u00ad\u200b-\u200d\u2060\ufeff]','',text).replace('\u2010','-').replace('\u2011','-')


# crutch-post-beta.md: Spelling of headings and cells (Links in Markdown)
LINKED = re.compile(r'!?\[([^\]\n]*)\]\((?:https?:)?[^)\s]*[/#.][^)\s]*(?:\s+"[^"\n]*")?\)',re.I)


def folded(text):
    """Two cells of a component say the same if these are equal."""
    return ''.join(text.split()).casefold()


# crutch-post-beta.md: Headings made of known words
SHOP_NAMES = {'lcsc':'lcsc','jlc':'lcsc','jlcpcb':'lcsc','mouser':'mouser','digikey':'digikey','tayda':'tayda',
              **dict.fromkeys(('arrow','farnell','newark','reichelt','rs','tme','conrad'),'other_order_number'),
              **dict.fromkeys(('manufacturer','manufacturers','mfr','mfgr','mfg','manuf','manf'),'part_number')}
FOR_NUMBER = '(?:parts?|numbers?|no|nr|num|pn|id|sku|ref|reference|code|order|optional)*'
NUMBER_HEADING = re.compile(FOR_NUMBER+'('+'|'.join(SHOP_NAMES)+')'+FOR_NUMBER)
FOR_ONE_MODULE = '(?:total|per|board|pcb|unit|kit|module)*'
QUANTITY_HEADING = re.compile(FOR_ONE_MODULE+'(qty|quantity)'+FOR_ONE_MODULE)


def known_words(name):
    for pattern,meaning in ((NUMBER_HEADING,SHOP_NAMES.get),(QUANTITY_HEADING,lambda _:'quantity')):
        m = pattern.fullmatch(name)
        if m and m[1]!=name:
            return meaning(m[1])
    return None


# crutch-post-beta.md: Cells that aren't part numbers
NUMBER_FIELDS = ('part_number','lcsc','mouser','digikey','tayda','other_order_number')


def is_number(cell):
    from patterns import NO_NUMBER          # patterns.py needs this file first
    cell = cell.strip()
    if re.search(r'\d',cell):
        return not NO_NUMBER.fullmatch(cell)
    return bool(re.fullmatch('[A-Z]+(?:-[A-Z]+)+',cell)) and not re.search('(?:^|-)(?:DO-NOT|NON|ON-ON|ON-OFF)(?:-|$)',cell)


# crutch-post-beta.md: Spelling of values and references (Values that say nothing)
def says_nothing(value,references):
    value = value.strip().casefold()
    names = [n.rsplit(':',1)[-1] for n in re.split(r'[\s,;]+',references.casefold()) if n]
    return value=='~' or bool(re.fullmatch('[a-z]{1,2}',value) and names and all(
        re.match('[a-z]*',n)[0]==value for n in names))


@cache
def reference_letters():
    return {r['letters'].upper() for r in read_table(LISTS/'reference-letters.tsv')}


# crutch-post-beta.md: Components that the maker calls optional
def is_optional(text):
    """Does the word stand by itself, between commas or brackets?"""
    return any(part.strip().casefold() in ('optional','opt') for part in re.split(r'[,()\[\]{}|]',text))


class Words:
    def __init__(self, folder=LISTS):
        def rows(name):
            return list(read_table(folder / (name + '.tsv')))
        self.files = {r['extension']: (r['what to do'], r['can be'].split(', '))
                      for r in rows('file-types')}
        self.fields = {norm(r['name']): r['meaning'].replace(' ', '_') for r in rows('field-names')}
        self.unclear = {norm(r['name']): r['meaning'].replace(' ', '_') for r in rows('unclear-field-names')}
        self.cells = {r['cell'].casefold(): r['meaning'] for r in rows('cell-words')}
        self.packages = {r['word'] for r in rows('component-words') if r['package'] == 'yes'}

        self.plain = outright_words(rows('component-words'))
        self.says = {norm(r['word']): r['soldered'] for r in rows('component-words') if r['word'] in self.plain}
        self.letters = {r['letters'].upper() for r in rows('reference-letters')}

    def heading(self, name):
        """What a heading or the name of a field means"""
        name = norm(name)
        return self.fields.get(name) or (None if name in self.unclear else known_words(name))

    def outright(self, s):
        """Does the text say SMD or THT in words?"""
        text = ' '+' '.join(re.findall(r'[^\W\d_]+|\d+',s.casefold()))+' '
        return any(' '+w+' ' in text for w in self.plain)

    def cell(self, s):
        text = s.strip().casefold()
        return self.cells.get(text, '') or ('not fitted' if self.cells.get(loose(text))=='not fitted' else '')

    # crutch-post-beta.md: Spelling of headings and cells
    def left_out(self, value):
        """Does a word in the value mean `not fitted`, also beside something else?"""
        text = ' '+loose(value.casefold())+' '
        return any(' '+cell+' ' in text for cell,meaning in self.cells.items() if meaning=='not fitted')

    # crutch-post-beta.md: Forms of the cells in a column
    def mounting(self, s):
        """SMD or THT, if the cell says nothing else. An addition in brackets doesn't matter."""
        return self.says.get(norm(re.sub(r'\([^()]*\)|\[[^\[\]]*\]','',s)), '')

    def clean(self, s):
        s = LINKED.sub(r'\1',tidy(s))
        return '' if not s.strip() or self.cell(s) == 'empty' else s


# spec-post-beta.md: Which files does the program look at?
@cache
def archive_separator():
    extensions = [re.escape(r['extension']) for r in read_table(LISTS/'file-types.tsv')
                  if r['can be']=='archive']
    return re.compile(r'\.(?:'+'|'.join(extensions)+')!',re.I)


def archive_parts(path):
    parts, start = [], 0
    for match in archive_separator().finditer(path):
        parts.append(path[start:match.end()-1])
        start = match.end()
    return parts+[path[start:]]


def archive_tail(path):
    parts = archive_parts(path)
    return '!'.join(parts[:-1]), '!' if len(parts)>1 else '', parts[-1]


# phases.md: The form of the input
def blocked(name, rules):
    parts = [p for p in re.split(r'[/\\]', '/'.join(archive_parts(name)).casefold()) if p not in ('', '.')]
    if not parts:
        return True
    for kind, word in rules:
        if ((kind == 'file' and parts[-1] == word)
            or (kind == 'end of file name' and parts[-1].endswith(word))
            or (kind == 'end of file name in folder' and parts[-2:-1] == [word.split('/')[0]] and parts[-1].endswith(word.split('/')[1]))
            or (kind == 'folder' and word in parts[:-1])
            or (kind == 'folders' and ('/' + word + '/') in ('/' + '/'.join(parts[:-1]) + '/'))
            or (kind == 'begin of name' and any(p.startswith(word) for p in parts))):
            return True
    return False


def index(root, repo):
    return list(read_table(root / 'repo-index' / (repo + '.tsv'), ('path','fingerprint','copy')))


def inputs(root, repos=None):
    for name in ('places', 'skips', 'agent-paths', 'by-hand'):
        if not (root / (name + '.tsv')).is_file():
            raise Problem("missing " + name + ".tsv")
    rules = [(r['kind'], r['text'].casefold()) for r in
             read_table(root/'agent-paths.tsv', ('kind','text'))]
    if not rules or any(not s or k not in {'file','end of file name','end of file name in folder','folder','folders','begin of name'}
                        or k == 'end of file name in folder' and s.count('/') != 1
                        for k,s in rules):
        raise Problem("empty or invalid agent-paths.tsv")
    places, skips = [], []
    if repos is None:
        places = list(read_table(root/'places.tsv', ('module','repo','commit','folder','files','same_hardware')))
        skips = list(read_table(root/'skips.tsv', ('repo','path','reason')))
        repos = sorted({r['repo'] for r in places if r['repo']})
    if any(not re.fullmatch(r'[^/\\]+/[^/\\]+', r) or set(r.split('/')) & {'.','..'} for r in repos):
        raise Problem('invalid repo name in places.tsv')
    if len({saved_name(repo) for repo in repos}) != len(repos):
        raise Problem('two repos would use the same saved file name')
    for repo in repos:
        try:
            if any(r['copy'] and (root/r['copy']).is_file() for r in index(root, repo)):
                return places, skips, rules, repos
        except (ValueError, OSError):
            continue
    raise Problem("no copy found in the indexed repos")


CURRENT = HERE/'current'         # the results of the newest run


def options():
    p = argparse.ArgumentParser(description='README.md in this folder describes how to run the program.')
    p.add_argument('--input', type=Path, default=HERE/'input', help='default: input/ beside the code')
    p.add_argument('--output', type=Path, default=CURRENT, help='default: current/ beside the code. Another folder is only for trials')
    args = p.parse_args()
    if args.output.resolve().is_relative_to(args.input.resolve()):
        p.error('please use an output folder outside the input')
    return args.input, args.output


def bounded(stream, limit=MAX_FILE):
    data = stream.read(limit+1)
    if len(data) > limit:
        raise Problem("file size limit")
    return data


# README.md: Limits. Reject internal entities before any XML library
# sees the bytes. An external Eagle DOCTYPE is inert. Nothing resolves external data.
def check_xml(data):
    if len(data) > 64*MIB:
        raise Problem("XML size limit")
    p = expat.ParserCreate()
    count = depth = 0
    def start(tag, attrs):
        nonlocal count, depth
        count += 1
        depth += 1
        if depth > 128 or count > 1_500_000:
            raise Problem('XML structure limit')
    def end(tag):
        nonlocal depth
        depth -= 1
    def refuse(*args):
        raise Problem('XML entity disabled')
    p.StartElementHandler, p.EndElementHandler = start, end
    p.EntityDeclHandler = p.ExternalEntityRefHandler = refuse
    p.Parse(data, True)


def xml(data):
    check_xml(data)
    return ET.fromstring(data)


def join_references(names):
    """`R1, R2`. A comma that belongs to a name gets a backslash."""
    return ', '.join(n.replace('\\','\\\\').replace(',','\\,') for n in names)


def split_references(text):
    names = ['']
    for piece in re.findall(r', |\\.|[^\\,]+',text,re.S):
        if piece==', ':
            names.append('')
        else:
            names[-1] += piece[1:] if piece[0]=='\\' else piece
    return names


class Reading:
    """spec-post-beta.md: What does the program save? One reading per document."""
    def __init__(self, words):
        self.words = words
        self.rows = []
        self.omitted, self.warnings = set(), set()
        self.skipped = 0
        self.info = {}

    def finish(self, together=False):
        """`together`: components that are equal in everything except their references share one row."""
        # crutch-post-beta.md: Things that aren't components. If nothing on the board is connected, the board doesn't show it.
        if not any(row.get('connected')=='yes' for row in self.rows):
            for row in self.rows:
                row.pop('connected',None)
        if together:
            groups = {}
            for row in self.rows:
                facts = {k:v for k,v in row.items() if k!='references'}
                groups.setdefault(tuple(sorted((k,str(v)) for k,v in facts.items())),(facts,[]))[1].append(row.get('references',''))
            self.rows = [dict(facts,references=join_references(refs),quantity=len(refs)) for facts,refs in groups.values()]
        reading = dict(rows=self.rows, skipped_rows=self.skipped, omitted=' | '.join(sorted(self.omitted)),
                       warnings=' | '.join(sorted(self.warnings)), **self.info)
        # Bad Unicode from one JSON file must not break the repo's final write.
        for row in [reading,*self.rows]:
            for value in row.values():
                if isinstance(value,str):
                    value.encode('utf-8')
        return reading

    def add(self, row, fields=(), marks=()):
        # spec-post-beta.md: How does the program read BOMs and placement files?
        # Reuse the same logic for authors' custom properties.
        w = self.words
        marks = set(marks)
        included = False
        extra = []
        values = {}         # field -> the different things that it says, in the order of the columns
        notes = []
        for name, key, raw in fields:
            val = w.clean(raw)
            cell = w.cell(val)
            if cell == 'not fitted':
                marks.add('not fitted')
            if key in NUMBER_FIELDS and val and not is_number(val):
                if cell!='not fitted' and folded(val)!='undefined':
                    notes.append(val)
                continue
            if key in ('fitted','not_fitted'):
                if cell == ('yes' if key == 'not_fitted' else 'no'):
                    marks.add('not fitted')
                if cell == ('no' if key == 'not_fitted' else 'yes'):
                    included = True
                if val and not cell:
                    self.warnings.add(f"unknown {name} cell {val}")
            elif key == 'other_order_number':
                if val:
                    extra.append((name,val))
            elif key in ('ignore','x','y','rotation'):
                continue
            elif not key:
                self.omitted.add(name)
            elif val:
                values.setdefault(key, {}).setdefault(folded(val), val)
        for k, choices in values.items():
            if k == 'reference':
                k = 'references'
            if row.get(k):
                # GAP: Preserve the native design field when a custom field
                # maps to the same destination with a different value.
                if set(choices)!={folded(row[k])}:
                    self.warnings.add('kept native '+k+' for '+row.get('references',''))
                continue
            if len(choices) > 1:
                self.warnings.add('conflicting ' + k)
                row[k] = ''
            else:
                row[k] = next(iter(choices.values()))
        if notes:
            row['maker_notes'] = ' | '.join(dict.fromkeys(filter(None,[row.get('maker_notes','')]+notes)))
        if says_nothing(row.get('value') or '',row.get('references') or ''):
            row['value'] = ''
        shop = row.pop('shop','')
        unknown = []
        for heading, number in extra:
            field = w.fields.get(norm(shop))
            if field in ('lcsc','mouser','digikey','tayda') and row.get(field, number) == number:
                row[field] = number
            else:
                unknown.append((shop or heading) + ': ' + number)
        if unknown:
            row['other_order_number'] = ' | '.join(unknown)
        if 'mounting' in row:
            said = w.mounting(row['mounting'])
            if said or not row['mounting'].strip():
                row['mounting'] = said
            else:
                self.warnings.add('unknown mounting ' + row.pop('mounting'))
        if w.left_out(row.get('value') or ''):
            marks.add('not fitted')
        if any(is_optional(row.get(k) or '') for k in ('value','description','title','maker_notes')):
            marks.add('optional')
        if marks:
            row['marks'] = ' | '.join(sorted(marks))
            if included and 'not fitted' in marks:
                self.warnings.add('conflicting fitting instructions for '+row.get('references',''))
        self.rows.append(row)

    def custom(self, items):
        # A column for notes only counts in BOMs.
        meanings = [(k,self.words.heading(k),v) for k,v in items]
        return [(k,None if key=='maker_notes' else key,v) for k,key,v in meanings]


# spec-post-beta.md: How does the program read boards, schematics and iBOMs?
def pads(flat, drilled):
    surface = set(flat)
    return dict(flat_pads=len(surface), drilled_pads=len(set(drilled) - surface))


def saved_name(repo):
    return repo.replace('/','_')+'.tsv'


def state_dir(out, repo):
    return out/'.state'/digest(repo)


def pending(state,path,kind=''):
    return state/'pending'/digest((path,kind))


def code_stamp(*files):
    def stamp(file):
        name,_,section = file.partition('/')
        source = (HERE/(name+'.py')).read_bytes()
        if name=='patterns':
            early,_,third = source.partition(b'# Step 3 patterns')
            source = {'':early, '3':third}[section]
        return hashlib.sha256(source).hexdigest()
    return digest([(file,stamp(file)) for file in files])


def worker_limits():
    # Resource ceiling per Linux worker and its pdftotext child. Restrict math
    # libraries that some installations of openpyxl import indirectly.
    import resource
    os.environ['OPENBLAS_NUM_THREADS'] = '1'
    os.environ['OMP_NUM_THREADS'] = '1'
    for limit,cap in [(resource.RLIMIT_AS,1536*MIB),(resource.RLIMIT_FSIZE,MAX_TOTAL)]:
        soft,hard = resource.getrlimit(limit)
        if soft==-1 or soft>cap:
            resource.setrlimit(limit,(cap,hard))


WORKERS = 2


def parallel(fn, jobs, workers=WORKERS):
    """Run fn for each repo, and yield the outcomes in the order of the jobs. A long repo doesn't hold up the others:
    as soon as a worker is free, it gets the next job. Outcomes that are ready early wait here for their turn."""
    from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
    from collections import deque
    with ProcessPoolExecutor(max_workers=workers,initializer=worker_limits) as pool:
        jobs = iter(jobs)
        queue,running = deque(),set()
        while True:
            while len(running)<workers and (job:=next(jobs,None)) is not None:
                future = pool.submit(fn,*job)
                queue.append((job[0],future))
                running.add(future)
            while queue and queue[0][1].done():
                repo,future = queue.popleft()
                try:
                    yield repo, future.result(), ''
                except Exception as err:
                    yield repo, None, message(err)
            if not queue:
                return
            running = wait(running,return_when=FIRST_COMPLETED).not_done
