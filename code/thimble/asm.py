"""A tiny two-pass assembler for RV32I + Zicsr. Pass 1 finds labels, pass 2 emits bytes.

Usage: python asm.py program.s [base_address]     prints a listing
"""
import re
import struct
import sys

ABI = ("zero ra sp gp tp t0 t1 t2 s0 s1 a0 a1 a2 a3 a4 a5 a6 a7 "
       "s2 s3 s4 s5 s6 s7 s8 s9 s10 s11 t3 t4 t5 t6").split()
REG = {name: i for i, name in enumerate(ABI)} | {f"x{i}": i for i in range(32)} | {"fp": 8}
CSR = {"mstatus": 0x300, "mie": 0x304, "mtvec": 0x305, "mscratch": 0x340, "mepc": 0x341,
       "mcause": 0x342, "mtval": 0x343, "mip": 0x344, "pmpcfg0": 0x3A0, "pmpaddr0": 0x3B0,
       "pmpaddr1": 0x3B1, "pmpaddr2": 0x3B2, "pmpaddr3": 0x3B3, "mhartid": 0xF14}

# name: (funct3, funct7)
R_TYPE = {"add": (0, 0), "sub": (0, 0x20), "sll": (1, 0), "slt": (2, 0), "sltu": (3, 0),
          "xor": (4, 0), "srl": (5, 0), "sra": (5, 0x20), "or": (6, 0), "and": (7, 0)}
I_TYPE = {"addi": 0, "slti": 2, "sltiu": 3, "xori": 4, "ori": 6, "andi": 7}
SHIFTS = {"slli": (1, 0), "srli": (5, 0), "srai": (5, 0x20)}
LOADS = {"lb": 0, "lh": 1, "lw": 2, "lbu": 4, "lhu": 5}
STORES = {"sb": 0, "sh": 1, "sw": 2}
BRANCHES = {"beq": 0, "bne": 1, "blt": 4, "bge": 5, "bltu": 6, "bgeu": 7}
CSR_OPS = {"csrrw": 1, "csrrs": 2, "csrrc": 3}
FIXED = {"ecall": 0x00000073, "ebreak": 0x00100073, "mret": 0x30200073, "wfi": 0x10500073,
         "fence": 0x0FF0000F}


def check(value, low, high, what):
    if not low <= value <= high:
        raise ValueError(f"{what} {value} is outside {low}..{high}")
    return value


def enc_r(f7, rs2, rs1, f3, rd, op):
    return f7 << 25 | rs2 << 20 | rs1 << 15 | f3 << 12 | rd << 7 | op

def enc_i(imm, rs1, f3, rd, op):
    check(imm, -2048, 2047, "immediate")
    return (imm & 0xFFF) << 20 | rs1 << 15 | f3 << 12 | rd << 7 | op

def enc_s(imm, rs2, rs1, f3):
    check(imm, -2048, 2047, "store offset")
    imm &= 0xFFF
    return (imm >> 5) << 25 | rs2 << 20 | rs1 << 15 | f3 << 12 | (imm & 31) << 7 | 0x23

def enc_b(off, rs2, rs1, f3):
    check(off, -4096, 4094, "branch offset")
    o = off & 0x1FFF
    return ((o >> 12 & 1) << 31 | (o >> 5 & 63) << 25 | rs2 << 20 | rs1 << 15 | f3 << 12
            | (o >> 1 & 15) << 8 | (o >> 11 & 1) << 7 | 0x63)

def enc_j(off, rd):
    check(off, -(1 << 20), (1 << 20) - 2, "jump offset")
    o = off & 0x1FFFFF
    return ((o >> 20 & 1) << 31 | (o >> 1 & 0x3FF) << 21 | (o >> 11 & 1) << 20
            | (o >> 12 & 0xFF) << 12 | rd << 7 | 0x6F)


def expand(op, a):
    """Turn a pseudo-instruction into a list of real ones."""
    simple = {
        "nop": lambda: [("addi", ["x0", "x0", "0"])],
        "mv": lambda: [("addi", [a[0], a[1], "0"])],
        "not": lambda: [("xori", [a[0], a[1], "-1"])],
        "neg": lambda: [("sub", [a[0], "x0", a[1]])],
        "seqz": lambda: [("sltiu", [a[0], a[1], "1"])],
        "snez": lambda: [("sltu", [a[0], "x0", a[1]])],
        "j": lambda: [("jal", ["x0", a[0]])],
        "call": lambda: [("jal", ["ra", a[0]])],
        "jr": lambda: [("jalr", ["x0", "0(" + a[0] + ")"])],
        "ret": lambda: [("jalr", ["x0", "0(ra)"])],
        "beqz": lambda: [("beq", [a[0], "x0", a[1]])],
        "bnez": lambda: [("bne", [a[0], "x0", a[1]])],
        "bltz": lambda: [("blt", [a[0], "x0", a[1]])],
        "bgez": lambda: [("bge", [a[0], "x0", a[1]])],
        "bgt": lambda: [("blt", [a[1], a[0], a[2]])],
        "bgtu": lambda: [("bltu", [a[1], a[0], a[2]])],
        "ble": lambda: [("bge", [a[1], a[0], a[2]])],
        "csrr": lambda: [("csrrs", [a[0], a[1], "x0"])],
        "csrw": lambda: [("csrrw", ["x0", a[0], a[1]])],
        "la": lambda: [("lui", [a[0], f"%hi({a[1]})"]), ("addi", [a[0], a[0], f"%lo({a[1]})"])],
    }
    if op == "li":
        if re.fullmatch(r"-?\w+", a[1]) and re.match(r"-?\d", a[1]) and -2048 <= int(a[1], 0) <= 2047:
            return [("addi", [a[0], "x0", a[1]])]
        return expand("la", a)
    return simple[op]() if op in simple else [(op, a)]


