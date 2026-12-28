"""The script that fills the input folder. Invented examples only."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import fill_input as F


def module(i,folder,repo='maker/repo',sha='abc1234'):
    return dict(id=i,repo=repo,module_dir=folder,sha=sha,date='2026-01')


def line(i,folder='',files='',repo='maker/repo',same='',note=''):
    return dict(module=i,repo=repo,folder=folder,files=files,same_hardware=same,note=note)


class Fill(unittest.TestCase):
    def repo(self,modules,listed,files,skips=(),unusable=(),belongs=None):
        self.report = []
        _,repos = F.compare_lists(modules,listed,{},self.report)
        r = F.Repo('maker/repo',repos['maker/repo'],{l['module']:l for l in listed},F.Types(),self.report)
        r.files = {f:'0'*40 for f in files}
        r.check()
        r.set_aside([dict(module_dir=p,reason=w) for p,w in skips],[dict(path=p,reason='empty') for p in unusable],belongs or {})
        r.undecided()
        return r

    def said(self,what):
        return sorted(x[2] for x in self.report if x[1]==what)

    def test_shared_folder(self):
        # What the list gives to no module is named. A board is never given to one because of its name.
        self.repo([module('p1','.'),module('p2','.')],[line('p1',files='mix.kicad_pcb | mix.sch'),line('p2',files='b.zip!simple.kicad_pcb')],
                  ['mix.kicad_pcb','mix.sch','b.zip','mix 2.kicad_pcb','notes.csv','photo.jpg'])
        self.assertEqual(self.said('shared folder, module unknown'),['mix 2.kicad_pcb','notes.csv'])

    def test_list_no_longer_fits(self):
        self.repo([module('p1','a'),module('p2','b'),module('p3','b'),module('p4','gone')],
                  [line('p1','old','a/x.brd | a/moved.brd | a/HEY!_V1.pdf | z.zip!x.brd'),line('p2','b','b/y.brd'),line('p3'),line('p4','gone'),line('p9','a')],
                  ['a/x.brd','a/HEY!_V1.pdf','b/y.brd'])
        self.assertEqual(self.said('file in module-files.tsv not in the repo'),['a/moved.brd','z.zip!x.brd'])
        self.assertEqual(self.said('folder in module-files.tsv does not fit'),['b','old'])
        self.assertEqual(self.said('folder of the module not in the repo'),['gone'])
        self.assertEqual(self.said('module without files'),['b'])
        self.assertEqual([x[4] for x in self.report if x[1]=='module only in module-files.tsv'],['p9'])

    def test_module_missing_in_the_list(self):
        modules = [module('p1','.'),module('p2','.'),module('p10','.'),module('p3','/x',sha='sha256:abc')]
        with self.assertRaises(SystemExit) as stop:
            F.compare_lists(modules,[line('p1','.')],{},[])
        self.assertIn('p2, p10.',str(stop.exception))       # not p3, whose documents are on a web page
        # A module with a folder of its own needs no line. If another module has a file there, somebody has to decide.
        modules = [module('p1','a'),module('p2','b')]
        listed,report = [line('p1','a','a/x.brd')],[]
        _,repos = F.compare_lists(modules,listed,{},report)
        self.assertEqual([m['id'] for m in repos['maker/repo']],['p1','p2'])
        self.assertEqual((listed[1]['module'],listed[1]['folder'],listed[1]['files'],report[0][1]),('p2','b','','module not in module-files.tsv'))
        with self.assertRaises(SystemExit):
            F.compare_lists(modules,[line('p1','a','a/x.brd | b/y.brd')],{},[])
        # A file in the folder of a third module, which lies inside, isn't in the way.
        modules = [module('p1','a'),module('p2','a/new'),module('p3','a/new/old')]
        listed = [line('p1','a'),line('p3','a/new/old','a/new/old/x.brd')]
        F.compare_lists(modules,listed,{},[])
        self.assertEqual(listed[-1]['module'],'p2')

    def test_files_in_another_repo(self):
        report = []
        _,repos = F.compare_lists([module('p1','firmware')],[line('p1','firmware'),line('p1','','x.brd','maker/boards',note='why')],{'maker/boards':'def'},report)
        self.assertEqual([(m['repo'],m['sha'],m['module_dir']) for r in repos.values() for m in r],[('maker/repo','abc1234','firmware'),('maker/boards','def','.')])
        self.repo([module('p1','x','maker/own')],[line('p1','.','x.brd',note='why')],['x.brd'])
        self.assertEqual([x[3] for x in self.report],['modules.tsv says maker/own: why'])

    def test_skips(self):
        # Only what no module needs is a skip. The rest stays with its module.
        files = ['main/a.kicad_pcb','main/old/a.kicad_pcb','main/old/bom.csv','main/jlc/bom.csv','ctrl/c.kicad_pcb','x/y.brd','io/z.brd','far/q.brd']
        r = self.repo([module('p1','main')],[line('p1','main','main/a.kicad_pcb | main/old/bom.csv | io/z.brd')],files,
                      [('main/old','older version'),('main/jlc','fabrication outputs, covered by the X row'),('ctrl','older control sub-board'),
                       ('x','not a module'),('io','sub-board, part of the X row'),('far','part of the Y row'),('gone','whatever')],
                      ['main/a.kicad_pcb','gone.brd'],{('maker/repo','ctrl'):'p1'})
        # A file that the list names counts anyway, but doesn't bring back the rest of an old version.
        self.assertEqual(sorted(r.skips),['far','main/a.kicad_pcb','main/old','x'])
        self.assertEqual(self.said('entry of skips.tsv is part of a module'),['ctrl','io','main/jlc'])
        self.assertEqual(self.said('entry of skips.tsv not used')+self.said('entry of components-skips.tsv not used'),['gone','gone.brd'])

    def test_answers_by_hand(self):
        entry = dict(module='p1',answer='THT',reason='why',documents='https://a.example/x',fingerprints='abc',by='d',date='2026-12-25')
        def lines(web,**more):
            return F.answers_by_hand([dict(entry,**more)],{'p1':module('p1','.')},web)
        self.assertEqual(lines({'https://a.example/x':'abc'}),[('p1','THT','https://a.example/x','why','d','')])
        self.assertEqual(lines({'https://a.example/x':'abd'})[0][5],'https://a.example/x')       # it has changed
        self.assertEqual(lines({})[0][5],'https://a.example/x')                                  # it isn't there any more
        for wrong,says in ((dict(answer='tht'),"answer 'tht'"),(dict(fingerprints=''),'--write'),
                           (dict(documents='https://a.example/x | https://a.example/y',fingerprints='abc | '),'--write'),(dict(module='p2'),"isn't in modules.tsv"),
                           (dict(documents='x.brd'),'no saved list of maker/repo')):
            with self.assertRaises(SystemExit) as stop:
                lines({},**wrong)
            self.assertIn(says,str(stop.exception))

    def test_file_in_both_tables(self):
        listed = [line('p1',files='a.brd | b.zip!x.brd | HEY!.sch'),line('p2',files='a.brd',repo='other/repo')]
        def check(*paths):
            F.check_ruled_out(listed,[dict(repo='maker/repo',path=p,reason='old') for p in paths])
        check('c.brd','b.zip!y.brd')
        for path,named in (('a.brd','a.brd'),('b.zip!x.brd','b.zip!x.brd'),('b.zip','b.zip!x.brd'),('HEY!.sch','HEY!.sch')):
            with self.assertRaises(SystemExit) as stop:
                check(path)
            self.assertIn('p1: maker/repo '+named,str(stop.exception))
            self.assertNotIn('p2',str(stop.exception))

    def test_reasons_of_skips(self):
        for reason in ('older version','an Older board','superseded by v2','solder fume fan controller - not a synth module'):
            self.assertTrue(F.NOT_NEEDED.search(reason),reason)
        for reason in ('schematic / board folder - part of the repo-root row','solder jig of the X row','bottom board, pooled in the X row'):
            self.assertFalse(F.NOT_NEEDED.search(reason),reason)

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
