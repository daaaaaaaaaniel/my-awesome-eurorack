"""Run the four offline steps in order."""
import sys
sys.dont_write_bytecode = True

from common import options,message
import find
import extract
import parts_table
import results


def run(root,out):
    for step in (find,extract,parts_table,results):
        step.run(root,out)


if __name__=='__main__':
    try:
        run(*options())
    except (OSError,ValueError) as e:
        sys.exit(message(e))
