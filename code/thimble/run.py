"""Run a bare-metal program:  python run.py programs/hello.s"""
import sys
from cpu import run_program

m = run_program(open(sys.argv[1]).read())
print(m.output, end="")
print(f"[{m.mtime} instructions]")
