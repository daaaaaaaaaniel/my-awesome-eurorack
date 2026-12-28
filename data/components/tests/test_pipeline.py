"""All files, paths, fingerprints and makers in these tests are invented."""
from contextlib import redirect_stdout
from io import BytesIO, StringIO
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import common
import extract
import find
import results
import sources


BOARD = b'''(kicad_pcb (footprint "R_0603" (layer "F.Cu")
    (property "Reference" "R1") (property "Value" "22k")
    (pad "1" smd rect (layers "F.Cu"))))'''
RULES = [('file','agents.md'),('folder','.claude'),('folders','docs/agents'),
         ('end of file name','.prompt.md'),('begin of name','.aider')]


def packed(files):
    stream = BytesIO()
    with zipfile.ZipFile(stream,'w') as z:
        for name,data in files.items():
            z.writestr(name,data)
    return stream.getvalue()


class Pipeline(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        self.root, self.out = base/'in',base/'out'
        self.copies = base/'copies'
        self.copies.mkdir()
        (self.root/'repo-index/maker').mkdir(parents=True)
        self.controls()
        (self.root/'agent-paths.tsv').write_text('kind\ttext\n'+''.join(
            k+'\t'+v+'\n' for k,v in RULES))
        (self.copies/'keep').write_bytes(b'')
        self.entries = {'logo.png':('0','keep')}

    def controls(self,places='p1\tmaker/synth\t.\t\n',skips=''):
        # The last column, same_hardware, is empty unless a test names a module there.
        rows=[(r+'\t'*(4-r.count('\t'))).split('\t') for r in places.splitlines()]
        (self.root/'places.tsv').write_text('module\trepo\tcommit\tfolder\tfiles\tsame_hardware\n'+
                                            ''.join('\t'.join(r[:2]+['abc1234']+r[2:])+'\n' for r in rows))
        (self.root/'by-hand.tsv').write_text('module\tanswer\tdocuments\treason\tby\tchanged\n')
        (self.root/'skips.tsv').write_text('repo\tpath\treason\n'+skips)

    def add(self,name,data,fp=None):
        if data is None:
            self.entries[name]=(fp or 'missing','')
        else:
            fp = fp or common.digest(name)
            (self.copies/fp).write_bytes(data)
            self.entries[name]=(fp,fp)

    def run_both(self,write=True):
        if write:
            lines = ''.join(f'{path}\t{fp}\t{self.copies/copy if copy else ""}\n'
                            for path,(fp,copy) in self.entries.items())
            (self.root/'repo-index/maker/synth.tsv').write_text('path\tfingerprint\tcopy\n'+lines)
        with redirect_stdout(StringIO()):
            find.run(self.root,self.out)
            before = (self.out/'documents.tsv').read_bytes()
            extract.run(self.root,self.out)
            self.assertEqual(before,(self.out/'documents.tsv').read_bytes())
        self.docs = self.rows('documents')
        self.reports = self.rows('extraction-report')
        self.parts = self.rows('saved/maker_synth')

    def rows(self,name):
        return list(common.read_table(self.out/(name+'.tsv'),output=True))

    def test_closest_shared_and_unassigned(self):
        self.controls('p1\tmaker/synth\tkit\tkit/sub/a.kicad_pcb\n'
                      'p2\tmaker/synth\t\tkit/sub/a.kicad_pcb\n',
                      'maker/synth\tkit/sub\tolder\nmaker/synth\tkit/sub/a.kicad_pcb\tolder\n')
        for path in ('kit/sub/a','kit/sub/b','kit/c','other/i','other/j'):
            self.add(path+'.kicad_pcb',BOARD)
        self.add('other/nothing.odd',b'')
        self.run_both()
        d = {r['document']:r for r in self.docs}
        self.assertEqual(d['kit/sub/a.kicad_pcb']['modules'],'p1 | p2')
        self.assertNotIn('kit/sub/b.kicad_pcb',d)
        self.assertEqual(d['kit/c.kicad_pcb']['new'],'yes')
        self.assertEqual(len(self.parts),2)
        issues = [r['issue'] for r in self.rows('report')]
        self.assertEqual(issues.count('unassigned drawings'),1)
        self.assertIn('unknown extension',issues)
        self.assertEqual(len(self.reports),2)
        self.assertNotIn(str(self.copies),str(self.docs+self.parts+self.reports))

    def test_cache_and_last_success(self):
        self.add('a.kicad_pcb',BOARD,'first')
        self.run_both()
        before = {f:(f.stat().st_mtime_ns,f.read_bytes()) for f in self.out.rglob('*') if f.is_file()}
        self.run_both()
        self.assertEqual(before,{f:(f.stat().st_mtime_ns,f.read_bytes())
                        for f in self.out.rglob('*') if f.is_file()})
        (self.copies/'first').unlink()
        self.run_both()
        self.assertEqual(self.reports[0]['previous'],'yes')
        self.assertEqual(self.reports[0]['out_of_date'],'no')
        self.add('a.kicad_pcb',b'(bad','second')
        self.run_both()
        self.assertEqual(self.docs[0]['status'],'readable')
        self.assertEqual(self.reports[0]['status'],'unreadable')
        self.assertEqual(self.reports[0]['out_of_date'],'yes')
        self.assertEqual(self.parts[0]['value'],'22k')
        del self.entries['a.kicad_pcb']
        self.run_both()
        self.assertEqual(self.parts+self.docs+self.reports,[])

    def test_reader_regression_does_not_use_old_data(self):
        obj = object.__new__(extract.Reader)
        obj.stamps = {'kicad':'v1'}
        doc = dict(document='a.kicad_pcb',kind='board',files='[]',
                   fingerprint='a',status='readable',reason='')
        obj.read = lambda d:{'rows':[{}]}
        old = obj.attempt(doc,{})
        obj.stamps['kicad']='v2'
        with patch.object(obj,'read',side_effect=common.Problem('lost support')):
            failed = obj.attempt(doc,old)
        self.assertEqual(failed['status'],'unreadable')
        self.assertFalse(failed['previous'])
        self.assertEqual(extract.output('maker/synth',[failed])[1],[])

    def test_missing_archive_and_ambiguous_types(self):
        self.controls('p1\tmaker/synth\t.\tpacked.zip!in.zip!board.kicad_pcb\n')
        for path in ('packed.zip','manual.md','unknown.pcbdoc','x.jpg'):
            self.add(path,None)
        self.add('stuff.json',b'{"setting":1}')
        self.add('bad.zip',b'no')
        self.add('bad.brd',b'\x00')
        self.add('good.csv',b'Ref,Value\nR1,10k\n')
        self.run_both()
        d = {r['document']:(r['kind'],r['status']) for r in self.docs}
        self.assertEqual(d['packed.zip!in.zip!board.kicad_pcb'],('board','missing'))
        self.assertEqual(d['manual.md'],('unknown','missing'))
        self.assertEqual(d['unknown.pcbdoc'],('board','unreadable'))
        self.assertEqual(d['bad.zip'],('archive','unreadable'))
        self.assertEqual(d['stuff.json'][0],'not a document')
        self.assertNotIn('x.jpg',d)
        self.assertEqual([r['references'] for r in self.parts],['R1'])

    def test_left_out_because_of_its_size(self):
        self.add('guide.pdf',None)
        self.add('bom.csv',b'Ref,Value\nR1,10k\n')
        self.run_both()
        self.assertEqual({r['document']:r['status'] for r in self.docs}['guide.pdf'],'missing')
        index = self.root/'repo-index/maker/synth.tsv'
        index.write_text(index.read_text().replace('guide.pdf\tmissing\t','guide.pdf\tmissing\t'+common.LEFT_OUT))
        self.run_both(write=False)
        self.assertEqual({r['document']:(r['status'],r['reason']) for r in self.docs}['guide.pdf'],('left out','over 20 MB'))
        self.assertEqual({r['document']:r['status'] for r in self.reports}['guide.pdf'],'left out')
        info = results.evidence(self.docs,[],'panel.zip')
        self.assertEqual((info['missing'],info['left_out']),('','panel.zip | guide.pdf (over 20 MB)'))
        self.assertEqual([r['references'] for r in self.parts],['R1'])

    def test_nested_and_blocked(self):
        self.add('one.zip',packed({'two.zip':packed({'x.kicad_pcb':BOARD,
                       'three.zip':packed({'y.kicad_pcb':BOARD}),'Agents.MD':BOARD}),
                       '__MACOSX/k.kicad_pcb':BOARD,'~$file.xlsx':b'',
                       '../escape.kicad_pcb':BOARD}))
        self.run_both()
        self.assertEqual([r['document'] for r in self.parts],['one.zip!two.zip!x.kicad_pcb'])
        self.assertIn('archive nesting limit',[r['reason'] for r in self.docs])
        self.assertIn('unsafe archive member path',[r['detail'] for r in self.rows('report')])
        self.assertFalse(any('Agents.MD' in r['document'] for r in self.docs))

    def test_agent_guards_before_open(self):
        paths = ['AgEnTs.MD','x/.Claude/a.brd','d/Docs/Agents/test.csv',
                 'p/q.PROMPT.md','.AIDERtest/a.md','test/.aiderA']
        data = packed({p:b'blocked' for p in paths})
        with patch.object(zipfile.ZipFile,'open',side_effect=AssertionError) as opened:
            list(sources.members('a.zip',data,sources.Budget(),RULES,lambda n:True))
            opened.assert_not_called()
        with patch.object(Path,'open',side_effect=AssertionError) as opened:
            for p in paths:
                with self.assertRaises(common.Problem):
                    sources.read_copy(self.root,{'path':p,'copy':'x'},RULES)
            opened.assert_not_called()

    def test_small_budget(self):
        budget = sources.Budget()
        budget.left = 9
        data = packed({'x.csv':b'12345','y.csv':b'67890'})
        with self.assertRaisesRegex(common.Problem,'expansion limit'):
            list(sources.members('a.zip',data,budget,RULES,lambda n:True))

    def test_broken_repo_does_not_discard_previous(self):
        self.controls('p1\tmaker/synth\t.\t\np2\tmaker/other\t.\t\n')
        (self.root/'repo-index/maker/other.tsv').write_text('path\tfingerprint\tcopy\n'
               f'x.png\t1\t{self.copies}/keep\n')
        self.add('a.kicad_pcb',BOARD)
        self.run_both()
        last = self.parts
        (self.root/'repo-index/maker/synth.tsv').write_text('damaged\n')
        self.run_both(write=False)
        self.assertTrue(last)
        self.assertEqual(last,self.parts)
        self.assertIn('repo failed',[i['issue'] for i in self.rows('report')])

    def test_input_preconditions(self):
        with self.assertRaisesRegex(common.Problem,'no copy'):
            common.inputs(self.root)
        (self.root/'agent-paths.tsv').write_text('kind\ttext\n')
        with self.assertRaisesRegex(common.Problem,'agent-paths'):
            common.inputs(self.root)
        (self.root/'by-hand.tsv').unlink()
        with self.assertRaisesRegex(common.Problem,'by-hand'):
            common.inputs(self.root)
        (self.root/'skips.tsv').unlink()
        with self.assertRaisesRegex(common.Problem,'skips'):
            common.inputs(self.root)

    def test_child_missing_and_absent(self):
        self.add('root.kicad_sch',b'(kicad_sch (sheet (property "Sheetfile" "sub.kicad_sch")))')
        self.run_both()
        self.assertEqual(self.docs[0]['status'],'unreadable')
        self.add('sub.kicad_sch',None)
        self.run_both()
        self.assertEqual(len(self.docs),1)
        self.assertEqual(self.docs[0]['status'],'missing')

    def test_sheets_of_a_schematic(self):
        import parts_table
        # p1 has a file in a second repo too.
        self.controls('p1\tmaker/synth\t.\t\np1\tmaker/other\t.\tpsu.kicad_sch\n')
        main=lambda *names:('(kicad_sch '+''.join(f'(sheet (property "Sheetfile" "{n}"))' for n in names)+')').encode()
        part=lambda ref:f'(kicad_sch (symbol (lib_id "Device:R") (property "Reference" "{ref}") (property "Value" "1k")))'.encode()
        self.add('main.kicad_sch',main('b.kicad_sch','sub/c.kicad_sch'))
        self.add('b.kicad_sch',part('R1'))
        self.add('sub/c.kicad_sch',part('R2'))
        self.add('main.kicad_pcb',BOARD)
        for name,data in (('psu',main('filter.kicad_sch')),('filter',part('R3'))):
            (self.copies/name).write_bytes(data)
        (self.root/'repo-index/maker/other.tsv').write_text('path\tfingerprint\tcopy\n'+''.join(
            f'{n}.kicad_sch\t{n}\t{self.copies/n}\n' for n in ('psu','filter')))
        self.run_both()
        with redirect_stdout(StringIO()):
            parts_table.run(self.root,self.out)
        self.assertEqual({r['document']:r['sheets'] for r in self.rows('module-documents')},{
            'main.kicad_sch':'b.kicad_sch | sub/c.kicad_sch','main.kicad_pcb':'',
            'maker/other/psu.kicad_sch':'maker/other/filter.kicad_sch'})

    def test_tsv_round_trip(self):
        row = {'s':'"\ta\nb\r\\n é Ω'}
        common.tsv(self.out/'t.tsv',['s'],[row])
        self.assertEqual(self.rows('t'),[row])
class ArchiveTests(unittest.TestCase):
    def test_duplicate_names(self):
        data = packed({'x.csv':b'first','./x.csv':b'second'})
        with self.assertRaisesRegex(common.Problem,'duplicate'):
            list(sources.members('x.zip',data,sources.Budget(),RULES,lambda n:True))

    def test_tar_gzip_and_plain_gzip(self):
        import gzip
        import tarfile
        stream = BytesIO()
        with tarfile.open(fileobj=stream,mode='w:gz') as archive:
            info = tarfile.TarInfo('x.brd')
            info.size = 5
            archive.addfile(info,BytesIO(b'board'))
            link = tarfile.TarInfo('link.brd')
            link.type = tarfile.SYMTYPE
            link.linkname = 'x.brd'
            archive.addfile(link)
        files = list(sources.members('x.tar.gz',stream.getvalue(),sources.Budget(),RULES,lambda n:True))
        self.assertEqual(files[0],('x.tar.gz!x.brd',b'board',''))
        self.assertIn('link',files[1][2])
        plain = list(sources.members('x.md.gz',gzip.compress(b'text'),sources.Budget(),RULES,lambda n:True))
        self.assertEqual(plain[0][1],b'text')

    def test_same_hardware(self):
        owner = find.Ownership([dict(folder='.',module=m,files='',same_hardware=h) for m,h in
                                (('p1','p1'),('p2','p1'),('p3',''),('p4','p4'))],[])
        self.assertTrue(owner.same_hardware(['p1','p2']))
        for modules in (['p1'],['p1','p2','p3'],['p1','p4'],['p3'],[]):
            self.assertFalse(owner.same_hardware(modules))

    def test_missing_archive_unchanged(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            row = dict(path='files.zip',fingerprint='a',copy='file')
            (root/'file').write_bytes(packed({'a.kicad_pcb':BOARD}))
            owner = find.Ownership([dict(folder='.',module='p1',files='',same_hardware='')],[])
            present = find.Scan('maker/synth',root,root,owner,RULES)
            previous = present.files([row],{})
            (root/'file').unlink()
            missing = find.Scan('maker/synth',root,root,owner,RULES)
            missing.files([row],previous)
            doc = next(d for d in missing.documents() if d['kind']=='board')
            self.assertEqual(doc['status'],'missing')
            self.assertEqual(doc['fingerprint'],present.documents()[0]['fingerprint'])


class Retry(unittest.TestCase):
    setUp,controls,add,run_both,rows = (Pipeline.setUp,Pipeline.controls,Pipeline.add,Pipeline.run_both,Pipeline.rows)
    def test_transient_failures_and_bang(self):
        self.add('dir!/a!.kicad_pcb',b'bad','board')
        self.add('note!',b'')
        self.add('test.pdf',b'bad','pdf')
        self.add('kit!.zip',packed({'wow!.kicad_pcb':BOARD}))
        self.run_both()
        self.assertEqual(len(self.parts),1)
        self.assertEqual(sum(d['status']=='unreadable' for d in self.reports),2)
        # Simulate recovery without any change to the supplied fingerprints.
        self.add('dir!/a!.kicad_pcb',BOARD,'board')
        self.run_both()
        self.assertEqual(len(self.parts),2)
        with patch.object(find,'inspect_tables',return_value=({},'recovered')) as tried:
            repo = 'maker/synth'
            places,skips,rules,_ = common.inputs(self.root)
            docs,_ = find.discover(repo,self.root,self.out,places,skips,rules)
            self.assertEqual(tried.call_count,1)
            self.assertIn('recovered',[d['reason'] for d in docs])
