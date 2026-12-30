"""Patterns specified in crutch-post-beta.md."""
import csv
import io
import re
import subprocess
import tempfile
from collections import Counter
from decimal import Decimal
from functools import lru_cache
from html import unescape
from html.parser import HTMLParser
from pathlib import PurePosixPath

from common import Problem, bounded, archive_parts, archive_tail, norm, reference_letters


# crutch-post-beta.md: References in a row of a BOM
CHANNEL = r'(?:[a-z0-9]{1,3}:)?'      # Eagle writes `A:R8` for the R8 of channel A
REF = re.compile('('+CHANNEL+r'[a-z]+(?:_[a-z]+)*)(\d+)(?:_[a-z0-9]+|[a-z]+)?', re.I)
RANGE = re.compile(r'([a-z]+(?:_[a-z]+)*)(\d+)-\1(\d+)', re.I)
SHORT_RANGE = re.compile(r'([a-z]+(?:_[a-z]+)*)(\d+)-(\d+)', re.I)


def quantity(s):
    m = re.fullmatch(r'(?:x\s*(\d+)|(\d+)(?:\s*x)?)', s.strip(), re.I)
    return int(m[1] or m[2]) if m else None


def short_dashes(text):
    return re.sub('[\u2013\u2014]','-',text)


def letters_of(word):
    """The letters at the beginning of a reference, without the name of a channel, as in `A:R8`"""
    return re.match('[A-Z]*',word.rsplit(':',1)[-1].upper())[0]


def reference_words(cell):
    cell = short_dashes(cell)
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


def full_references(words):
    """`R3 5 9` as `R3 R5 R9`. Nothing if a word is neither a reference nor a short number behind one."""
    result, letters = [], ''
    for word in words:
        m = REF.fullmatch(word)
        if m:
            letters = m[1]
        elif not letters or not re.fullmatch(r'\d{1,4}',word):
            return []
        result.append(word if m else letters+word)
    return result


def ascending(words):
    numbers = [int(m[0]) for w in words if (m := re.search(r'\d+$',w))]
    return len(numbers)==len(words) and all(a<b for a,b in zip(numbers,numbers[1:]))


def with_short_ranges(words, qty):
    """`J1-3` as `J1 J2 J3`, if there are as many references then as the quantity says"""
    result = []
    for word in words:
        m = SHORT_RANGE.fullmatch(word)
        if m and int(m[2])<int(m[3])<=int(m[2])+qty:
            result.extend(m[1]+str(i) for i in range(int(m[2]),int(m[3])+1))
        else:
            result.append(word)
    return result if len(result)==qty else words


def named_reference(word):
    """A name such as `C_LED`, or one that Eagle has made up, such as `U$3`"""
    m = re.fullmatch(r'([a-z]+)_[\w+-]+',word,re.I)
    return bool(m) and m[1].upper() in reference_letters() or bool(re.fullmatch(r'[a-z]{1,3}\$\d+',word,re.I))


def names(words):
    """Are these references, although only spaces separate them? `IC SOCKET` and `Red LED` aren't."""
    if all(REF.fullmatch(w) or named_reference(w) or re.fullmatch(r'[A-Z]+_[A-Z\d_]+',w) for w in words):
        return True
    return len(words)>2 and all(w==w.upper() for w in words) and any(re.match(r'[A-Z]+\d',w) for w in words)


def references(cell, qty=None, *, searching=False, recognizing=False):
    """`searching`: the program still looks for the columns. `recognizing`: it asks if this is a reference."""
    words = reference_words(cell)
    if ',' in cell and (searching or recognizing or len(words) == qty or not qty and ascending(words)):
        words = full_references(words) or words
    looking = searching or recognizing
    if qty and not looking and len(words) != qty:
        words = with_short_ranges(words, qty)
    if not recognizing and len(words) == qty and (qty == 1 or re.search('[,;-]',short_dashes(cell)) or names(words)):
        return words
    found = [word for word in words if (m := REF.fullmatch(word)) and (not recognizing or len(m[2]) <= 3)
             or not looking and named_reference(word)]
    if looking:
        return found
    # `HEX NUT M3` contains no reference: a word stands in front of it, and nobody uses these letters for references.
    front = next((i for i,w in enumerate(words) if re.fullmatch(r'[^\W\d_]{2,}',w)),len(words))
    group = Counter(letters_of(w) for w in found if REF.fullmatch(w) and re.fullmatch(r'\D*\d{1,2}(?:\D.*)?',w))
    return [w for w in found if words.index(w)<front or named_reference(w) or letters_of(w) in reference_letters() or group[letters_of(w)]>1]


