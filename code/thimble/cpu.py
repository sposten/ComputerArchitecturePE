"""Thimble: a small RISC-V computer. RV32I + Zicsr, machine and user mode, a timer,
a serial port and a simplified PMP (memory protection). One instruction per step."""
import struct

M32 = 0xFFFFFFFF
RAM_BASE, RAM_SIZE = 0x80000000, 1 << 20            # 1 MiB of RAM
UART, FINISHER = 0x10000000, 0x00100000             # print a byte / power off
MTIMECMP, MTIME = 0x02004000, 0x0200BFF8            # the timer's two registers

USER, MACHINE = 0, 3
MIE, MPIE, MPP = 1 << 3, 1 << 7, 3 << 11            # fields of mstatus
MTI = 1 << 7                                        # machine timer interrupt bit
MSTATUS, MIE_CSR, MTVEC, MEPC, MCAUSE, MTVAL, MIP = 0x300, 0x304, 0x305, 0x341, 0x342, 0x343, 0x344
CSRS = {MSTATUS, MIE_CSR, MTVEC, 0x340, MEPC, MCAUSE, MTVAL, MIP, 0x3A0, 0x3B0, 0x3B1, 0x3B2, 0x3B3, 0xF14}


class Trap(Exception):
    def __init__(self, cause, tval=0):
        self.cause, self.tval = cause, tval


def signed(x):
    return x - (1 << 32) if x & 0x80000000 else x

def sext(x, bits):                                  # sign-extend the low `bits` bits
    x &= (1 << bits) - 1
    return x - (1 << bits) if x >> (bits - 1) else x


