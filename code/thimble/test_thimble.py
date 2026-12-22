"""Tests for Thimble and Bobbin. Plain Python:  python test_thimble.py
Optional cross-checks against other people's work (slower, needs uv):
  uv run --no-project --with unicorn --with ziglang python test_thimble.py --cross"""
import random
import subprocess
import sys
import tempfile
from pathlib import Path

import asm
from cache import Cache
from cpu import RAM_BASE, Thimble, run_program
from run_bobbin import boot

OFF = "\n li t5, 0x00100000\n sw x0, 0(t5)\n"


def test_known_encodings():
    for text, word in [("addi x1, x0, 5", 0x00500093), ("add x3, x1, x2", 0x002081B3),
                       ("lw x5, 8(x2)", 0x00812283), ("sw x5, 12(x2)", 0x00512623)]:
        assert int.from_bytes(asm.assemble(text)[0], "little") == word, text

def test_signed_and_unsigned():
    m = run_program("li a0, -1\n li a1, 1\n slt a2, a0, a1\n sltu a3, a0, a1\n srai a4, a0, 4\n srli a5, a0, 28" + OFF)
    assert m.x[12:16] == [1, 0, 0xFFFFFFFF, 15]

def test_x0_stays_zero():
    assert run_program("addi x0, x0, 7\n mv a0, x0" + OFF).x[10] == 0

def test_bytes_sign_extend():
    m = run_program("la a0, d\n lb a1, 0(a0)\n lbu a2, 0(a0)" + OFF + "d: .word 0x80\n")
    assert m.x[11] == 0xFFFFFF80 and m.x[12] == 0x80

def trap_cause(body, user=False):
    """Run body with a handler that saves mcause in a0 and powers off."""
    prelude = "la t0, handler\n csrw mtvec, t0\n"
    if user:
        prelude += ("la t0, body\n csrw mepc, t0\n li t0, 0x0F00\n csrw pmpcfg0, t0\n"
                    "li t0, 0x20000000\n csrw pmpaddr0, t0\n li t0, 0x20040000\n csrw pmpaddr1, t0\n mret\n")
    m = run_program(prelude + "body:\n" + body + "\n handler:\n csrr a0, mcause\n csrr a1, mtval" + OFF)
    return m.x[10], m.x[11]

def test_exception_causes():
    assert trap_cause(".word 0") == (2, 0)                        # illegal instruction
    assert trap_cause("li t0, 0x80000002\n lw t1, 0(t0)") == (4, 0x80000002)   # misaligned load
    assert trap_cause("li t0, 0x40000000\n lw t1, 0(t0)") == (5, 0x40000000)   # nothing there
    assert trap_cause("li t0, 0x40000000\n sw t1, 0(t0)") == (7, 0x40000000)
    assert trap_cause("ecall")[0] == 11
    assert trap_cause("ecall", user=True)[0] == 8
    assert trap_cause("csrr t0, mstatus", user=True)[0] == 2      # privileged: refused
    assert trap_cause("li t0, 0x80100000\n lw t1, 0(t0)", user=True)[0] == 5
    assert trap_cause("li t0, 0x10000000\n sb t1, 0(t0)", user=True)[0] == 7   # no direct UART

def test_cache_by_hand():
    c = Cache(size=64, line=16, ways=2)                           # two sets
    pattern = [c.access(a) for a in (0x00, 0x04, 0x20, 0x40, 0x00, 0x40)]
    assert pattern == [False, True, False, False, False, True]
    assert c.split(0x1234) == (0x91, 1, 4)

def test_preemption_changes_order_not_results():
    letters = lambda out, chars: "".join(ch for ch in out if ch in chars)
    alone = boot(["primes"], 0).run()
    primes = alone.split("\n")[0].replace(" ", "")
    for time_slice in (150, 200, 300, 777, 5000):
        m = boot(["spinner", "primes", "rogue"], time_slice)
        out = m.run()
        assert out.count(".") == 6 and "pid 2, cause 7, address 0x80000000" in out
        body = "".join(l for l in out.split("\n") if "bobbin" not in l).replace("(denied)", "")
        assert letters(body, "0123456789") == primes, time_slice