# crutch-post-beta.md: Lists of references over several rows
def only_references(cell, first=True):
    words = reference_words(cell) if len(cell)<=2000 else []
    return bool(words) and bool(full_references(words if first else ['R1']+words))


# crutch-post-beta.md: Columns in a PDF or a text file (Two narrow columns can run into each other)
def numbered_references(cell, letters):
    """The references in a cell such as `7 C13` or `2 D1, D2`."""
    m = re.fullmatch(r'\s*\d+\s+(\D.*)',cell,re.S)
    if not m:
        return ''
    return m[1] if known_references(m[1],letters) else ''


def known_references(cell, letters):
    """Does the cell consist only of references with letters from the word list?"""
    return only_references(cell) and all(letters_of(r) in letters for r in full_references(reference_words(cell)))


def joined_rows(rows):
    result = []
    for row in rows:
        if result:
            before = result[-1]
            width = max(len(before),len(row))
            a,b = (list(r)+['']*(width-len(r)) for r in (before,row))
            both = [i for i in range(width) if a[i].strip() and b[i].strip()]
            if (len(both)==1 and a[both[0]].rstrip().endswith((',',';')) and
                    only_references(a[both[0]]) and only_references(b[both[0]],False)):
                result[-1] = [(x+' '+y).strip() for x,y in zip(a,b)]
                continue
        result.append(row)
    return result


# crutch-post-beta.md: Titles in a BOM
class Table(list):
    """Rows of a table, with the heading that stands above it in a Markdown file."""
    title = ''


def title_of(row):
    filled = [v.strip() for v in row if v.strip()]
    if len(filled)==1 and not references(filled[0],searching=True) and quantity(filled[0]) is None:
        return filled[0]
    return ''


def running_titles(rows, first, counts):
    """The closest title above each row, or nothing if that one doesn't count."""
    titles, title = [], first
    for row in rows:
        new = title_of(row)
        if new:
            title = new if counts(new) else ''
        titles.append(title)
    return titles


# crutch-post-beta.md: Limits for the columns of a table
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


# crutch-post-beta.md: Columns in a PDF or a text file
def layout(text, notices=None, single_spaces=False):
    """`single_spaces`: in a text file, one space also separates two cells if the next word begins where a column begins."""
    lines = []
    for line in text.splitlines():
        cells = [(m.start(),m.end(),m[0]) for m in re.finditer(r'[^ ]+(?: [^ ]+)*', line)]
        if cells:
            lines.append(cells)
    if single_spaces:
        begins = column_starts([[start for start,_,_ in cells] for cells in lines if len(cells)>=3])
        columns = {place for place,n in begins.items() if n>=begins.enough}
        lines = [[part for cell in cells for part in split_at(cell,columns)] for cells in lines]
    return into_columns(lines,notices)


class Starts(Counter):
    enough = 0


def column_starts(lines):
    """How many lines have the beginning of a cell at each place, and how many make a column. `lines`: with three or more cells"""
    begins = Starts(place for starts in lines for place in set(starts))
    begins.enough = max(3,len(lines)*12/100)
    return begins


def split_at(cell,columns):
    start,end,text = cell
    places = [start,*(start+m.end() for m in re.finditer(' ',text) if start+m.end() in columns),end+1]
    return [(a,b-1,text[a-start:b-1-start]) for a,b in zip(places,places[1:])]


def into_columns(lines, notices=None):
    """`lines`: the cells of each line, as (left end, right end, text)"""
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


# crutch-post-beta.md: Columns in a PDF or a text file (Second way, with the positions of the words)
SAME_LINE = .45                     # of the height of the smaller word
SPACES = .08, 1                     # all distances between two words that count as a space, in heights of the text
NARROWEST = .12                     # a narrower space never separates two cells
SAME_PLACE = 1                      # points between two words that begin at the same place


def text_lines(words):
    """Words (left, top, right, bottom, text) of a page whose middle is at about the same height"""
    line,middle = [],0
    for w in sorted(words,key=lambda w:((w[1]+w[3])/2,w[0])):
        here,height = (w[1]+w[3])/2,w[3]-w[1]
        if line and abs(here-middle)>SAME_LINE*min(height,line[0][3]-line[0][1]):
            yield sorted(line)
            line = []
        line.append(w)
        middle += (here-middle)/len(line)
    if line:
        yield sorted(line)


