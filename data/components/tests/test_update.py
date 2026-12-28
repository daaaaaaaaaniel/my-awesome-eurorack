"""An invented project. Every edit is made in a disposable folder."""
import csv
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import common
import zlib

BOARD = '''(kicad_pcb (footprint "R_0603" (layer "F.Cu") (attr smd)
 (property "Reference" "R1") (property "Value" "4k7") (at 1 2)
 (pad "1" smd rect) (pad "2" smd rect)))'''


def work(name,seconds):
    time.sleep(seconds)
    return seconds,time.monotonic()


class Update(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.input=self.root/'input'
        (self.input/'repo-index/owner').mkdir(parents=True)
        self.out=self.root/'out'
        self.index=self.input/'repo-index/owner/dev.tsv'
        self.places=self.input/'places.tsv'
        self.places.write_text('module\trepo\tcommit\tfolder\tfiles\tsame_hardware\n'
                               'p1\towner/dev\tabc1234\tunit\tunit/a.kicad_pcb\t\n'
                               'p2\towner/dev\tabc1234\tother\t\t\n')
        self.entries()
        (self.input/'agent-paths.tsv').write_text('kind\ttext\nfile\tagents.md\n')
        (self.input/'skips.tsv').write_text('repo\tpath\treason\n')
        self.files={'unit/a.kicad_pcb':BOARD,'unit/BOM.csv':'Ref,Value,MPN\nR1,4k7,abc1\n',
                    'other/empty.kicad_pcb':'(kicad_pcb)'}
        self.refresh()
        self.lists=self.root/'spec/components/lists'
        shutil.copytree(common.LISTS,self.lists)
        target=self.root/'data/components'
        target.mkdir(parents=True)
        for file in common.HERE.glob('*.py'):
            shutil.copyfile(file,target/file.name)

    def entries(self,*lines):
        (self.input/'by-hand.tsv').write_text('module\tanswer\tdocuments\treason\tby\tchanged\n'+''.join('\t'.join(r)+'\n' for r in lines))

    def refresh(self):
        lines=['path\tfingerprint\tcopy']
        for name,data in self.files.items():
            fp=hashlib.sha1(data.encode()).hexdigest()
            (self.input/fp).write_text(data)
            lines.append(f'{name}\t{fp}\t{fp}')
        self.index.write_text('\n'.join(lines)+'\n')

    def update(self,folder='out'):
        subprocess.run([sys.executable,'-B','data/components/update.py','--input','input',
                        '--output',folder],cwd=self.root,stdout=subprocess.PIPE,check=True)
        self.assertNotIn('repo failed',(self.root/folder/'report.tsv').read_text())

    def rows(self,path):
        return list(common.read_table(self.out/(path+'.tsv'),output=True))

    def compare(self):
        self.update()
        self.update('new')
        def snapshot(folder):
            return {f.relative_to(folder):f.read_bytes() for f in folder.rglob('*') if f.is_file()}
        self.assertEqual(snapshot(self.out),snapshot(self.root/'new'))
        shutil.rmtree(self.root/'new')

    def test_one_archived_run(self):
        home=self.root/'data/components'
        def update(code=0):
            done=subprocess.run([sys.executable,'-B','data/components/update.py','--input','input'],cwd=self.root,
                                stdout=subprocess.PIPE,stderr=subprocess.PIPE)
            self.assertEqual(done.returncode,code)
        def text(folder):
            return (home/folder/'parts-table.tsv').read_text()
        def folders():
            return sorted(p.name for p in home.iterdir() if p.is_dir())
        def value(new):
            self.files['unit/BOM.csv']=f'Ref,Value,MPN\nR1,{new},abc1\n'
            self.refresh()
        update()
        self.assertEqual(folders(),['current'])                 # nothing to archive yet
        first=text('current')
        value('5k6')
        update()
        self.assertEqual(folders(),['current','previous'])
        self.assertEqual(text('previous'),first)
        self.assertFalse((home/'previous/.state').exists())
        second=text('current')
        # A folder with another name is left alone.
        shutil.copytree(home/'previous',home/'checkpoint')
        update()                                                # nothing changed, so the archive stays
        self.assertEqual((text('previous'),text('current')),(first,second))
        value('8k2')
        update()
        self.assertEqual((folders(),text('previous'),text('checkpoint')),(['checkpoint','current','previous'],second,first))
        shutil.rmtree(home/'checkpoint')
        # An interrupted run leaves the last complete results in the archive.
        third,places=text('current'),self.places.read_text()
        self.places.write_text('wrong\n')
        update(1)
        self.assertEqual(text('previous'),second)
        (home/'current/parts-table.tsv').write_text('half\n')
        self.places.write_text(places)
        value('9k1')
        update()
        self.assertEqual((folders(),text('previous')),(['current','previous'],third))
        # A change in a single file of a subfolder counts too.
        file=next((home/'current/saved').glob('*.tsv'))
        good=file.read_text()
        file.write_text('older\n')
        shutil.rmtree(home/'current/.state')
        update()
        self.assertEqual(file.read_text(),good)
        self.assertEqual((home/'previous'/file.relative_to(home/'current')).read_text(),'older\n')
        third=text('previous')
        self.update('trial')                                    # a trial has no archive and touches neither of them
        self.assertEqual((folders(),text('previous')),(['current','previous'],third))

    def test_finder_writes_into_a_folder_that_is_deleted(self):
        import update
        out,previous=self.root/'results',self.root/'previous'
        for folder,text in ((out,'now'),(previous,'before')):
            folder.mkdir()
            (folder/'answers.tsv').write_text(text)
        really=shutil.rmtree
        def finder(times):
            left=[times]
            def delete(folder):
                really(folder)
                if left[0]:
                    left[0]-=1
                    folder.mkdir()
                    (folder/'.DS_Store').write_text('')
                    raise OSError('Directory not empty')
            return delete
        def names():
            return sorted(f.name for f in self.root.glob('previous*'))
        def unchanged_run(times):
            with patch.object(update.shutil,'rmtree',finder(times)),patch.object(update.time,'sleep'):
                with update.archived(out,previous):
                    pass
        unchanged_run(2)
        self.assertEqual(names(),['previous'])
        with self.assertRaises(OSError):
            unchanged_run(9)
        # The rest isn't taken for the results of an interrupted run, and the next run clears it away.
        self.assertEqual(names(),['previous','previous.unfinished'])
        unchanged_run(0)
        self.assertEqual((names(),(previous/'answers.tsv').read_text()),(['previous'],'before'))

    def test_a_long_repo_does_not_hold_up_the_others(self):
        done = list(common.parallel(work,[('long',1)]+[(f'short {i}',.2) for i in range(5)]+[('bad',None)]))
        finished = [d[1][1] for d in done[:-1]]
        # If the others waited, only one of them would be ready before the long one. The order holds on a busy computer too.
        self.assertGreater(sum(f<finished[0] for f in finished[1:]),1)
        self.assertEqual([d[0] for d in done],['long']+[f'short {i}' for i in range(5)]+['bad'])
        self.assertEqual([d[1][0] for d in done[:-1]],[1]+[.2]*5)
        self.assertTrue(done[-1][2])

    def test_pdf_on_a_busy_computer(self):
        # A `pdftotext` of our own takes too long the first time, always, or never.
        patterns=self.root/'data/components/patterns.py'
        code=patterns.read_text()
        self.assertEqual(code.count('PDF_TIME = 600'),1)
        patterns.write_text(code.replace('PDF_TIME = 600','PDF_TIME = 5'))
        tool=self.root/'bin/pdftotext'
        tool.parent.mkdir()
        def run(slow,folder):
            tool.write_text(f'#!/bin/sh\ncat >/dev/null\n{slow}\nprintf "Ref    Value\\nR1     4k7\\nR2     10k\\n"\n')
            tool.chmod(0o755)
            with patch.dict(os.environ,PATH=f"{tool.parent}:{os.environ['PATH']}"):
                self.update(folder)
            names=('documents','report','parts-table','answers')
            return {n:(self.root/folder/(n+'.tsv')).read_text() for n in names}
        self.files['unit/BOM.pdf']='%PDF of our own'
        self.refresh()
        quiet=run('','quiet')
        self.assertIn('R2',quiet['parts-table'])
        self.assertEqual(run('[ -e "$0.seen" ] || { touch "$0.seen"; exec sleep 60; }','busy'),quiet)
        never=run('exec sleep 60','never')
        self.assertIn(common.TIME_RAN_OUT,never['report'])
        self.assertIn(common.TIME_RAN_OUT,never['documents'])
        # The next run tries it again.
        self.assertEqual(run('','never'),quiet)

    def test_three_edits(self):
        self.update()
        before=self.rows('answers')
        self.assertEqual(self.rows('grades')[0]['grade'],'parts-identified')
        self.files['unit/BOM.csv']='Ref,Value,MPN\nR1,4k7,\n'
        self.refresh()
        self.compare()
        # In answers.tsv, only the grade of the whole module is different.
        self.assertEqual((before[0]['grade'],self.rows('answers')),('parts-identified',[dict(before[0],grade='cpl-ready'),before[1]]))
        self.assertEqual(self.rows('grades')[0]['grade'],'cpl-ready')
        file=self.lists/'reference-letters.tsv'
        checkpoint=common.state_dir(self.out,'owner/dev')/'extract.json'
        previous=checkpoint.stat().st_mtime_ns
        file.write_text(file.read_text().replace('R\tother\n','R\taccessory\n'))
        self.compare()
        self.assertEqual(self.rows('answers')[0]['answer'],'')
        self.assertEqual(previous,checkpoint.stat().st_mtime_ns)
        self.places.write_text(self.places.read_text().replace('other\t\t\n','other\tunit/a.kicad_pcb\t\n'))
        self.compare()
        self.assertEqual(previous,checkpoint.stat().st_mtime_ns)
        self.assertTrue(list((self.out/'generated-boms/p2').glob('*.tsv')))
        self.assertEqual(len([r for r in self.rows('module-documents') if r['modules']=='p1 | p2']),2)

    def test_saved_state_is_compressed(self):
        def files():
            return {f:f.read_bytes() for f in (self.out/'.state').rglob('*') if f.is_file()}
        self.update()
        results={f:f.read_bytes() for f in self.out.rglob('*') if f.is_file() and '.state' not in f.parts}
        before=files()
        self.assertTrue(before)
        self.assertFalse([f for f,data in before.items() if data[:1] in (b'{',b'[')])
        # An uncompressed state of an older program is read, and nothing of it stays behind.
        for f,data in before.items():
            f.write_bytes(zlib.decompress(data))
        self.update()
        self.assertEqual(files(),before)
        self.assertEqual({f:f.read_bytes() for f in results},results)
        # The same content isn't written again.
        times={f:f.stat().st_mtime_ns for f in before}
        self.update()
        self.assertEqual({f:f.stat().st_mtime_ns for f in before},times)
        damaged=self.out/'.state'/'repos.json'
        damaged.write_bytes(damaged.read_bytes()[:-9])
        with self.assertRaises(ValueError):
            common.read_state(damaged,None)

    def test_answers_by_hand(self):
        self.places.write_text(self.places.read_text()+'p7\t\t\t\t\t\np8\t\t\t\t\t\n')       # their documents are only on a web page
        def snapshot():
            return {str(f.relative_to(self.out)):(f.stat().st_mtime_ns,f.read_bytes()) for f in self.out.rglob('*') if f.is_file()}
        self.entries(['p2','THT','','a drawing','d',''],['p7','THT','','a photo','Claude',''])
        self.update()
        answers={r['module']:r for r in self.rows('answers')}
        self.assertEqual({m:(r['answer'],r['by'],r['program_answer'],r['reason_by_hand'],r['look']) for m,r in answers.items()},
                         {'p1':('SMD','program','SMD','',''),'p2':('THT','d','','a drawing',''),
                          'p7':('THT','Claude','','a photo',''),'p8':('','program','','','')})
        self.assertEqual({(answers[m]['reason'],answers[m]['grade_reason'],answers[m]['smd'],answers[m]['commit']) for m in ('p7','p8')},
                         {('the documents are only on a web page',)*2+('','')})
        self.assertEqual([(r['smd'],r['tht'],r['unclear'],r['grade']) for r in answers.values()][0],('1','0','0','parts-identified'))
        for table in ('grades','generated-boms'):
            self.assertEqual([r['reason'] for r in self.rows(table) if r['module']=='p8'],['the documents are only on a web page'])
        before=snapshot()
        # Another entry only changes the line of this module, and the report names it if somebody has to look.
        self.entries(['p1','THT','','why','d','BOM.pdf'],['p2','THT','','a drawing','d',''],['p7','THT','','a photo','Claude',''],['p9','THT','','x','d',''])
        self.update()
        self.assertEqual({k for k,v in snapshot().items() if v!=before[k]},{'answers.tsv','report.tsv'})
        now={r['module']:r for r in self.rows('answers')}
        self.assertEqual({m for m in now if now[m]!=answers[m]},{'p1'})
        look='changed or not there any more: BOM.pdf'
        self.assertEqual([now['p1'][k] for k in ('answer','by','program_answer','compared','look')],['THT','d','SMD','another answer',look])
        self.assertEqual([(r['path'],r['detail']) for r in self.rows('report') if 'by hand' in r['issue']],
                         [('p9','the module has no line in the results'),('p1',look)])
        self.compare()

    def test_answers_by_hand_and_the_program(self):
        """Every row of the rule in spec-post-beta.md, 'What if somebody has worked out the answer by hand?'"""
        def result(answer,documents,module='p1'):
            self.entries([module,answer,documents,'why','d',''])
            self.update()
            line,=[r for r in self.rows('answers') if r['module']==module]
            return line['answer'],line['by'],line['program_answer'],line['compared'],line['look']
        self.update()
        self.assertEqual([(r['answer'],r['by'],r['compared']) for r in self.rows('answers')][0],('SMD','program',''))
        self.assertEqual(result('THT','a drawing.pdf','p2'),('THT','d','','no answer from the program',''))
        self.assertEqual(result('SMD','unit/a.kicad_pcb'),('SMD','program','SMD','same answer, same evidence',''))
        self.assertEqual(result('SMD','photo.jpg | unit/a.kicad_pcb'),('SMD','program','SMD','same answer, same evidence',''))
        self.assertEqual(result('SMD','README.md'),('SMD','d','SMD','same answer, other evidence',''))
        self.assertEqual(result('SMD',''),('SMD','d','SMD','same answer, other evidence',''))
        self.assertEqual(result('THT','unit/a.kicad_pcb'),('THT','d','SMD','another answer',''))
        self.assertEqual(result('blank','unit/a.kicad_pcb'),('','d','SMD','another answer',''))
        self.assertEqual(self.rows('report'),[])
        # The program had taken over, and then finds another answer in the same document: the answer by hand counts again.
        self.assertEqual(result('SMD','unit/a.kicad_pcb')[1],'program')
        self.files['unit/a.kicad_pcb']=BOARD.replace('(attr smd)','(attr through_hole)').replace(' smd rect',' thru_hole circle').replace('R_0603','R_Axial_DIN0207')
        self.files['unit/BOM.csv']='Ref,Value,MPN\nR1,4k7,\n'
        self.refresh()
        self.assertEqual(result('SMD','unit/a.kicad_pcb'),('SMD','d','THT','another answer',''))
        self.compare()

    def test_quotation_marks_in_generated_boms(self):
        del self.files['unit/BOM.csv']
        self.files['unit/a.kicad_pcb']=BOARD.replace('4k7','1/4\\"')
        self.refresh()
        self.update()
        file,=(self.out/'generated-boms/p1').glob('*.tsv')
        self.assertIn('\t"1/4"""\t',file.read_text())
        row,=common.read_table(file,output=True,quoted=True)
        self.assertEqual((row['value'],row['references']),('1/4"','R1'))
        with file.open(newline='') as f:                         # every other reader of CSV files gets the same
            self.assertEqual(next(csv.DictReader(f,delimiter='\t'))['value'],'1/4"')

    def test_module_in_several_repos(self):
        # Both repos have a file with the same name.
        self.places.write_text(self.places.read_text()+'p1\towner/second\tdef5678\t.\t\t\n')
        fp=hashlib.sha1(b'second').hexdigest()
        (self.input/fp).write_text(BOARD.replace('R1','R7'))
        second=self.input/'repo-index/owner/second.tsv'
        second.write_text(f'path\tfingerprint\tcopy\nunit/a.kicad_pcb\t{fp}\t{fp}\n')
        self.update()
        boards={r['document']:r['references'] for r in self.rows('parts-table') if r['module']=='p1' and r['kind']=='board'}
        self.assertEqual(sorted(boards),['owner/second/unit/a.kicad_pcb','unit/a.kicad_pcb'])
        self.assertIn('R7',boards['owner/second/unit/a.kicad_pcb'])
        self.assertEqual(sorted(r['board'] for r in self.rows('grades') if r['module']=='p1'),sorted(boards))
        self.assertEqual([(r['module'],r['commit']) for r in self.rows('answers')],
                         [('p1','owner/dev@abc1234 | owner/second@def5678'),('p2','owner/dev@abc1234')])
        self.compare()

    def test_replacement_and_obsolete_boms(self):
        del self.files['unit/BOM.csv']
        self.refresh()
        self.update()
        self.assertEqual(len(list((self.out/'generated-boms/p1').glob('*.tsv'))),1)
        self.assertFalse(any(r['issue']=='new drawing' for r in self.rows('report')))
        self.files['unit/BOM.csv']='Ref,Value\nR1,4k7\n'
        self.refresh()
        self.compare()
        self.assertFalse(list((self.out/'generated-boms/p1').glob('*.tsv')))
        checkpoint=common.state_dir(self.out,'owner/dev')/'parts.json'
        before=checkpoint.stat().st_mtime_ns
        self.files['unit/a.kicad_pcb']=BOARD.replace('at 1 2','at 3 4')
        self.refresh()
        self.update()
        self.assertEqual(before,checkpoint.stat().st_mtime_ns)