def test_kernel_memory_untouched_by_rogue():
    m = boot(["rogue"], 300)
    before = bytes(m.ram[:0x400])
    m.run()
    assert bytes(m.ram[:0x400]) == before

def test_write_rejects_bad_ranges():
    base = """
    li a7, 1
    li a0, %s
    li a1, %s
    ecall
    mv s0, a0
    li a7, 2
    ecall
"""
    for ptr, length in [("0x80000000", "4"), ("0x8001FFFF", "2"), ("0x80010000", "-1"), ("0xFFFFFFFF", "2")]:
        m = boot([], 300)
        image, _ = asm.assemble(base % (ptr, length), RAM_BASE + 0x10000)
        m.load_image(image, RAM_BASE + 0x10000)
        m.x[10] = 1
        m.run()
        pcb = m.symbols["pcbs"] - RAM_BASE
        assert int.from_bytes(m.ram[pcb + 32:pcb + 36], "little") == 0xFFFFFFFF, (ptr, length)


# ---- cross-checks ----
def random_instruction(rng):
    r = lambda: rng.randrange(1, 32)
    kind = rng.choice("RRRIISSUULT")
    if kind == "R":
        return f"{rng.choice(list(asm.R_TYPE))} x{r()}, x{r()}, x{r()}"
    if kind == "I":
        return f"{rng.choice(list(asm.I_TYPE))} x{r()}, x{r()}, {rng.randrange(-2048, 2048)}"
    if kind == "S":
        return f"{rng.choice(list(asm.SHIFTS))} x{r()}, x{r()}, {rng.randrange(32)}"
    if kind == "U":
        return f"{rng.choice(['lui', 'auipc'])} x{r()}, {rng.randrange(1 << 20)}"
    size, ops = rng.choice([(1, ("lb", "lbu")), (2, ("lh", "lhu")), (4, ("lw",))])
    if kind == "T":
        ops = ({1: "sb", 2: "sh", 4: "sw"}[size],)
    return f"{rng.choice(ops)} x{r()}, {rng.randrange(-2048 // size, 2048 // size) * size}(x0)"

def cross_execute(count=20000):
    """Same random instructions, same start state: Thimble against the Unicorn emulator."""
    from unicorn import Uc, UC_ARCH_RISCV, UC_MODE_RISCV32
    from unicorn.riscv_const import UC_RISCV_REG_X0
    rng = random.Random(1)
    uc = Uc(UC_ARCH_RISCV, UC_MODE_RISCV32)
    uc.mem_map(RAM_BASE, 1 << 20)
    data = RAM_BASE + 0x8000
    corners = [0, 1, 0x7FFFFFFF, 0x80000000, 0xFFFFFFFF]
    for n in range(count):
        text = random_instruction(rng)
        regs = [0] + [rng.choice(corners) if rng.random() < .3 else rng.getrandbits(32) for _ in range(31)]
        if "(x0)" in text:                          # loads and stores: use a base inside RAM
            base = rng.randrange(1, 32)
            regs[base] = data
            text = text.replace("(x0)", f"(x{base})")
        elif rng.random() < .3:                     # and sprinkle in branches
            text = f"{rng.choice(list(asm.BRANCHES))} x{rng.randrange(32)}, x{rng.randrange(32)}, {RAM_BASE + 0x1000 + rng.randrange(-1000, 1000) * 4}"
        code = asm.assemble(text, RAM_BASE + 0x1000)[0]
        memory = rng.randbytes(4096)
        m = Thimble()
        m.load_image(memory, data - 2048); m.load_image(code, RAM_BASE + 0x1000)
        m.x, m.pc = regs[:], RAM_BASE + 0x1000
        m.step()
        uc.mem_write(data - 2048, memory); uc.mem_write(RAM_BASE + 0x1000, code)
        uc.ctl_remove_cache(RAM_BASE + 0x1000, RAM_BASE + 0x1004)
        for i in range(1, 32):
            uc.reg_write(UC_RISCV_REG_X0 + i, regs[i])
        uc.emu_start(RAM_BASE + 0x1000, 0, count=1)
        theirs = [uc.reg_read(UC_RISCV_REG_X0 + i) & 0xFFFFFFFF for i in range(32)]
        from unicorn.riscv_const import UC_RISCV_REG_PC
        assert m.x == theirs and m.pc == uc.reg_read(UC_RISCV_REG_PC), (text, regs)
        assert bytes(m.ram[0x7800:0x8800]) == bytes(uc.mem_read(data - 2048, 4096)), text
    print(f"ok   {count} random instructions match Unicorn")

