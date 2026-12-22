"""Estimate cycles for a real Thimble program on a classic five-stage pipeline.

Runs the program instruction by instruction and adds up penalties:
  * load followed at once by a user of the loaded value: 1 stall (with forwarding)
  * without forwarding: 2 stalls for a dependence on the previous instruction, 1 for the one before
  * wrong branch guess: 2 lost cycles; jumps: 1 lost cycle; cache miss: `penalty` cycles
"""
from cache import Cache
from cpu import Thimble
from asm import assemble


def reads(inst):
    op = inst & 0x7F
    rs1, rs2 = inst >> 15 & 31, inst >> 20 & 31
    if op in (0x33, 0x23, 0x63): return {rs1, rs2} - {0}
    if op in (0x13, 0x03, 0x67) or op == 0x73 and inst >> 12 & 7 in (1, 2, 3): return {rs1} - {0}
    return set()

def writes(inst):
    return 0 if inst & 0x7F in (0x23, 0x63, 0x0F) else inst >> 7 & 31


class NotTaken:
    def guess(self, pc): return False
    def learn(self, pc, taken): pass

class OneBit:
    """Remember what each branch did last time."""
    def __init__(self, entries=64): self.last, self.n = {}, entries
    def guess(self, pc): return self.last.get(pc // 4 % self.n, False)
    def learn(self, pc, taken): self.last[pc // 4 % self.n] = taken

class TwoBit:
    """A counter from 0 to 3 per branch: two wrong guesses in a row to change its mind."""
    def __init__(self, entries=64): self.count, self.n = [1] * entries, entries
    def guess(self, pc): return self.count[pc // 4 % self.n] >= 2
    def learn(self, pc, taken):
        i = pc // 4 % self.n
        self.count[i] = min(3, self.count[i] + 1) if taken else max(0, self.count[i] - 1)

class GShare:
    """Two-bit counters indexed by the branch address XOR the last few outcomes."""
    def __init__(self, entries=256, bits=8):
        self.count, self.n, self.history, self.mask = [1] * entries, entries, 0, (1 << bits) - 1
    def index(self, pc): return (pc // 4 ^ self.history) % self.n
    def guess(self, pc): return self.count[self.index(pc)] >= 2
    def learn(self, pc, taken):
        i = self.index(pc)
        self.count[i] = min(3, self.count[i] + 1) if taken else max(0, self.count[i] - 1)
        self.history = (self.history << 1 | taken) & self.mask


def simulate(source, predictor=None, forwarding=True, icache=None, dcache=None, penalty=20):
    m = Thimble()
    m.load_image(assemble(source)[0])
    predictor = predictor or NotTaken()
    n = dict(instructions=0, data_stalls=0, branches=0, wrong=0, jumps=0, miss_cycles=0)

    def watch(kind, where, taken=None):
        if kind == "branch":
            n["branches"] += 1
            n["wrong"] += predictor.guess(where) != taken
            predictor.learn(where, taken)
        elif kind == "fetch":
            if icache and not icache.access(where): n["miss_cycles"] += penalty
        elif dcache and not dcache.access(where, kind == "store"):
            n["miss_cycles"] += penalty
    m.watch = watch

    prev = prev2 = 0x13                                   # pretend two nops came before
    while not m.halted:
        off = m.pc - 0x80000000
        inst = int.from_bytes(m.ram[off:off + 4], "little")
        m.step()
        n["instructions"] += 1
        need = reads(inst)
        if forwarding:
            stall = int(prev & 0x7F == 0x03 and writes(prev) in need)
        else:
            stall = 2 if writes(prev) in need else 1 if writes(prev2) in need else 0
        n["data_stalls"] += stall
        n["jumps"] += inst & 0x7F in (0x6F, 0x67)
        prev, prev2 = inst, prev if stall < 1 else 0x13   # a stall puts a bubble in between
    n["cycles"] = (n["instructions"] + 4 + n["data_stalls"] + 2 * n["wrong"] + n["jumps"] + n["miss_cycles"])
    n["cpi"] = n["cycles"] / n["instructions"]
    return n, m


SUM = """
    la   s0, table
    li   s1, 200                # elements
    li   s2, 0                  # total
loop:
    lw   t0, 0(s0)
    add  s2, s2, t0             # uses the loaded value at once: one stall
    addi s0, s0, 4
    addi s1, s1, -1
    bnez s1, loop
""" + (OFF := """
    li   t1, 0x00100000
    li   t2, 0x5555
    sw   t2, 0(t1)
""") + "table: .space 800\n"
SUM_REORDERED = SUM.replace("    add  s2, s2, t0             # uses the loaded value at once: one stall\n", "") \
                   .replace("    addi s0, s0, 4\n", "    addi s0, s0, 4\n    add  s2, s2, t0\n")

NESTED = """
    li   s0, 100
outer:
    li   s1, 4
inner:
    addi s1, s1, -1
    bnez s1, inner              # taken, taken, taken, not taken, over and over
    addi s0, s0, -1
    bnez s0, outer
""" + OFF

MATRIX = """
    la   s0, matrix
    li   s1, 64                 # outer count
outer:
    mv   t1, s0
    li   t2, 64                 # inner count
inner:
    lw   t0, 0(t1)
    add  s2, s2, t0
    addi t1, t1, INNER_STEP
    addi t2, t2, -1
    bnez t2, inner
    addi s0, s0, OUTER_STEP
    addi s1, s1, -1
    bnez s1, outer
""" + OFF + ".align 8\nmatrix: .space 16384\n"
BY_ROWS = MATRIX.replace("INNER_STEP", "4").replace("OUTER_STEP", "256")
BY_COLUMNS = MATRIX.replace("INNER_STEP", "256").replace("OUTER_STEP", "4")

if __name__ == "__main__":
    print("Data hazards (sum of 200 numbers)")
    for label, src, fwd in [("no forwarding", SUM, False), ("forwarding", SUM, True), ("reordered", SUM_REORDERED, True)]:
        n, _ = simulate(src, forwarding=fwd)
        print(f"  {label:14} {n['instructions']} instructions  {n['data_stalls']:4} stalls  {n['cycles']} cycles  CPI {n['cpi']:.2f}")
    print("Branch predictors (nested loops)")
    for P in (NotTaken, OneBit, TwoBit, GShare):
        n, _ = simulate(NESTED, P())
        print(f"  {P.__name__:9} {n['wrong']:3} wrong of {n['branches']}  accuracy {1 - n['wrong'] / n['branches']:.1%}  CPI {n['cpi']:.2f}")
    print("Cache: 64 x 64 matrix of words, 1 KiB two-way cache, 16-byte lines")
    for label, src in [("by rows", BY_ROWS), ("by columns", BY_COLUMNS)]:
        d = Cache()
        n, _ = simulate(src, TwoBit(), dcache=d)
        print(f"  {label:11} {d.misses} misses in {d.hits + d.misses}  miss rate {d.miss_rate:.0%}  {n['cycles']} cycles  CPI {n['cpi']:.2f}")
