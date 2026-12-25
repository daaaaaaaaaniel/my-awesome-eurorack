"""Patterns specified in crutch-beta.md."""
import csv
import io
import re
import subprocess
import tempfile
from collections import Counter
from html.parser import HTMLParser
from pathlib import PurePosixPath

from common import Problem, bounded, archive_parts, archive_tail, norm


# crutch-beta.md: References in a row of a BOM
REF = re.compile(r'([a-z]+(?:_[a-z]+)*)(\d+)(?:_[a-z0-9]+|[a-z]+)?', re.I)
RANGE = re.compile(r'([a-z]+(?:_[a-z]+)*)(\d+)-\1(\d+)', re.I)


def quantity(s):
    m = re.fullmatch(r'(?:x\s*(\d+)|(\d+)(?:\s*x)?)', s.strip(), re.I)
    return int(m[1] or m[2]) if m else None


def reference_words(cell):
    text = []
    depth = 0
    for c in cell:
        if c in '([{':
            depth += 1
        elif c in ')]}':
            depth = max(0, depth - 1)
        elif not depth and c != '*':
            text.append(c)
    # Remove space around hyphens without backtracking through long whitespace.
    tokens = re.split(r'[\s,;]+', re.sub(r' *- *', '-', ' '.join(''.join(text).split())))
    words = []
    for word in tokens:
        pair = RANGE.fullmatch(word)
        if pair:
            start, end = int(pair[2]), int(pair[3])
            if start > end:
                continue
            if end-start > 10000 or len(words)+end-start > 10000:
                raise Problem('reference range limit')
            width = len(pair[2]) if pair[2].startswith('0') else 0
            words.extend(pair[1] + str(i).zfill(width) for i in range(start,end+1))
        elif word:
            words.append(word)
    return words


def references(cell, qty=None, *, recognizing=False):
    words = reference_words(cell)
    if not recognizing and len(words) == qty:
        return words
    return [word for word in words if (m := REF.fullmatch(word))
            and (not recognizing or len(m[2]) <= 3)]


# crutch-beta.md: Limits for the columns of a table
def most(hits, total):
    return hits * 2 > total


def reference_column(cells, named=False):
    seen = Counter()
    hits = 0
    for cell in cells:
        refs = references(cell, recognizing=True)
        hits += bool(refs) and (named or len(refs)==len(reference_words(cell)))
        seen.update(s.casefold() for s in refs)
    return most(hits, len(cells)) and (named or (seen.total() - len(seen))*10 <= seen.total())


# crutch-beta.md: Columns in a PDF or a text file
def layout(text, notices=None):
    lines = []
    for line in text.splitlines():
        cells = [(m.start(),m.end(),m[0]) for m in re.finditer(r'[^ ]+(?: [^ ]+)*', line)]
        if cells:
            lines.append(cells)
    template = max(lines, key=len, default=[])
    if len(template)>1024 or len(template)*len(lines)>2_000_000:
        raise Problem('layout size limit')
    rows = []
    for cells in lines:
        if len(cells) == len(template):
            rows.append([v for _,_,v in cells])
            continue
        row = [''] * len(template)
        for start,end,val in cells:
            # Positive for overlap, negative for a gap. max keeps the first tie.
            i = max(range(len(row)), key=lambda j: min(end,template[j][1])-max(start,template[j][0]))
            if row[i] and notices is not None:
                notices.add('joined cells assigned to the same column')
            row[i] = (row[i]+' '+val).strip()
        rows.append(row)
    return rows


# crutch-beta.md: Gerbers: layers and holes
def layer(path, data=b''):
    name = archive_parts(path)[-1].rsplit('/',1)[-1].casefold()
    ext = name.split('.')[-1]
    if ext in ('drl','xln','exc','drd'):
        return 'drill'
    flag = re.search(rb'FileFunction,([^*%\r\n]+)', data, re.I)
    if flag:
        desc = flag[1].decode('ascii', 'ignore').lower()
        role = 'paste' if 'paste' in desc else 'mask' if 'mask' in desc else ''
        side = 'F' if 'top' in desc else 'B' if 'bot' in desc else ''
        return side+role if side and role else ''
    known = {'gtp':'Fpaste','gbp':'Bpaste','gts':'Fmask','gbs':'Bmask'}
    if ext in known:
        return known[ext]
    role = 'paste' if 'paste' in name else 'mask' if 'mask' in name else ''
    side = 'F' if re.search(r'top|front|(?<![a-z0-9])f(?![a-z0-9])',name) else (
           'B' if re.search(r'bot|back|(?<![a-z0-9])b(?![a-z0-9])',name) else '')
    return side+role if side and role else ''


def duplicated(group):
    return any(n > 1 for n in Counter(g['layer'] for g in group
                                      if g['layer'] not in ('', 'drill')).values())


def parent(path):
    archive, sep, inner = archive_tail(path)
    folder = str(PurePosixPath(inner).parent)
    return archive + sep + ('' if sep and folder == '.' else folder + '/')


