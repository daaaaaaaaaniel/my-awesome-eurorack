"""Read Gerber opening centres and Excellon drill points. Coordinates in mm."""
import math
import re
from collections import defaultdict

from common import Problem
from patterns import component_hole, duplicated, on_hole

# spec-post-beta.md: What does the program read from gerbers?
XY = re.compile(r'([XY])([-+]?[0-9.]+)')


def move(prev, cmd, fmt, factor, trailing):
    point = list(prev)
    for axis, number in XY.findall(cmd):
        if '.' in number:
            actual = float(number)
        elif fmt:
            before, after = fmt
            sign = -1 if number.startswith('-') else 1
            digits = number.lstrip('+-')
            if trailing:
                digits = digits.ljust(before+after,'0')
            actual = sign*int(digits)/10**after
        else:
            raise Problem('no coordinate format')
        point[axis=='Y'] = round(actual*factor, 7)
    if None in point:
        raise Problem('incomplete coordinate')
    return tuple(point)


def centre(points):
    # GAP: For a drawn region or slot, use the centre of its bounding box.
    return tuple((min(v)+max(v))/2 for v in zip(*points))


def openings(data):
    text = data.decode('latin1').upper()
    spec = re.search(r'%FS([LT]?)AX(\d)(\d)Y\2\3',text)
    if not spec or 'M02*' not in text:
        raise Problem('missing format or unfinished Gerber layer')
    if '%MOMM' in text or 'G71*' in text:
        unit = 1
    elif '%MOIN' in text or 'G70*' in text:
        unit = 25.4
    else:
        raise Problem('unknown Gerber units')
    if re.search(r'%SR[XY]|%LPC|%OF[AB]|%MI[AB]|G91\*',text):
        raise Problem('unsupported Gerber transformation or clear polarity')
    fmt = int(spec[2]),int(spec[3])
    pos,mode,region,stroke = (None,None),None,None,[]
    # Strip parameter blocks (including aperture definitions) before reading commands.
    for cmd in re.sub(r'%[^%]*%', '', text).split('*'):
        cmd = cmd.strip()
        if cmd.startswith(('G04','G4 ')):
            continue
        if cmd=='G36':
            region = []
            continue
        if cmd=='G37':
            if not region:
                raise Problem("empty Gerber region")
            yield centre(region)
            region = None
            continue
        d = re.search(r'D0*([123])$', cmd)
        if d:
            mode = int(d[1])
        if not XY.search(cmd) and (not d or mode!=3):
            continue
        pos = move(pos,cmd,fmt,unit,spec[1]=='T')
        if region is not None:
            region.append(pos)
        elif mode==3:
            yield pos
        elif mode==2:
            if len(stroke)>1:
                yield centre(stroke)
            stroke = [pos]
        elif mode==1 and stroke:
            stroke.append(pos)
        else:
            raise Problem("unsupported Gerber drawing operation")
    if region is not None:
        raise Problem('unfinished Gerber region')
    if len(stroke)>1:
        yield centre(stroke)


def holes(data):
    text = data.decode('latin1').upper()
    if 'M48' not in text or not re.search(r'M(30|00)',text):
        raise Problem("incomplete drill file")
    units = re.search(r'^(METRIC|INCH|M71|M72)(.*)',text,re.M)
    if not units:
        raise Problem('no drill units')
    factor = 1 if units[1] in ('METRIC','M71') else 25.4
    fmt = None
    fmt_match = re.search(r'(?:FILE_FORMAT\s*=\s*|FORMAT=\{)(\d):(\d)',text)
    zeros = re.search(r'(0+)\.(0+)',units[2])
    if fmt_match:
        fmt = int(fmt_match[1]),int(fmt_match[2])
    elif zeros:
        fmt = len(zeros[1]),len(zeros[2])
    trailing = 'LZ' in units[2]
    tools,tool,pos = {},None,(None,None)
    route = None
    for line in text.splitlines():
        cmd = line.split(';')[0].strip()
        if not cmd:
            continue
        if cmd.startswith(('ICI,ON','G91','R','G02','G03')):
            raise Problem('unsupported routed, relative or repeated drill')
        if cmd=='M15':
            route = [pos]
            continue
        if cmd=='M16' and route:
            yield (*centre(route),tools[tool])
            route = None
            continue
        if m:=re.match(r'T(\d+)(?:[^C]*C([0-9.]+))?',cmd):
            tool = int(m[1])
            if m[2]:
                tools[tool] = float(m[2])*factor
        if XY.search(cmd):
            if tool not in tools:
                raise Problem('missing drill tool size')
            points = []
            for part in cmd.split('G85'):
                pos = move(pos,part,fmt,factor,trailing)
                points.append(pos)
            if route is not None:
                route.extend(points)
            elif cmd.startswith('G01'):
                raise Problem('unsupported drill route')
            elif not cmd.startswith('G00'):
                yield (*centre(points),tools[tool])
    if route is not None:
        raise Problem("unfinished drill route")


def inspect(files,load):
    if duplicated(files):
        return 'unknown','duplicate layer'
    roles = {f['layer']:f['path'] for f in files}
    pairs = [('Fpaste','Bpaste'),('Fmask','Bmask')]
    layers = [k for pair in pairs if all(j in roles for j in pair) for k in pair]
    if 'drill' not in roles or not layers:
        return 'unknown','need a drill file and both paste or both mask layers'
    grid = defaultdict(list)
    has_holes = False
    for f in files:
        if f['layer']=='drill':
            for x,y,d in holes(load(f['path'])):
                grid[math.floor(x*5),math.floor(y*5)].append((x,y))
                has_holes |= component_hole(d)
    flat = False
    for layer in layers:
        for x,y in openings(load(roles[layer])):
            a,b = math.floor(x*5),math.floor(y*5)
            if not any(on_hole(x,y,i,j) for u in range(a-1,a+2) for v in range(b-1,b+2)
                       for i,j in grid.get((u,v),())):
                flat = True
    if flat:
        return 'at least one flat pad',''
    if has_holes:
        return 'no flat pads, but holes for components',''
    return 'no flat pads and no holes for components',''
