"""Bounded, read-only access to indexed copies and archive members."""
import gzip
import io
import re
import stat
import tarfile
import zipfile
from pathlib import PurePosixPath

from common import archive_parts
from patterns import leftover
from common import (MAX_ENTRIES, MAX_FILE, MAX_TOTAL, Problem, blocked, bounded, message)


def extension(name):
    base = archive_parts(name)[-1].rsplit('/',1)[-1]
    return base.rpartition('.')[2].casefold() if '.' in base else ''


# spec.md: Which files does the program look at?
def exclusion(name, rules):
    if blocked(name,rules):
        return 'agent path'
    if leftover(name):
        return 'macOS or Excel leftover'
    return ''


def safe_member(name):
    s = name.replace('\\','/')
    if not s or '\x00' in s or len(archive_parts(s))>1 or s.startswith('/') or '..' in s.split('/') or re.match(r'^\w:',s):
        raise Problem('unsafe archive member path')
    return str(PurePosixPath(s))


def read_copy(root, row, rules):
    if exclusion(row['path'],rules):
        raise Problem('blocked source')
    if not row['copy']:
        raise Problem('no indexed copy')
    file = root/row['copy']
    if not file.is_file() or file.is_symlink():
        raise Problem('not a regular copy')
    if file.stat().st_size > MAX_FILE:
        raise Problem('file size limit')
    with file.open('rb') as f:
        return bounded(f)


# PROMPT.md: Rules that matter most. Count every nested member against the
# same outer budget, including unsupported entries. Never extract a pathname.
class Budget:
    def __init__(self):
        self.left = MAX_TOTAL
        self.entries = MAX_ENTRIES

    def reserve(self,size):
        self.entries -= 1
        self.left -= size
        if self.left<0 or self.entries<0 or size>MAX_FILE or size<0:
            raise Problem('archive expansion limit')


def members(path, data, budget, rules, accept):
    """Yield path, bytes or None, and any issue. Check names before member.open."""
    def unique(entries):
        # Reject ambiguous paths before opening any of their contents.
        seen = set()
        for name in entries:
            try:
                key = safe_member(name)
            except Problem:
                continue
            if key in seen:
                raise Problem("duplicate archive path")
            seen.add(key)

    def entry(name, size, isfile, opener):
        budget.reserve(size)
        try:
            short = safe_member(name)
            child = path+'!'+short
            if not isfile:
                raise Problem("archive link or special file")
            reason = exclusion(child,rules)
            if reason or not accept(child):
                return child,None,reason
            with opener() as f:
                return child,bounded(f,size),''
        except Exception as e:
            return path+'!'+name,None,message(e)
    ext = extension(path)
    if ext=='zip':
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            if len(z.infolist()) > budget.entries:
                raise Problem('archive entry limit')
            unique(a.filename for a in z.infolist() if not a.is_dir())
            for a in z.infolist():
                if not a.is_dir():
                    filetype = stat.S_IFMT(a.external_attr >> 16)
                    yield entry(a.filename,a.file_size,filetype in (0,stat.S_IFREG),lambda:z.open(a))
        return
    if ext in ('gz','tgz'):
        single = ext=='gz' and not path.lower().endswith('.tar.gz')
        short = archive_parts(path)[-1].split('/')[-1][:-3]
        if single and exclusion(path+'!'+short,rules):
            yield path+'!'+short,None,exclusion(path+'!'+short,rules)
            return
        with gzip.GzipFile(fileobj=io.BytesIO(data)) as gz:
            data = bounded(gz, min(MAX_FILE if single else MAX_TOTAL,budget.left))
        if single:
            yield entry(short,len(data),True,lambda:io.BytesIO(data))
            return
    with tarfile.open(fileobj=io.BytesIO(data),mode='r:') as archive:
        items = []
        for a in archive:
            if len(items)>=budget.entries:
                raise Problem('archive entry limit')
            items.append(a)
        unique(a.name for a in items if not a.isdir())
        for a in items:
            if not a.isdir():
                yield entry(a.name,a.size,a.isreg(),lambda:archive.extractfile(a))


def load_member(root,row,path,rules,cache=None):
    """Fallback if a previously unassigned archive document becomes needed."""
    parent = row['path']
    if cache is not None and parent in cache:
        data=cache[parent]
    else:
        data=read_copy(root,row,rules)
        if cache is not None and parent!=path:
            cache.clear()
            cache[parent]=data
    budget = Budget()
    for part in archive_parts(path)[1:]:
        wanted = parent+'!'+part
        for name,content,reason in members(parent,data,budget,rules,lambda n:n==wanted):
            if name==wanted:
                if content is None:
                    raise Problem(reason or 'member unavailable')
                parent,data = name,content
                break
        else:
            raise Problem('archive member absent')
    return data
