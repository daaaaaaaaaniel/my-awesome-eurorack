"""The script that fills the input folder. Invented examples only."""
import collections
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import fill_input as F


def module(i,folder,basis='',schematic='',link=''):
    return dict(id=i,repo='maker/repo',module_dir=folder,sha='abc1234',date='2026-01',comp_basis=basis,
                schematic=schematic,link=link)


class Fill(unittest.TestCase):
    def repo(self,modules,files,skips=(),pins=None,belongs=None,links=None,unusable=()):
        self.report = []
        r = F.Repo('maker/repo',modules,F.Types(),self.report)
        r.files = {f:'0'*40 for f in files}
        empty = lambda: collections.defaultdict(list)
        tables = dict(observed=empty(),html=empty(),links=empty(),pins=pins or {},belongs=belongs or {},
                      unusable={'maker/repo':[dict(path=p,reason='empty') for p in unusable]},
                      skips={'maker/repo':[dict(module_dir=p,reason=w) for p,w in skips]})
        tables['links'].update(links or {})
        r.unneeded = [p for p,w in skips if F.NOT_NEEDED.search(w)]
        r.evidence(tables)
        r.set_aside(tables)
        r.schematics_of_other_boards()
        r.schematics()
        r.divide()
        r.neighbours()
        return r

    def named(self,r,i):
        return sorted(r.named[i])

    def test_shared_folder(self):
        r = self.repo([module('p1','.','kicad footprints (files=1: mix.kicad_pcb): smd=1'),
                       module('p2','.','kicad footprints (files=1: simplemix.kicad_pcb): smd=1')],
                      ['mix.kicad_pcb','simplemix.kicad_pcb','mix.sch','simplemix.sch','simplemix BOM.csv','other.kicad_pcb','notes.csv'])
        self.assertEqual(self.named(r,'p1'),['mix.kicad_pcb','mix.sch'])
        self.assertEqual(self.named(r,'p2'),['simplemix BOM.csv','simplemix.kicad_pcb','simplemix.sch'])
        self.assertEqual({x[2] for x in self.report},{'other.kicad_pcb','notes.csv'})

    def test_modules_with_the_same_board_share_everything(self):
        basis='kicad footprints (files=1: main.kicad_pcb): smd=1'
        r = self.repo([module('p1','a',basis),module('p2','a',basis)],['a/main.kicad_pcb','a/parts.csv'])
        self.assertEqual(self.named(r,'p1'),self.named(r,'p2'))
        self.assertIn('a/parts.csv',self.named(r,'p1'))

    def test_same_hardware(self):
        report=[]
        rows=[dict(module=m,same_as=s,note='') for m,s in (('p9','p9'),('p12','p9'),('p77','p9'))]
        self.assertEqual(F.same_hardware(rows,{'o/r':[dict(id='p9'),dict(id='p12')]},report),{'p9':'p9','p12':'p9'})
        self.assertEqual([r[4] for r in report],['p77'])

    def test_unusable_board(self):
        basis='kicad footprints (files=1: main.kicad_pcb): smd=1'
        r = self.repo([module('p1','a',basis)],['a/main.kicad_pcb','a/main.kicad_sch'],unusable=['a/main.kicad_pcb','gone.brd'])
        self.assertNotIn('a/main.kicad_pcb',self.named(r,'p1'))
        self.assertEqual(r.skips,{'a/main.kicad_pcb':'empty'})
        self.assertIn('gone.brd',[x[2] for x in self.report])

    def test_skips(self):
        # Only what no module needs is a skip. The rest stays with its module.
        r = self.repo([module('p1','main')],['main/a.kicad_pcb','main/old/a.kicad_pcb','main/jlc/bom.csv','ctrl/c.kicad_pcb','x/y.brd'],
                      [('main/old','older version'),('main/jlc','fabrication outputs, covered by the X row'),
                       ('ctrl','control sub-board, part of the X row'),('x','not a module'),('gone','whatever')],
                      belongs={('maker/repo','ctrl'):'p1'})
        self.assertEqual(sorted(r.skips),['main/old','x'])
        self.assertEqual(self.named(r,'p1'),['ctrl/c.kicad_pcb'])
        self.assertIn('entry of skips.tsv not used',[x[1] for x in self.report])

    def test_pin_sets_the_other_boards_aside(self):
        r = self.repo([module('p1','.')],['a.brd','b.brd','b.sch'],pins={'p1':(r'(^|/)a\.brd$','d chose it')})
        self.assertEqual(self.named(r,'p1'),['a.brd','b.sch'])
        self.assertEqual(r.skips,{'b.brd':'comp_pins.tsv: d chose it'})
        # If the board that counts has a schematic of its own, the one of the other board goes with it.
        r = self.repo([module('p1','.')],['a.brd','a.sch','b.brd','b.sch'],pins={'p1':(r'(^|/)a\.brd$','d chose it')})
        self.assertEqual(self.named(r,'p1'),['a.brd','a.sch'])
        self.assertEqual(sorted(r.skips),['b.brd','b.sch'])

    def test_same_file_name_twice(self):
        r = self.repo([module('p1','m','kicad footprints (files=2: cpu.kicad_pcb, main.kicad_pcb): smd=1')],
                      ['m/new/cpu.kicad_pcb','m/new/main.kicad_pcb','m/before/main.kicad_pcb'])
        self.assertEqual(self.named(r,'p1'),['m/new/cpu.kicad_pcb','m/new/main.kicad_pcb'])

    def test_file_in_the_folder_of_another_module(self):
        url='https://github.com/maker/repo/blob/main/b/bom%201.csv'
        r = self.repo([module('p1','a'),module('p2','b')],['a/x.brd','b/bom 1.csv'],
                      links={'p1':[dict(url=url,kind='BOM')]})
        self.assertEqual(self.named(r,'p1'),['b/bom 1.csv'])
        self.assertEqual(self.named(r,'p2'),['b/bom 1.csv'])

    def test_archive_is_a_folder(self):
        self.assertTrue(F.inside('BBD.zip','BBD.zip'))
        self.assertTrue(F.inside('BBD.zip!a/b.brd','BBD.zip'))
        self.assertFalse(F.inside('BBD2.zip','BBD'))

    def test_agent_patterns_say_the_same_as_repofile(self):
        import common
        rules = F.agent_paths()
        for path in ['CLAUDE.md','a/.claude/x.py','docs/agents/a.md','docs/x/agents/a.md','.github/prompts/a.txt','my.mdc',
                     '.aider.conf','a/.aiderstuff/b.csv','skills/x.csv','skills','board.kicad_pcb','.github/workflows/a.md',
                     'x_AI_DIRECTIVE.md','a/AI/README.md','ai/notes.txt','AI/v1/README.md','panel/AI/front.ai','AI/BOM.csv','AI.md','MIDI/a.txt']:
            self.assertEqual(common.blocked(path,rules),F.repofile.for_agents(path),path)
        # The same inside archives, before anything is opened
        self.assertTrue(common.blocked('pcb.zip!AI/README.md',rules))
        self.assertFalse(common.blocked('pcb.zip!AI/front.ai',rules))


if __name__=='__main__':
    unittest.main()
