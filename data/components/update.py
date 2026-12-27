"""Run the four offline steps in order."""
import sys
sys.dont_write_bytecode = True

from contextlib import contextmanager
import filecmp
import shutil
import time

from common import CURRENT,options,message
import find
import extract
import parts_table
import results


def remove(folder):
    """Finder can write a .DS_Store into a folder while it is being deleted. Then the folder isn't empty, and deleting it fails."""
    for wait in (0.2,1,3):
        try:
            return shutil.rmtree(folder)
        except OSError:
            time.sleep(wait)
    shutil.rmtree(folder)


@contextmanager
def archived(out,previous):
    """Keep the results of the run before this one in `previous`. Folders with other names are left alone.
    If this run changes nothing, the older archive stays. The program never reads it."""
    unfinished,copy = (previous.with_name(previous.name+end) for end in ('.unfinished','.copy'))
    if unfinished.exists():
        remove(unfinished)
    # If a copy is left, the last run was interrupted. Then the copy has the last complete results, and not `out`.
    if not copy.exists() and (out/'answers.tsv').is_file():
        # .state only saves time in the next run, and it is large.
        shutil.copytree(out,unfinished,ignore=shutil.ignore_patterns('.state','.DS_Store'))
        unfinished.rename(copy)
    yield
    if not copy.exists():
        return
    names = {str(f.relative_to(folder)) for folder in (out,copy) for f in folder.rglob('*') if f.is_file()}
    names = {n for n in names if not n.startswith('.state') and not n.endswith('.DS_Store')}
    same,_,_ = filecmp.cmpfiles(out,copy,names,shallow=False)
    if len(same)<len(names):
        if previous.exists():
            remove(previous)
        copy.rename(previous)
    else:
        # What is left of `copy` must never look like the results of an interrupted run.
        copy.rename(unfinished)
        remove(unfinished)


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
