"""Run the four offline steps in order."""
import sys
sys.dont_write_bytecode = True

from contextlib import contextmanager
import filecmp
import shutil

from common import CURRENT,options,message
import find
import extract
import parts_table
import results


@contextmanager
def archived(out,previous):
    """Keep the results of the run before this one in `previous`, and never more than that.
    If this run changes nothing, the older archive stays. The program never reads it."""
    unfinished,copy = (previous.with_name(previous.name+end) for end in ('.unfinished','.copy'))
    if unfinished.exists():
        shutil.rmtree(unfinished)
    # If a copy is left, the last run was interrupted. Then the copy has the last complete results, and not `out`.
    if not copy.exists() and (out/'answers.tsv').is_file():
        # .state only saves time in the next run, and it is large.
        shutil.copytree(out,unfinished,ignore=shutil.ignore_patterns('.state','.DS_Store'))
        unfinished.rename(copy)
    yield
    if not copy.exists():
        return
    tables = {f.name for folder in (out,copy) for f in folder.glob('*.tsv')}
    same,_,_ = filecmp.cmpfiles(out,copy,tables,shallow=False)
    if len(same)<len(tables):
        if previous.exists():
            shutil.rmtree(previous)
        copy.rename(previous)
    else:
        shutil.rmtree(copy)


def run(root,out):
    def steps():
        for step in (find,extract,parts_table,results):
            step.run(root,out)
    if out.resolve()!=CURRENT:
        return steps()
    with archived(out,out.with_name('previous')):
        steps()


if __name__=='__main__':
    try:
        run(*options())
    except (OSError,ValueError) as e:
        sys.exit(message(e))