def usual_space(lines):
    widths = Counter()
    for line in lines:
        for a,b in zip(line,line[1:]):
            width = (b[0]-a[2])/(b[3]-b[1])
            if SPACES[0]<width<SPACES[1]:
                widths[round(width*100)] += 1
    if widths.total()<20:
        return .25
    near = {w:sum(widths[w+d] for d in range(-2,3)) for w in widths}
    often = [w for w,n in near.items() if n*100>=8*widths.total()]
    return min(often or [max(near,key=lambda w:(near[w],-w))])/100


def placed_words(pages, notices=None):
    """The rows of a PDF. `pages`: the words of each page, with their positions in points."""
    lines = [line for words in pages for line in text_lines([w for w in words if w[4].strip() and w[3]-w[1]>1])]
    limit = max(.22,min(1,1.7*usual_space(lines)))
    def cells(line,columns=()):
        result = []
        for left,top,right,bottom,text in line:
            height = bottom-top
            space = (left-result[-1][1])/height if result else 0
            if result and space<limit and not (space>NARROWEST and any(abs(left-c)<SAME_PLACE for c in columns)):
                last = result[-1]
                result[-1] = (last[0],max(last[1],right),last[2]+(' ' if space>.05 else '')+text)
            else:
                result.append((left,right,text))
        return result
    begins = column_starts([[round(c[0]) for c in row] for row in map(cells,lines) if len(row)>=3])
    columns = [p for p in begins if begins[p]+max(begins[p-1],begins[p+1])>=begins.enough]
    return into_columns([cells(line,columns) for line in lines],notices)


# crutch-post-beta.md: Gerbers: layers and holes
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


# crutch-post-beta.md: Files that only look like documents
def leftover(path):
    parts = re.split(r'[/\\]', '/'.join(archive_parts(path)).casefold())
    return '__macosx' in parts[:-1] or parts[-1].startswith(('._','~$'))


# crutch-post-beta.md: File names that say BOM
def bom_name(path):
    return 'bom' in archive_tail(path)[2].rsplit('/',1)[-1].casefold()


def schematic_name(path):
    """A PDF with such a name isn't a BOM."""
    name = archive_tail(path)[2].rsplit('/',1)[-1].casefold()
    return name.endswith('.pdf') and 'schem' in name and 'bom' not in name


# crutch-post-beta.md: Encoding of a text file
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


# crutch-post-beta.md: Where a table begins and ends
def boundaries(rows, words):
    """The headings of each table, and where its rows begin and end."""
    if not rows:
        return
    def score(row):
        return sum(bool(words.heading(c)) for c in row)
    best = max(rows,key=score)
    if not score(best):
        yield [],0,len(rows)
        return
    start = rows.index(best)+1
    key = list(map(norm,best))
    for n in range(start,len(rows)):
        if list(map(norm,rows[n]))==key:
            yield best,start,n
            start=n+1
    yield best,start,len(rows)


# crutch-post-beta.md: Forms of values and quantities
NUMBER = r'(?:[0-9]+(?:[.,][0-9]+)?|[.,][0-9]+)'
UNIT = r'(?:ω|r|ohm|f|h|hz)'
VALUE = re.compile(NUMBER + r'(?:[pnuµμmkg]\d*'+UNIT+'?|'+UNIT+r'\d*)',re.I)
SHAPES = {'tolerance':re.compile(NUMBER+'%'), 'voltage':re.compile(NUMBER+'v', re.I),
          'power':re.compile(NUMBER+r'(?:/\d+)?w',re.I)}


# crutch-post-beta.md: Cells that aren't part numbers
NO_NUMBER = re.compile(r'(?!\d+[a-z]\d{3})(?:'+VALUE.pattern+r'|(?:\d+(?:\.\d+)?|\d+/\d+)\s*(?:ohms?|[kmr]?Ω|w|v|%|mm)|0?(?:201|402|603|805)|1206|1210|1812|2010|2512|[$€£]\s*\d+(?:[.,]\d+)?)',re.I)