def gerber_groups(members):
    batches = {}
    for m in members:
        path = m['path']
        key = archive_tail(path)[0] or parent(path)
        batches.setdefault(key, []).append(m)
    for name, batch in batches.items():
        if not name.endswith('/') and duplicated(batch):
            sub = {}
            for m in batch:
                sub.setdefault(parent(m['path']), []).append(m)
            yield from sub.items()
        else:
            yield name, batch


def on_hole(x, y, hx, hy):
    return round((x-hx)**2 + (y-hy)**2, 12) < 0.04


def component_hole(d):
    return 0.6 <= d <= 1.6


# crutch-beta.md: Files that only look like documents
def leftover(path):
    parts = re.split(r'[/\\]', '/'.join(archive_parts(path)).casefold())
    return '__macosx' in parts[:-1] or parts[-1].startswith(('._','~$'))


# crutch-beta.md: File names that say BOM
def bom_name(path):
    return 'bom' in archive_tail(path)[2].rsplit('/',1)[-1].casefold()


# crutch-beta.md: Encoding of a text file
def decode_text(data):
    if data.startswith((b'\xff\xfe', b'\xfe\xff')):
        return data.decode('utf-16'), ''
    if b'\0' in data:
        codec = 'utf-16-le' if data[1::2].count(0)>=data[::2].count(0) else 'utf-16-be'
        return data.decode(codec), 'assumed '+codec.upper()
    try:
        return data.decode('utf-8-sig'), '' if data.startswith(b'\xef\xbb\xbf') else 'assumed UTF-8'
    except UnicodeDecodeError:
        return data.decode('cp1252',errors='replace'), 'read as Windows-1252'


# crutch-beta.md: Where a table begins and ends
def boundaries(rows, words):
    if not rows:
        return
    def score(row):
        return sum(norm(c) in words.fields for c in row)
    best = max(rows,key=score)
    if not score(best):
        yield [],rows
        return
    start = rows.index(best)+1
    key = list(map(norm,best))
    for n in range(start,len(rows)):
        if list(map(norm,rows[n]))==key:
            yield best,rows[start:n]
            start=n+1
    yield best,rows[start:]


# crutch-beta.md: Forms of values and quantities
NUMBER = r'(?:[0-9]+(?:[.,][0-9]+)?|[.,][0-9]+)'
UNIT = r'(?:ω|r|ohm|f|h|hz)'
VALUE = re.compile(NUMBER + r'(?:[pnuµμmkg]\d*'+UNIT+'?|'+UNIT+r'\d*)',re.I)
SHAPES = {'tolerance':re.compile(NUMBER+'%'), 'voltage':re.compile(NUMBER+'v', re.I),
          'power':re.compile(NUMBER+r'(?:/\d+)?w',re.I)}


def passive(group):
    return bool(group) and all(re.fullmatch(r'[rcl]\d+(?:_\d+)?',v,re.I) for v in group)


def multiple(cell):
    return 'x' in cell.lower() and quantity(cell) is not None


# crutch-beta.md: Names of libraries in footprints
def footprint_name(text):
    return text.split(':',1)[-1]


def library_name(text):
    return text.split(':',1)[0] if ':' in text else ''


# spec-beta.md: How does the program find a word in a name?
def word_tokens(name):
    return re.findall(r'[^\W\d_]+|\d+',name.casefold())


# crutch-beta.md: Where a table begins and ends
class HtmlTables(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tables = []
        self.stack = []
        self.cell = None

    def handle_starttag(self, tag, attrs):
        if tag == 'table':
            self.stack.append([])
        elif self.stack:
            if tag == 'tr':
                self.stack[-1].append([])
            if tag in ('td','th') and self.stack[-1]:
                self.cell = []
            if tag == 'br' and self.cell is not None:
                self.cell.append(' ')

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)

    def handle_endtag(self, tag):
        if not self.stack:
            return
        if tag in ('td','th') and self.cell is not None and self.stack[-1]:
            self.stack[-1][-1].append(''.join(self.cell).strip())
            self.cell = None
        if tag == 'table':
            self.tables.append(self.stack.pop())


def text_tables(text, ext, notices=None):
    if ext in ('md','markdown','html','htm'):
        parser = HtmlTables()
        parser.feed(text)
        parser.close()
        yield from parser.tables
        if ext in ('html','htm'):
            return
        # GAP: For Markdown use pipe tables and HTML tables.
        table = []
        for line in text.splitlines()+['']:
            if '|' in line:
                row = [s.strip() for s in line.strip().strip('|').split('|')]
                if not all(re.fullmatch('[:= -]*',s) for s in row):
                    table.append(row)
            else:
                if len(table)>=2:
                    yield table
                table = []
        return
    if ext in ('csv','tsv','txt','pos'):
        # Detect the actual separator, including tab-delimited .csv exports.
        order = '\t,;' if ext in ('tsv','txt','pos') else ',\t;'
        best, score = [], (0,0)
        for delim in order:
            if delim not in text:
                continue
            try:
                rows = list(csv.reader(io.StringIO(text, newline=''), delimiter=delim, strict=True))
            except csv.Error:
                continue
            counts = Counter(len(r) for r in rows if len(r)>1)
            if counts:
                common = max((n,width) for width,n in counts.items())
                if common > score and (ext in ('csv','tsv') or delim=='\t' or
                                        common[0]*2 > len(rows)):
                    score, best = common, rows
        if best:
            yield best
            return
        if ext in ('csv','tsv'):
            if '"' in text and any(d in text for d in order):
                raise Problem("invalid delimited text")
            yield [[line] for line in text.splitlines()]
            return
    if ext=='rst' and '|' in text:
        yield [[s.strip() for s in x.strip().strip('|').split('|')] for x in text.splitlines()
               if x.strip() and not x.startswith('+')]
        return
    if ext=='pos':
        text = re.sub(r'(?m)^# (?=\S)', '  ',text)
    yield layout(text,notices)