def zig(*args):
    return subprocess.run([sys.executable, "-m", "ziglang", *args], check=True, capture_output=True)

def text_section(elf):
    """Pull .text out of a 32-bit ELF object."""
    import struct
    shoff, = struct.unpack_from("<I", elf, 32)
    shentsize, shnum, shstrndx = struct.unpack_from("<HHH", elf, 46)
    sec = [struct.unpack_from("<10I", elf, shoff + i * shentsize) for i in range(shnum)]
    names = sec[shstrndx][4]
    for s in sec:
        if elf[names + s[0]:].split(b"\0")[0] == b".text":
            return elf[s[4]:s[4] + s[5]]

CLANG = ["cc", "-target", "riscv32-freestanding", "-mcpu=generic_rv32+zicsr", "-mno-relax"]

def cross_assemble(count=3000):
    """Same source text through LLVM's assembler and ours: identical bytes?"""
    rng = random.Random(2)
    lines = [random_instruction(rng) for _ in range(count)]
    lines += ["ecall", "ebreak", "mret", "wfi", "csrrw x5, mscratch, x6", "csrrs x7, mcause, x0"]
    source = "\n".join(lines) + "\n"
    with tempfile.TemporaryDirectory() as d:
        Path(d, "t.s").write_text(source)
        zig(*CLANG, "-c", f"{d}/t.s", "-o", f"{d}/t.o")
        theirs = text_section(Path(d, "t.o").read_bytes())
    ours = asm.assemble(source)[0]
    assert ours == theirs, next(l for i, l in enumerate(lines) if ours[4*i:4*i+4] != theirs[4*i:4*i+4])
    print(f"ok   {len(lines)} instructions assemble to the same bytes as LLVM's assembler")

C_PROGRAM = r"""
#define UART (*(volatile unsigned char *)0x10000000)
#define OFF  (*(volatile unsigned *)0x00100000)
static int board[8], solutions;
static int safe(int r, int c) {
    for (int i = 0; i < r; i++) {
        int d = board[i] - c;
        if (d == 0 || d == r - i || d == i - r) return 0;
    }
    return 1;
}
static void place(int r) {
    if (r == 6) { solutions++; return; }
    for (int c = 0; c < 6; c++) if (safe(r, c)) { board[r] = c; place(r + 1); }
}
__asm__(".section .text._start\n.globl _start\n_start: lui sp, 0x80080\n j main\n.text\n");
int main(void) {
    place(0);
    UART = '0' + solutions; UART = '\n'; OFF = 0x5555;
    for (;;) {}
}
"""

def cross_compile():
    """Run real compiler output: a six-queens counter in C, compiled for RV32I."""
    with tempfile.TemporaryDirectory() as d:
        Path(d, "q.c").write_text(C_PROGRAM)
        Path(d, "l.ld").write_text("SECTIONS { . = 0x80000000; .text : { *(.text._start) *(.text*) } .data : { *(.data*) *(.sdata*) *(.rodata*) *(.bss*) *(.sbss*) } }")
        zig(*CLANG, "-O2", "-ffunction-sections", "-fno-sanitize=all", "-nostdlib", "-ffreestanding", "-Wl,-T," + f"{d}/l.ld", f"{d}/q.c", "-o", f"{d}/q.elf")
        elf = Path(d, "q.elf").read_bytes()
    import struct
    entry, phoff = struct.unpack_from("<II", elf, 24)
    phnum, = struct.unpack_from("<H", elf, 44)
    m = Thimble()
    for i in range(phnum):
        kind, off, va, _, size, _, _, _ = struct.unpack_from("<8I", elf, phoff + 32 * i)
        if kind == 1:
            m.load_image(elf[off:off + size], va)
    m.pc = entry
    assert m.run() == "4\n", m.output
    print(f"ok   C compiled for RV32I ran {m.mtime} instructions and found 4 six-queens solutions")


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
            print("ok  ", name)
    if "--cross" in sys.argv:
        cross_execute(); cross_assemble(); cross_compile()