# crutch-post-beta.md: Spelling of values and references
ADDITION = r'(?:(?:\s|[/,;])+(?:±|\+/-)?'+NUMBER+r'(?:%|(?:/\d+)?w|v(?:ac|dc)?))*'
AMOUNT = re.compile(r'(?!\d+/\d+\s*w)([0-9]*)([.,][0-9]+)?\s*(?:([pnuμmkg])(\d{0,2})\s*(?:[ωrfh]|ohms?|hz)?|(?:[ωr]|ohms?|[fh]|hz)(\d{0,2}))?'
                    + ADDITION, re.I)
POWERS = dict(p=-12,n=-9,u=-6,μ=-6,k=3,m=6,g=9)


def right_encoding(text):
    """`µ` for `Âµ`: the maker has opened a UTF-8 file as Windows-1252 and saved it again."""
    if text.isascii():
        return text
    try:
        return text.encode('cp1252').decode('utf-8')
    except UnicodeError:
        return text


@lru_cache(maxsize=65536)
def valkey(value):
    """The same text for every spelling of a value."""
    text = re.sub(r'(?<=\d),(?=\d)','.',right_encoding(value).replace('_',' ')).casefold().strip()
    plain = re.sub(r'(?<=\w)\$(?!\S)','',re.sub(r'\([^)]*\)|\[[^]]*\]|\*',' ',text)).strip()
    m = AMOUNT.fullmatch(plain)
    if m and (m[1] or m[2]):
        whole,decimals,prefix,after,after_unit = m.groups()
        after = after or after_unit or ''
        if not (decimals and after):
            power = POWERS.get(prefix,0)
            if prefix=='m' and re.match(r'[\d.,]+\s*m\d*\s*[fh](?!z)',plain):
                power = -3
            number = Decimal((whole or '0')+(decimals or '.'+(after or '0')).replace(',','.'))
            return '#'+str(number.scaleb(power).normalize())
    return ''.join(plain.split()) or ''.join(text.split())


# crutch-post-beta.md: Numbers that don't fit the value
MEASURE = re.compile(r'('+NUMBER+r'\s*(?:[pnuµμmkg]\d*\s*(?:[ωrfh]|ohms?|hz)?|(?:[ωrfh]|ohms?|hz)\d*))(?=[\s_/,;(]|$)',re.I)


def measure(value,reference):
    """The number of a value such as `4.7k_0603`, or nothing if it can't be compared. A number alone only counts for a resistor."""
    m = MEASURE.match(value.strip())
    key = valkey(m[1] if m else value) if m or re.match(r'R[A-Z]?\d',reference,re.I) else ''
    return key if key.startswith('#') else ''


# crutch-post-beta.md: Quantities in the column with the values
def split_quantities(groups, cells):
    """`groups` has the number of references of each row. Returns a pair (quantity, value) for each cell."""
    for pattern in (r'(?P<n>\d+)\s+(?P<v>\S.*)', r'(?P<v>.*\S)\s+x\s*(?P<n>\d+)'):
        found = [re.fullmatch(pattern,c.strip(),re.I|re.S) for c in cells]
        pairs = [(int(m['n']),n) for m,n in zip(found,groups) if m and n]     # without references, nothing to compare
        same = [n for q,n in pairs if q==n]
        if pairs and len(same)*5>=len(pairs)*4 and max(same)>1:
            return [(m['n'],m['v']) if m else ('',c) for m,c in zip(found,cells)]
    return [('',c) for c in cells]


def only_unit(text):
    return bool(re.fullmatch(r'[pnuµμmkg]?'+UNIT+'?',''.join(text.split()),re.I) or re.match(r'[pnuµμmkg]?'+UNIT+r'?(?=\s)',text.strip(),re.I))


def passive(group):
    return bool(group) and all(re.fullmatch(CHANNEL+r'[rcl]\d+(?:_\d+)?',v,re.I) for v in group)


def multiple(cell):
    return 'x' in cell.lower() and quantity(cell) is not None


# crutch-post-beta.md: Names of libraries in footprints
def footprint_name(text):
    return text.split(':',1)[-1]


def library_name(text):
    return text.split(':',1)[0] if ':' in text else ''


# spec-post-beta.md: How does the program find a word in a name?
def word_tokens(name):
    return re.findall(r'[^\W\d_]+|\d+|×',without_sizes(name.casefold()))


# crutch-post-beta.md: Words in names (Sizes aren't pin headers)
def without_sizes(name):
    """`×` instead of an `x` that belongs to a size. No entry of the word list has this sign."""
    def sign(m):
        left = re.search(r'(?:\d[.,])?\d+$',name[:m.start()])[0]
        right = re.match(r'(\d+(?:[.,]\d+)?)\s*(mm)?',name[m.end():])
        return '×' if re.search('[.,]',left+right[1]) or right[2] else m[0]
    return re.sub(r'(?<=\d)[\W_]*x[\W_]*(?=\d)',sign,name) if 'x' in name else name


