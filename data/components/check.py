"""Step 2, last part. A second, simpler way to find the components of a drawing.
spec-post-beta.md: How does the program notice that it missed a component?"""
import json
import re

from patterns import decode_text

QUOTED = r'"((?:[^"\\]|\\.)*)"'


def kicad_board(text):
    for piece in re.split(r'\(\s*(?:footprint|module)\s+(?=["\w])',text)[1:]:
        m = re.search(r'\(property\s+"Reference"\s+'+QUOTED+r'|\(fp_text\s+reference\s+(?:'+QUOTED+r'|([^\s()]+))',piece)
        if m:
            yield {next((g for g in m.groups() if g is not None),'')}


def kicad_sheet(text):
    supplies = set(re.findall(r'\(symbol\s+'+QUOTED+r'\s+\(power\b',text))
    # Older files have the references of all symbols in a list of their own.
    listed = re.split(r'\(symbol_instances\b',text)
    names = dict(re.findall(r'\(path\s+"[^"]*/([^"/]+)"\s+\(reference\s+'+QUOTED,listed[1])) if len(listed)>1 else {}
    for piece in re.split(r'\(symbol\s+(?=\((?:lib_id|lib_name)\s)',listed[0])[1:]:
        lib = re.search(r'\(lib_id\s+'+QUOTED,piece)
        if lib and (lib[1] in supplies or lib[1].startswith('power:')):
            continue
        uid = re.search(r'\(uuid\s+"?([\w-]+)',piece)
        yield {*re.findall(r'\(reference\s+'+QUOTED,piece),*re.findall(r'\(property\s+"Reference"\s+'+QUOTED,piece)[:1],
               *([names[uid[1]]] if uid and uid[1] in names else [])}


def legacy_sheet(text):
    for piece in text.split('$Comp')[1:]:
        piece = piece.split('$EndComp')[0]
        if not re.search(r'^L\s+power:',piece,re.M):
            yield {*re.findall(r'^L\s+\S+\s+(\S+)',piece,re.M),*re.findall(r'\bRef="([^"]*)"',piece)}


def eagle(text,kind):
    if kind=='board':
        yield from ({m[1]} for m in re.finditer(r'<element\s(?:[^>]*?\s)?name="([^"]*)"',text))
        return
    # A symbol for a supply voltage has a pin of the kind `sup`, and its device has no package.
    pins = {m[1] for m in re.finditer(r'<symbol name="([^"]*)"[^>]*>(?:(?!</symbol>).)*?direction="sup"',text,re.S)}
    devices = re.findall(r'<deviceset name="([^"]*)"(.*?)</deviceset>',text,re.S)
    supplies = {name for name,rest in devices if ' package="' not in rest and set(re.findall(r'<gate [^>]*?symbol="([^"]*)"',rest)) & pins}
    for m in re.finditer(r'<part\s[^>]*>',text):
        found = dict(re.findall(r'(\w+)="([^"]*)"',m[0]))
        if found.get('deviceset') not in supplies:
            yield {found.get('name','')}


def easyeda(text):
    for piece in re.split(r'"LIB~',text.replace('\\"','"'))[1:]:
        for label in piece.split('"')[0].split('#@$')[1:]:
            fields = label.split('~')
            if fields[:2] in (['T','P'],['TEXT','P']):
                name = fields[12 if fields[0]=='T' else 10]
                yield {name,re.sub(r'(?<=\d)\.\d+$','',name)}


def diylc(text):
    yield from ({m[1]} for m in re.finditer(r'<diylc\.(?:passive|semiconductors|electromechanical)\.\w+[^>]*>\s*<name>([^<]*)',text))


def missed(files,kind,references):
    """The references that stand in the files, but not in `references`. `files`: (extension, contents)"""
    from html import unescape
    there = {r.strip() for r in references}
    result = []
    for ext,data in files:
        text = data.decode('utf-8','replace')
        xml = '<eagle' in text[:3000]
        if kind=='board' and ext.startswith('kicad_pcb'):
            found = kicad_board(text)
        elif kind=='schematic' and '(kicad_sch' in text[:200]:
            found = kicad_sheet(text)
        elif text.startswith('EESchema'):
            found = legacy_sheet(decode_text(data)[0])
        elif ext=='json':
            found = easyeda(text)
        elif kind=='layout drawing':
            found = diylc(text)
        elif xml:
            found = eagle(text,kind)
        else:
            continue
        for names in found:
            names = {(unescape(n) if xml or kind=='layout drawing' else re.sub(r'\\(.)',r'\1',n)).strip() for n in names}
            if names-{''} and not names & there and not all(n.startswith('#') for n in names):
                result.append(min(names-{''}))
    return list(dict.fromkeys(result))
