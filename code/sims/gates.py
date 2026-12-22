"""An 8-bit ALU, a latch and a register built from one gate: NAND."""

def NAND(a, b): return 1 - (a & b)
def NOT(a):     return NAND(a, a)
def AND(a, b):  return NOT(NAND(a, b))
def OR(a, b):   return NAND(NOT(a), NOT(b))
def XOR(a, b):
    n = NAND(a, b)
    return NAND(NAND(a, n), NAND(b, n))
def MUX(sel, a, b):                      # sel = 0 picks a, sel = 1 picks b
    return OR(AND(NOT(sel), a), AND(sel, b))

def alu(x, y, op, width=8):
    """op: 0 add, 1 subtract, 2 and, 3 or.   Returns (result, zero, carry)."""
    subtract, logic, use_or = int(op == 1), op >> 1, op & 1
    carry, result, any_bit = subtract, 0, 0
    for i in range(width):
        a, b = x >> i & 1, y >> i & 1
        b2 = XOR(b, subtract)            # flip y's bits to subtract
        half = XOR(a, b2)
        total = XOR(half, carry)
        carry = OR(AND(a, b2), AND(carry, half))
        bit = MUX(logic, total, MUX(use_or, AND(a, b), OR(a, b)))
        result |= bit << i
        any_bit = OR(any_bit, bit)
    return result, NOT(any_bit), carry

class DLatch:
    """Four NAND gates in a loop. While enable is 1, q follows d; at 0 it holds."""
    def __init__(self): self.q, self.nq = 0, 1
    def update(self, d, enable):
        s, r = NAND(d, enable), NAND(NOT(d), enable)
        for _ in range(3):               # let the feedback loop settle
            self.q, self.nq = NAND(s, self.nq), NAND(r, self.q)
        return self.q

class FlipFlop:
    """Two latches back to back: q changes only when the clock goes from 0 to 1."""
    def __init__(self): self.first, self.second = DLatch(), DLatch()
    def update(self, d, clock):
        return self.second.update(self.first.update(d, NOT(clock)), clock)

if __name__ == "__main__":
    for x in range(256):                 # test every possible input
        for y in range(256):
            assert alu(x, y, 0)[0] == (x + y) % 256
            assert alu(x, y, 1)[0] == (x - y) % 256
            assert alu(x, y, 2)[0] == x & y and alu(x, y, 3)[0] == x | y
    print("ALU: all 262,144 cases correct")
    print("200 + 100 =", alu(200, 100, 0), "  7 - 7 =", alu(7, 7, 1))
    f = FlipFlop()
    print("clock data -> q")
    for clock, d in [(0, 1), (1, 1), (1, 0), (0, 0), (1, 0)]:
        print(f"  {clock}    {d}      {f.update(d, clock)}")
