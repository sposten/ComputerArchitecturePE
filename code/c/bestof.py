"""Run each benchmark many times and keep the best (smallest) time in every cell.

A busy machine can only make a run slower, never faster, so the minimum is the
fairest number to quote.   python3 bestof.py 10 > results_m5max.txt"""
import re
import subprocess
import sys
import time

TIMED = ["latency", "stride", "matrix", "false_sharing", "page_faults", "switch_cost", "branches"]
ONCE = ["race", "ordering", "queue"]                  # correctness demos: one run is the point
NUMBER = re.compile(r"\d+\.\d+|\d+(?= *$)", re.M)

def run(name):
    return subprocess.run([f"bin/{name}"], capture_output=True, text=True, check=True).stdout

rounds = int(sys.argv[1]) if len(sys.argv) > 1 else 5
best = {}
for r in range(rounds):
    for name in TIMED:
        text = run(name)
        values = [float(v) for v in NUMBER.findall(text)]
        old = best.get(name)
        best[name] = (text, [min(a, b) for a, b in zip(old[1], values)] if old else values)
    time.sleep(3)
for name in TIMED:
    text, values = best[name]
    it = iter(values)
    def put(m):
        v = next(it)
        new = f"{v:.{len(m[0].partition('.')[2])}f}"
        return " " * (len(m[0]) - len(new)) + new
    print(f"== {name} (best of {rounds})")
    print(NUMBER.sub(put, text), end="")
for name in ONCE:
    print(f"== {name} (one run)")
    print(run(name), end="")