# crutch-post-beta.md: Sockets of chips
CHIP_SOCKET = re.compile(r'\b(?:(?:ic|dip|dil)(?: \d+)?(?: pins?)?|\d+ pins?(?: \d+)?) sockets?\b')
SOCKET_CABLE = re.compile(r'socket\s*-\s*socket',re.I)
ONLY_SIZES = re.compile(r'(?=.*(?:mm|pins?|pitch|header))(?:(?:\d{1,2}(?:[.,]\d+)?(?:\s*x\s*\d{1,2})?|mm|pins?|pitch|headers?|ic)[\s,;()/-]*)+',re.I)
SOCKET_SIZE = re.compile(r'(?:(?:ic|dip|dil|pins?|sockets?|\d{1,2}) )+')


def chip_or_socket(value,footprint,description,letters):
    """`chip` or `chip socket`, if one of the texts names the socket of a chip. `letters`: those of the reference"""
    if any(map(SOCKET_CABLE.search,(value,footprint,description))):
        return ''
    sizes = not value.strip() or ONLY_SIZES.fullmatch(value.strip())     # it doesn't say what the part is
    value,*others = (' '.join(word_tokens(t)) for t in (value,footprint_name(footprint),description))
    if not any(map(CHIP_SOCKET.search,(value,*others))):
        return ''
    size = SOCKET_SIZE.fullmatch(value+' ') and re.search(r'\d|socket',value)
    only = letters in ('SK','SKT','SOCKET') or CHIP_SOCKET.search(value) or size or sizes and CHIP_SOCKET.search(others[1])
    return 'chip socket' if only else 'chip'


# crutch-post-beta.md: Where a table begins and ends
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


# crutch-post-beta.md: Text files from Eagle
EAGLE_HEADINGS = re.compile(r'(?m)^ *(?:Part|Qty) (?=[^\t;|\n]*$)(?=.*\bValue\b)(?=.*\bDevice\b)(?=.*\bPackage\b).*$')


def eagle_bom(text):
    """The tables of a BOM from Eagle: the headings, and the rows below. Tables with the same headings stay together."""
    tables,begins = [],[]
    for line in text.splitlines():
        if EAGLE_HEADINGS.match(line):
            begins = [m.start() for m in re.finditer(r'\S+',line)]
            headings = [{'Part':'Parts'}.get(w,w) for w in line.split()]       # they stand above the references
            if tables and tables[-1][0]==headings:
                tables[-1].append(headings)
            else:
                tables.append([headings])
        elif begins and line.strip():
            cells = [line[a:b].strip() for a,b in zip(begins,begins[1:]+[None])]
            if any(line[b-1:b].strip() and line[b:b+1].strip() for b in begins[1:]):      # a word crosses the beginning of a column
                apart = re.split(r'\s{2,}',line.strip())
                cells = apart if len(apart)==len(begins) else [line.strip()]
            tables[-1].append(cells)
    return tables


PLAIN_NUMBER = re.compile(r'[-+]?\d+(?:\.\d+)?')
EAGLE_PLACEMENT = ['reference','x','y','rotation','value','footprint']


def eagle_placement(rows):
    """Is this a placement file without headings?"""
    filled = [r for r in rows if any(c.strip() for c in r)]
    return bool(filled) and all(len(r)>=5 and re.match(r'\s*[^\W\d]',r[0]) and
                                all(PLAIN_NUMBER.fullmatch(c.strip()) for c in r[1:4]) for r in filled)


# crutch-post-beta.md: BOMs written as lines
LIST_LINE = re.compile(r'\s*(?:[-*.•·]\s*)?(\d{1,3}) ?[x×] +(\S.*)',re.I)
ONE = r'(?:'+REF.pattern+r')(?:\s*-\s*(?:'+REF.pattern+r'|\d+))?(?!\w)'
IN_BRACKETS = re.compile(r'\(\s*('+ONE+r'(?:[\s,;&]+'+ONE+r')*)(?P<notes>[^)]*)\)',re.I)