def pdf_text(data):
    # crutch-beta.md: Columns in a PDF or a text file. Give Poppler no path or URL.
    # phases.md, 'Runs that differ': the file must be in the computer's own temporary folder. In an output folder
    # that the Mac shares with the container, a file that is already deleted can't always be read back.
    with tempfile.TemporaryFile() as stream:
        try:
            proc = subprocess.run(['pdftotext','-layout','-','-'], input=data, stdout=stream,
                                  stderr=subprocess.DEVNULL, timeout=40, cwd=tempfile.gettempdir())
        except FileNotFoundError as e:
            raise Problem("pdftotext is unavailable") from e
        if proc.returncode:
            raise Problem("pdftotext could not read PDF")
        stream.seek(0)
        return bounded(stream, 32*1024*1024).decode('utf8')


# Step 3 patterns
# crutch-beta.md: Solder stencils and front panels
def name_reason(path,kind,files=()):
    def words(name):
        token = norm(name)
        if 'stencil' in token:
            return 'solder stencil'
        token = token.replace('panelized','').replace('panelised','')
        if kind=='gerbers' and any(x in token for x in ('panel','frontplate','faceplate')):
            return 'front panel'
        return ''
    if kind not in ('board','gerbers'):
        return ''
    parts = '/'.join(archive_parts(path)).rstrip('/').split('/')
    name = parts[-1]
    if kind=='gerbers' and norm(name.rsplit('.',1)[0]) in ('gerber','gerbers') and len(parts)>1:
        name=parts[-2]
    reason = words(name)
    if kind=='gerbers' and files and not reason:
        labels = [words(archive_tail(f)[2].split('/')[-1]) for f in files]
        if all(labels):
            reason = ' / '.join(sorted(set(labels)))
    return reason


# crutch-beta.md: Versions
VERSION = re.compile(r'(?<![^\W_])(?:rev|v)[\W_]*(\d+(?:\.\d+)*)([a-z]?)',re.I)
BACKUP = re.compile(r'backup|autosave|-bak',re.I)


def strip_tokens(text,pattern):
    result, start = '',0
    for match in pattern.finditer(text):
        result+=re.sub(r'[\W_]+$','',text[start:match.start()])
        start=match.end()
        while start<len(text) and not text[start].isalnum():
            start+=1
    return result+text[start:]


def version(path):
    numbers,cleaned = [],[]
    for part in '/'.join(archive_parts(path)).casefold().split('/'):
        if not part or part=='/':
            continue
        for match in VERSION.finditer(part):
            fields = list(map(int,match[1].split('.')))
            while len(fields)>1 and fields[-1]==0:
                fields.pop()
            numbers.append((tuple(fields),match[2]))
        stem,dot,ext=part.rpartition('.')
        if not dot or not re.fullmatch('[a-z][a-z_0-9-]*',ext) or VERSION.match(ext):
            stem,dot,ext=part,'',''
        name = strip_tokens(stem,VERSION)+dot+ext
        if name:
            cleaned.append(name)
    return '/'.join(cleaned),tuple(numbers)


# crutch-beta.md: Backups
def backup_key(path):
    base = archive_tail(path)[2].rstrip('/').split('/')[-1].casefold()
    # Preserve the extension when the last word of the stem is removed.
    stem,dot,ext = base.rpartition('.')
    if not dot or not re.match('[a-z]',ext):
        stem,dot,ext = base,'',''
    return strip_tokens(strip_tokens(stem,VERSION),BACKUP)+dot+BACKUP.sub('',ext)


# crutch-beta.md: The same board in two files
def board_signature(rows):
    footprints,values = Counter(),Counter()
    for ref,footprint,value in rows:
        if ref:
            key = ref,footprint_name(footprint).casefold()
            footprints[key]+=1
            values[key,value]+=1
    return len(rows),footprints,values


def contained(small,large):
    n,parts,values = small
    return (n>0 and (parts & large[1]).total()*10>=9*n
            and (values & large[2]).total()*2>=n)


# crutch-beta.md: Boards and their placement files
def placement_choice(scores,n):
    top = max(scores.values(),default=0)
    if top*2<=n:
        return '', 'no board matches more than half'
    winners = [name for name,score in scores.items() if score==top]
    if len(winners)!=1:
        return '', 'equal matches on several boards'
    return winners[0],''


# Step 4 patterns
# crutch-beta.md: Placeholders for references
def placeholder(ref):
    return not ref.strip() or '*' in ref or '?' in ref