class Thimble:
    def __init__(self):
        self.x = [0] * 32                           # registers; x0 is always 0
        self.pc, self.mode = RAM_BASE, MACHINE
        self.csr = dict.fromkeys(CSRS, 0)
        self.ram = bytearray(RAM_SIZE)
        self.mtime, self.mtimecmp = 0, (1 << 64) - 1
        self.output, self.halted = "", False
        self.watch = None                           # optional: called as watch(kind, ...)

    def load_image(self, data, addr=RAM_BASE):
        self.ram[addr - RAM_BASE:addr - RAM_BASE + len(data)] = data

    # ---- memory ----
    def check_access(self, addr, need, cause):
        """PMP, 'top of range' entries only. need: 1 read, 2 write, 4 execute."""
        if self.mode == MACHINE:
            return
        low = 0
        for i in range(4):
            cfg = self.csr[0x3A0] >> (8 * i) & 0xFF
            top = self.csr[0x3B0 + i] << 2
            if cfg >> 3 & 3 == 1 and low <= addr < top:
                if cfg & need:
                    return
                break
            low = top
        raise Trap(cause, addr)

    def read(self, addr, size, need=1):
        cause = 1 if need == 4 else 5
        if addr % size:
            raise Trap(0 if need == 4 else 4, addr)
        self.check_access(addr, need, cause)
        offset = addr - RAM_BASE
        if 0 <= offset < RAM_SIZE:
            if self.watch:
                self.watch("fetch" if need == 4 else "load", addr)
            return int.from_bytes(self.ram[offset:offset + size], "little")
        if need != 4 and addr in (MTIME, MTIME + 4):
            return self.mtime >> (8 * (addr - MTIME)) & M32
        raise Trap(cause, addr)

    def write(self, addr, size, value):
        if addr % size:
            raise Trap(6, addr)
        self.check_access(addr, 2, 7)
        offset = addr - RAM_BASE
        if 0 <= offset < RAM_SIZE:
            if self.watch:
                self.watch("store", addr)
            self.ram[offset:offset + size] = (value & ((1 << 8 * size) - 1)).to_bytes(size, "little")
        elif addr == UART:
            self.output += chr(value & 0xFF)
        elif addr == FINISHER:
            self.halted = True
        elif addr in (MTIMECMP, MTIMECMP + 4):
            shift = 8 * (addr - MTIMECMP)
            self.mtimecmp = self.mtimecmp & ~(M32 << shift) | (value & M32) << shift
        else:
            raise Trap(7, addr)

    # ---- traps ----
    def enter_trap(self, cause, tval):
        c, status = self.csr, self.csr[MSTATUS]
        c[MEPC], c[MCAUSE], c[MTVAL] = self.pc, cause, tval & M32
        status &= ~(MPP | MPIE)
        status |= self.mode << 11 | (MPIE if c[MSTATUS] & MIE else 0)
        c[MSTATUS] = status & ~MIE                  # interrupts off inside the handler
        self.mode, self.pc = MACHINE, c[MTVEC] & ~3

    def leave_trap(self):                           # the mret instruction
        status = self.csr[MSTATUS]
        self.mode = MACHINE if status & MPP else USER
        status = status & ~(MIE | MPP) | (MIE if status & MPIE else 0) | MPIE
        self.csr[MSTATUS] = status
        return self.csr[MEPC]

    def step(self):
        self.mtime += 1
        self.csr[MIP] = MTI if self.mtime >= self.mtimecmp else 0
        enabled = self.mode == USER or self.csr[MSTATUS] & MIE
        if enabled and self.csr[MIP] & self.csr[MIE_CSR] & MTI:
            self.enter_trap(1 << 31 | 7, 0)
            return
        try:
            inst = self.read(self.pc, 4, need=4)
            self.pc = self.execute(inst)
            self.x[0] = 0
        except Trap as t:
            self.enter_trap(t.cause, t.tval)

    def run(self, limit=5_000_000):
        while not self.halted:
            if limit == 0:
                raise TimeoutError(f"still running at pc={self.pc:#x}")
            self.step()
            limit -= 1
        return self.output

    # ---- one instruction ----
    def execute(self, inst):
        """Do one instruction and return the address of the next."""
        x, pc = self.x, self.pc
        op, rd, f3 = inst & 0x7F, inst >> 7 & 31, inst >> 12 & 7
        rs1, rs2, f7 = inst >> 15 & 31, inst >> 20 & 31, inst >> 25
        a, b = x[rs1], x[rs2]
        imm_i = sext(inst >> 20, 12)
        next_pc = pc + 4 & M32

        if op == 0x33 and (f7 == 0 or f7 == 0x20 and f3 in (0, 5)):      # register-register
            x[rd] = self.alu(f3, f7 == 0x20, a, b)
        elif op == 0x13 and (f3 not in (1, 5) or f7 == 0 or f7 == 0x20 and f3 == 5):
            x[rd] = self.alu(f3, f3 == 5 and f7 == 0x20, a, imm_i & M32)
        elif op == 0x03 and f3 in (0, 1, 2, 4, 5):                       # loads
            value = self.read(a + imm_i & M32, 1 << (f3 & 3))
            x[rd] = value if f3 & 4 else sext(value, 8 << f3) & M32
        elif op == 0x23 and f3 <= 2:                                     # stores
            self.write(a + sext(f7 << 5 | rd, 12) & M32, 1 << f3, b)
        elif op == 0x63 and f3 not in (2, 3):                            # branches
            less = signed(a) < signed(b) if f3 < 6 else a < b
            taken = (a == b if f3 < 4 else less) != (f3 & 1)
            if self.watch:
                self.watch("branch", pc, taken)
            if taken:
                off = (inst >> 31) << 12 | (rd & 1) << 11 | (f7 & 63) << 5 | (rd & 30)
                next_pc = pc + sext(off, 13) & M32
        elif op == 0x37:                                                 # lui
            x[rd] = inst & 0xFFFFF000
        elif op == 0x17:                                                 # auipc
            x[rd] = pc + (inst & 0xFFFFF000) & M32
        elif op == 0x6F:                                                 # jal
            off = (inst >> 31) << 20 | (inst >> 12 & 0xFF) << 12 | (inst >> 20 & 1) << 11 | (inst >> 21 & 0x3FF) << 1
            x[rd], next_pc = next_pc, pc + sext(off, 21) & M32
        elif op == 0x67 and f3 == 0:                                     # jalr
            x[rd], next_pc = next_pc, a + imm_i & M32 & ~1
        elif op == 0x0F:                                                 # fence: nothing to do
            pass
        elif op == 0x73:
            next_pc = self.system(inst, rd, f3, rs1, a, next_pc)
        else:
            raise Trap(2, inst)                                          # illegal instruction
        if next_pc & 3:
            raise Trap(0, next_pc)
        return next_pc

    @staticmethod
    def alu(f3, alt, a, b):
        if f3 == 0: return (a - b if alt else a + b) & M32
        if f3 == 1: return a << (b & 31) & M32
        if f3 == 2: return int(signed(a) < signed(b))
        if f3 == 3: return int(a < b)
        if f3 == 4: return a ^ b
        if f3 == 5: return (signed(a) >> (b & 31)) & M32 if alt else a >> (b & 31)
        if f3 == 6: return a | b
        return a & b

    def system(self, inst, rd, f3, rs1, a, next_pc):
        number = inst >> 20
        if inst == 0x00000073:                                           # ecall
            raise Trap(8 if self.mode == USER else 11)
        if inst == 0x00100073:                                           # ebreak
            raise Trap(3, self.pc)
        if self.mode != MACHINE:
            raise Trap(2, inst)                                          # the rest is privileged
        if inst == 0x30200073:
            return self.leave_trap()
        if inst == 0x10500073:                                           # wfi: skip to the alarm
            if self.mtimecmp < 1 << 63:
                self.mtime = max(self.mtime, self.mtimecmp)
            return next_pc
        if f3 & 3 == 0 or number not in self.csr:
            raise Trap(2, inst)
        operand = rs1 if f3 & 4 else a                                   # csrrwi and friends
        old = self.csr[number]
        if f3 & 3 == 1:
            self.csr[number] = operand
        elif rs1:
            self.csr[number] = old | operand if f3 & 3 == 2 else old & ~operand
        self.x[rd] = old
        return next_pc


def run_program(source, **kw):
    """Assemble and run bare-metal source; returns the finished machine."""
    from asm import assemble
    image, _ = assemble(source)
    m = Thimble()
    m.load_image(image)
    m.run(**kw)
    return m