def real_brackets(words,qty):
    """`(R1, R2)`, but not `(TL074)` or `(M3)`"""
    letters = [letters_of(w) for w in words if REF.fullmatch(w)]
    if all(l in reference_letters() for l in letters):
        return True
    return len(words)==len(letters)==qty>1 and len(set(letters))==1 and all(re.search(r'\D\d{1,2}$',w) for w in words)


def list_rows(lines):
    """Quantity, references, description and notes of each line, or nothing if this isn't a BOM"""
    rows = []
    for line in lines:
        m = LIST_LINE.fullmatch(line) if '|' not in line else None
        if m:
            m = LIST_LINE.fullmatch(short_dashes(line))
            refs = IN_BRACKETS.search(m[2])
            if refs and not real_brackets(reference_words(refs[1].replace('&',' ')),int(m[1])):
                refs = None
            rest = m[2][:refs.start()]+' '+m[2][refs.end():] if refs else m[2]
            rows.append([m[1],refs[1].strip() if refs else '',' '.join(rest.split()),refs['notes'].strip(' ,;&') if refs else ''])
    return rows if len(rows)>=5 else []


def text_tables(text, ext, notices=None):
    if ext in ('md','markdown'):
        text = text.replace('`','')
    tables = eagle_bom(text) if ext=='txt' else []
    if ext in ('txt','md','markdown') and not tables and (rows:=list_rows(text.splitlines())):
        tables = [[['Quantity','References','Description','Notes'],*rows]]
    yield from tables
    if tables and ext=='txt':
        return              # all other lines don't belong to the table
    if ext in ('md','markdown','html','htm'):
        parser = HtmlTables()
        parser.feed(text)
        parser.close()
        yield from parser.tables
        if ext in ('html','htm'):
            return
        # GAP: For Markdown use pipe tables and HTML tables.
        table, title = Table(), ''
        for line in text.splitlines()+['']:
            if '|' in line:
                row = [s.strip() for s in line.strip().strip('|').split('|')]
                if not all(re.fullmatch('[:= -]*',s) for s in row):
                    table.append(row)
            else:
                if len(table)>=2:
                    table.title = title
                    yield table
                table = Table()
                if re.match(r' *#+ ',line) or re.fullmatch(r'\s*(\*\*|__).+\1:?\s*',line):
                    title = line.strip(' #*_:')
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
    yield layout(text,notices,single_spaces=True)


# This only stops a PDF that never ends: our longest one needs less than half a minute. The time on the clock also passes while the
# computer is busy with something else, and the container can't tell how much of it that was. So the limit is far away, and find.py
# tries such a file again at the end, when nothing else of this program is running.
PDF_TIME = 600


def poppler(data, how):
    # crutch-post-beta.md: Columns in a PDF or a text file. Give Poppler no path or URL.
    # phases.md, 'Runs that differ': the file must be in the computer's own temporary folder. In an output folder
    # that the Mac shares with the container, a file that is already deleted can't always be read back.
    with tempfile.TemporaryFile() as stream:
        try:
            proc = subprocess.run(['pdftotext',how,'-','-'], input=data, stdout=stream,
                                  stderr=subprocess.DEVNULL, timeout=PDF_TIME, cwd=tempfile.gettempdir())
        except FileNotFoundError as e:
            raise Problem("pdftotext is unavailable") from e
        if proc.returncode:
            raise Problem("pdftotext could not read PDF")
        stream.seek(0)
        return bounded(stream, 32*1024*1024).decode('utf8')


def pdf_text(data):
    return poppler(data,'-layout')


WORD = re.compile(r'<word xMin="([-\d.]+)" yMin="([-\d.]+)" xMax="([-\d.]+)" yMax="([-\d.]+)">(.*?)</word>',re.S)


def pdf_words(data):
    """The words of each page, as (left, top, right, bottom, text)"""
    for page in poppler(data,'-bbox').split('<page ')[1:]:
        yield [(*map(float,m.groups()[:4]),unescape(m[5])) for m in WORD.finditer(page)]


# crutch-post-beta.md: Words in links
LINK = re.compile(r'https?://[^/\s]+/([^\s)>\]"]*)',re.I)


def link_words(row):
    """The words in the links of a row, if it contains anything else than numbers"""
    text = ' '.join(row)
    if not re.search(r'[^\W\d_]',re.sub(r'https?://\S+','',text,flags=re.I)):
        return ''
    return ' '.join(w for m in LINK.finditer(text) for w in re.split(r'[/_\-+%=&?.]+',m[1]) if w)