class Assembler:
    def __init__(self, base=0x80000000):
        self.base, self.symbols, self.listing = base, {}, []

    def value(self, text):
        """Evaluate a number, a label, label+number, %hi(...) or %lo(...)."""
        text = text.strip()
        if m := re.fullmatch(r"%(hi|lo)\((.*)\)", text):
            v = self.value(m[2]) & 0xFFFFFFFF
            hi = (v + 0x800) >> 12 & 0xFFFFF
            return hi if m[1] == "hi" else ((v & 0xFFF) ^ 0x800) - 0x800
        total = 0
        for sign, term in re.findall(r"([+-]?)\s*([^+-]+)", text):
            term = term.strip()
            v = int(term, 0) if term[0].isdigit() else self.symbols[term]
            total += -v if sign == "-" else v
        return total

    def encode(self, op, a, pc):
        r = lambda i: REG[a[i]]
        def mem(text):                                   # "8(sp)" -> (8, 2)
            off, reg = re.fullmatch(r"(.*)\((\w+)\)", text).groups()
            return self.value(off or "0"), REG[reg]
        if op in FIXED:
            return FIXED[op]
        if op in R_TYPE:
            f3, f7 = R_TYPE[op]
            return enc_r(f7, r(2), r(1), f3, r(0), 0x33)
        if op in I_TYPE:
            return enc_i(self.value(a[2]), r(1), I_TYPE[op], r(0), 0x13)
        if op in SHIFTS:
            f3, f7 = SHIFTS[op]
            return enc_r(f7, check(self.value(a[2]), 0, 31, "shift"), r(1), f3, r(0), 0x13)
        if op in LOADS:
            off, base = mem(a[1])
            return enc_i(off, base, LOADS[op], r(0), 0x03)
        if op == "jalr":
            off, base = mem(a[1])
            return enc_i(off, base, 0, r(0), 0x67)
        if op in STORES:
            off, base = mem(a[1])
            return enc_s(off, r(0), base, STORES[op])
        if op in BRANCHES:
            return enc_b(self.value(a[2]) - pc, r(1), r(0), BRANCHES[op])
        if op == "jal":
            return enc_j(self.value(a[1]) - pc, r(0))
        if op in ("lui", "auipc"):
            return (self.value(a[1]) & 0xFFFFF) << 12 | r(0) << 7 | (0x37 if op == "lui" else 0x17)
        if op in CSR_OPS:
            return CSR[a[1]] << 20 | r(2) << 15 | CSR_OPS[op] << 12 | r(0) << 7 | 0x73
        raise ValueError(f"unknown instruction '{op}'")

    def assemble(self, source):
        items, pc = [], self.base
        for number, line in enumerate(source.splitlines(), 1):       # pass 1: sizes and labels
            text = re.sub(r'#(?=(?:[^"]*"[^"]*")*[^"]*$).*', "", line).strip()
            while m := re.match(r"(\w+):\s*", text):
                self.symbols[m[1]] = pc
                text = text[m.end():]
            if not text:
                continue
            op, _, rest = text.partition(" ")
            rest = rest.strip()
            if op == ".equ":
                name, val = rest.split(",")
                self.symbols[name.strip()] = self.value(val)
            elif op == ".asciz":
                data = rest[1:-1].encode().decode("unicode_escape").encode() + b"\0"
                items.append((number, pc, "data", data)); pc += len(data)
            elif op == ".space":
                items.append((number, pc, "data", bytes(self.value(rest)))); pc += self.value(rest)
            elif op == ".align":                                     # align to 2**n bytes
                pad = -pc % (1 << int(rest))
                items.append((number, pc, "data", bytes(pad))); pc += pad
            elif op == ".word":
                for word in rest.split(","):
                    items.append((number, pc, "word", word)); pc += 4
            else:
                args = [x.strip() for x in rest.split(",")] if rest else []
                for real_op, real_args in expand(op, args):
                    items.append((number, pc, real_op, real_args)); pc += 4
        out = bytearray()
        for number, pc, op, arg in items:                            # pass 2: bytes
            try:
                if op == "data":
                    out += arg
                    continue
                word = self.value(arg) & 0xFFFFFFFF if op == "word" else self.encode(op, arg, pc)
            except (ValueError, KeyError, AttributeError, IndexError) as e:
                raise SyntaxError(f"line {number}: {op}: {e}") from None
            out += struct.pack("<I", word)
            self.listing.append(f"{pc:08x}: {word:08x}  {op} {', '.join(arg) if op != 'word' else arg}")
        return bytes(out)


def assemble(source, base=0x80000000):
    a = Assembler(base)
    return a.assemble(source), a.symbols


if __name__ == "__main__":
    a = Assembler(int(sys.argv[2], 0) if len(sys.argv) > 2 else 0x80000000)
    a.assemble(open(sys.argv[1]).read())
    print("\n".join(a.listing))