# crutch-post-beta.md: Package names of Proteus
def proteus_package(footprint):
    return bool(re.fullmatch(r'(?:RES|CAP|DIODE)\d0|ELEC-RAD\d+',footprint.strip(),re.I))


# Step 3 patterns
# crutch-post-beta.md: Solder stencils and front panels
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


# crutch-post-beta.md: Versions
VERSION = re.compile(r'(?<![^\W_])(?:rev|v)[\W_]*(\d+(?:\.\d+|_\d{1,2}(?![^\W_]))*)([a-z]?)',re.I)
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
            fields = list(map(int,re.split('[._]',match[1])))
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


# crutch-post-beta.md: Backups
def saved_by_kicad(path):
    """A copy that KiCad has saved automatically"""
    return archive_tail(path)[2].rstrip('/').split('/')[-1].casefold().startswith('_autosave-')


def backup_key(path):
    base = archive_tail(path)[2].rstrip('/').split('/')[-1].casefold()
    # Preserve the extension when the last word of the stem is removed.
    stem,dot,ext = base.rpartition('.')
    if not dot or not re.match('[a-z]',ext):
        stem,dot,ext = base,'',''
    return strip_tokens(strip_tokens(stem,VERSION),BACKUP)+dot+BACKUP.sub('',ext)


# crutch-post-beta.md: The same board in two files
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


# crutch-post-beta.md: The same BOM in two files
def agree(first,second):
    """Two values: the same, or one has all words of the other"""
    if valkey(first)==valkey(second):
        return True
    a,b = ({valkey(w) for w in re.split(r'[\s,;/()]+',v)}-{''} for v in (first,second))
    return bool(a and b) and (a<=b or b<=a)


def same_bom(small,large):
    """Two dictionaries: reference -> its values, as the maker wrote them."""
    both = small.keys() & large.keys()
    valued = [ref for ref in both if small[ref] and large[ref]]
    fits = sum(any(agree(a,b) for a in small[ref] for b in large[ref]) for ref in valued)
    return (len(small)>0 and len(both)*10>=9*len(small) and fits*4>=3*len(valued)
            and (fits>0 or len(both)*10>=9*len(large) or not any(small.values()) and any(large.values())))


def lists_repeated(lists):
    """`lists`: (name, reference -> its values), the ones that count first. Returns: name -> the list that it repeats"""
    kept,result = [],{}
    for name,values in lists:
        same = next((other for other,v in kept if same_bom(values,v)),None)
        if same is None:
            kept.append((name,values))
        else:
            result[name]=same
    return result


# crutch-post-beta.md: Boards and their placement files
def placement_choice(scores,n):
    top = max(scores.values(),default=0)
    if top*2<=n:
        return '', 'no board matches more than half'
    winners = [name for name,score in scores.items() if score==top]
    if len(winners)!=1:
        return '', 'equal matches on several boards'
    return winners[0],''


# crutch-post-beta.md: Panel hardware that looks like something else
RESISTANCE = re.compile(r'[abcw]?'+NUMBER+r'(?:[km]\d*(?:ohms?|[ωΩ])?|r\d*|ohms?|[ωΩ])(?:[abcw]|lin(?:ear)?|log(?:arithmic)?)?',re.I)


CURRENT = re.compile(NUMBER+'ma',re.I)


def resistance(value):
    text = ''.join(value.split())
    return bool(RESISTANCE.fullmatch(text)) and not CURRENT.fullmatch(text)


def pot_letter(value):
    """A resistance with the letter A, B or C, such as `B100K`."""
    text = ''.join(value.split())
    return resistance(text) and bool(re.match('[abc]',text,re.I) or re.search('[abc]$',text,re.I))


# crutch-post-beta.md: Placeholders for references
def placeholder(ref):
    return not ref.strip() or '*' in ref or '?' in ref


# crutch-post-beta.md: Sizes of packages
SIZE = re.compile(r'(?<!\d)(?:0201|0402|0603|0805|1206|1210|1812|2010|2512)(?!\d)')


def another_package(first,second):
    a,b = (set(SIZE.findall(footprint_name(f))) for f in (first,second))
    return len(a)==len(b)==1 and a!=b


# crutch-post-beta.md: Boards and their placement files (The side of a component)
def same_side(first,second):
    """Also if one of the two isn't known"""
    a,b = ({'t':'front','f':'front','b':'back'}.get(s.strip()[:1].casefold()) for s in (first,second))
    return not a or not b or a==b
