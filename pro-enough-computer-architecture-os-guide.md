# The "Pro Enough" Guide to Computer Architecture & Operating Systems

**By Sam Posten, ProEnough LLC** · [proenough.com](https://proenough.com) · Edition 1.0 (December 2026) · Free under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

Welcome! You press a key and a letter appears. Between those two moments, a few billion switches flipped in the right order, an operating system was interrupted and politely resumed, and several programs that each believe they own the machine took turns without noticing. Most people who write software never look at any of that. Then one day a loop runs seventy times slower than its twin, or a program prints a different answer on Tuesdays, and there's nothing underneath to stand on.

This guide builds the floor. It goes from a single switch, to a processor, to the tricks that make processors fast, to the operating system that shares one processor among hundreds of programs. The two halves are usually taught as separate courses. They make far more sense together, because the hardware has features that exist only for the operating system, and the operating system is shaped by what the hardware makes cheap.

You don't need to be a chip designer or a kernel developer. You need to be **Pro Enough**: able to read a little machine code, guess why something is slow and check the guess, explain what a crash message means, and tell a bug in your program from a surprise in the machine.

The guide has five parts. **Part 1** goes from transistors to a working processor. **Part 2** covers what makes modern processors fast, and the trouble that causes. **Part 3** is the operating system: traps, virtual memory, scheduling, locks and files. **Part 4** is the hands-on project, **"Build Thimble and Bobbin"**: you'll write a small RISC-V computer in Python, an assembler for it, and a preemptive kernel that runs three programs on it (one of them hostile), then measure the same effects on a real machine. **Part 5** compares Linux, macOS and Windows, covers security boundaries and profiling, and ends with a playbook for things that crash, hang or crawl.

**Prerequisites:** you can read simple Python. A little C helps in Parts 2 and 3 (*The "Pro Enough" Guide to C*). Binary and hex are used everywhere; *The "Pro Enough" Guide to Discrete Math* teaches them in its Section 12.

**What was tested:** every Python and C listing here was run on an Apple M5 Max Mac with macOS 27, and output shown is real output. Commands for Linux and Windows were checked against their documentation but not run for this edition, and the text says so where it matters.

*Last updated: December 2026. The principles here are decades old and stable. Kernel versions, chip features and security mitigations are not, so check those against current documentation.*

---

## Part 1: From a Switch to a Computer

<style>p:has(> img:only-child) { break-after: avoid; } .mermaid-figure:has(+ p > em:first-child) { break-after: avoid; }</style>

### 1. Why Look Under the Floor? (And the 90-Second History Lesson)

#### What You Get for Your Trouble

Everything you write eventually becomes a list of tiny steps, carried out by a machine with opinions. It likes some orders of work and hates others. Three things change once you know the machine:

- **Slow stops being mysterious.** Two loops can do identical arithmetic and differ by a factor of ten or more. In Section 36 you'll measure exactly that, on real hardware, and know why.
- **Crashes start to talk.** "Segmentation fault," "bus error," "illegal instruction" and "deadlock" are precise statements from the hardware or the kernel. They're useful once you know who is speaking.
- **Every other subject gets easier.** Compilers, databases, security, games, embedded devices and AI all rest on caches, virtual memory, threads and system calls.

#### The 90-Second Origin Story

1. **1940s: machines that follow stored instructions.** Early electronic computers such as ENIAC were set up for each job with cables and switches. In June 1948 a small experimental machine in Manchester, England, nicknamed the Baby, ran a program held in its own electronic memory. Instructions became data, and that's still the whole trick.
2. **1947–1959: the switch shrinks.** Bell Labs demonstrated the transistor in 1947. A decade or so later came the integrated circuit: many transistors made together on one piece of silicon.
3. **1962: memory becomes an illusion.** The Atlas computer, also at Manchester, moved data between a small fast store and a big slow one automatically. Programs saw one large memory. That idea is now called **virtual memory**.
4. **1964: the contract.** IBM announced System/360, a family of machines, small to large, that all ran the same instructions. Hardware and software could now change separately.
5. **1960s–1970s: sharing.** Time-sharing systems let many people use one machine at once. A small team at Bell Labs distilled the ideas into **Unix**, starting in 1969.
6. **1971 onward: the processor on a chip.** Intel's 4004 put a whole processor on one chip. In the early 1980s, projects at Berkeley and Stanford argued for simple instructions that run quickly, under the name **RISC** (reduced instruction set computer).
7. **Mid-2000s: the free lunch ends.** Clock speeds stopped climbing, mainly because of heat. Chips started to get more **cores** instead, and parallel programming became everyone's problem.
8. **2010 onward: an open contract.** Berkeley researchers began **RISC-V**, an instruction set anyone may implement without a license fee. In December 2026, RISC-V International announced that its base specifications had been approved as an ISO/IEC standard. You'll build one of these machines in Part 4.

Watch for the pattern as you read: **one layer makes a promise, and the layer below cheats furiously to keep it.** Processors promise to run your instructions in order, and don't. Memory promises to be one big flat array, and isn't. The operating system promises your program has the machine to itself, and it never does. Performance and bugs both live where the cheating shows.

> **Try It Yourself (3 mins):** Meet your machine. Write down the processor name, core count, and memory size. On a Mac, run `sysctl -n machdep.cpu.brand_string hw.ncpu hw.memsize hw.pagesize hw.cachelinesize`. On Linux, run `lscpu` and `getconf PAGESIZE`. On Windows, open Task Manager's Performance tab. Keep the page size and cache line size handy: you'll use both.

### 2. The Whole Stack on One Page (And Setting Up Your Lab)

It's easy to get lost between "electron" and "app," so here's the map. Each layer uses only the one below it and hides the details from the one above.

```mermaid
flowchart TD
    A["Your program"] --> B["Libraries and language runtime"]
    B -->|"system calls"| C["Operating system kernel"]
    C --> D["Instruction set: the contract"]
    B --> D
    D --> E["Microarchitecture: pipelines, caches, predictors"]
    E --> F["Logic: adders, registers, multiplexers"]
    F --> G["Gates and transistors"]
```

*Figure 1. The layers of a computer. Most of your program's instructions go straight to the processor. Only requests such as "open this file" pass through the kernel.*

Two terms will come up constantly:

- **Architecture**, or **instruction set architecture (ISA)**, is the contract: which instructions exist and what each must do. x86-64, Arm64 and RISC-V are ISAs.
- **Microarchitecture** is how one particular chip keeps the contract. Two chips can run identical programs with completely different insides.

#### Numbers That Shape Everything

The single most useful table in this guide is about *distance*. These are rough figures for current desktop-class machines. Yours will differ, but the ratios hold up well.

| Where the data is | Rough time | If one cycle were one second |
| :--- | :--- | :--- |
| Register | within a cycle | right now |
| L1 cache | about 1 ns | a few seconds |
| L2 cache | about 5 ns | under half a minute |
| Main memory (DRAM) | about 100 ns | several minutes |
| Fast SSD | tens of microseconds | about two days |
| Hard disk | several milliseconds | most of a year |
| Another continent, over the network | about 100 ms | over a decade |

(The third column assumes 4 billion cycles per second.) Processors are absurdly fast and everything else is far away. Caches, prefetching, out-of-order execution, threads and asynchronous I/O are all ways to avoid standing around while something travels.

#### Your Lab

You need two things, and probably have both:

- **Python 3.9 or newer.** Everything in `code/thimble` and `code/sims` uses only the standard library.
- **A C compiler.** On a Mac, run `xcode-select --install`. On Debian or Ubuntu, `sudo apt install build-essential`. On Windows, the simplest route is WSL, which gives you a real Linux kernel.

Get the code from this guide's repository and check that the machine you'll build in Part 4 is alive:

```bash
cd code/thimble
python3 run.py programs/hello.s
```

```text
Hello from Thimble!
[111 instructions]
```

One website is worth a bookmark: **Compiler Explorer** ([godbolt.org](https://godbolt.org)) shows the machine code for your C, C++ or Rust beside the source, for dozens of processors.

> [!TIP]
> **Reading a textbook alongside?** This guide is the tour, and the classics are the encyclopedia. Pair Parts 1 and 2 with Patterson and Hennessy's *Computer Organization and Design, RISC-V Edition*, and Part 3 with the free *Operating Systems: Three Easy Pieces*. Appendix C has a chapter-by-chapter pairing.

> **Try It Yourself (4 mins):** (a) A core runs at 4 GHz. How long is one cycle? (b) A load goes to main memory and takes 100 ns. How many cycles is that, and how many instructions could a core that finishes 4 per cycle have completed in the meantime?

### 3. Switches, Gates and an Adder

A **transistor** in a digital chip is a switch with no moving parts. A voltage on its **gate** terminal decides whether current can flow between the other two. (*The "Pro Enough" Guide to Electronics Fundamentals* shows them as real parts on a breadboard.) Chips use two complementary kinds:

- An **NMOS** transistor turns on when its gate is high. It's good at pulling a wire down to 0.
- A **PMOS** transistor turns on when its gate is low. It's good at pulling a wire up to 1.

Put them together and you have **CMOS**, the style behind nearly every modern chip. Here's a two-input **NAND** gate. The output is 0 only when both inputs are 1.

![A NAND gate made of four transistors. Two PMOS switches side by side connect the output to the supply. Two NMOS switches in a chain connect the output to ground.](figures/nand.svg)

*Figure 2. A CMOS NAND gate. If either input is 0, one of the upper switches is on and the output is pulled to 1. Only when both inputs are 1 does the lower chain conduct and pull the output to 0.*

Look for the clever part: in every case, exactly one path is on. There's never a direct route from supply to ground once things settle, so an idle gate uses very little power. Most of the energy goes into *changing* state, which is why power rises with clock speed, and why chips turn off the clock to parts they aren't using.

#### One Gate Is Enough

You can build every other gate out of NANDs, and then everything else out of those. *The "Pro Enough" Guide to Discrete Math*, Section 11, covers the algebra. Here we'll just do it. This is from `code/sims/gates.py`:

```python
def NAND(a, b): return 1 - (a & b)
def NOT(a):     return NAND(a, a)
def AND(a, b):  return NOT(NAND(a, b))
def OR(a, b):   return NAND(NOT(a), NOT(b))
def XOR(a, b):
    n = NAND(a, b)
    return NAND(NAND(a, n), NAND(b, n))
def MUX(sel, a, b):                      # sel = 0 picks a, sel = 1 picks b
    return OR(AND(NOT(sel), a), AND(sel, b))
```

The last one, the **multiplexer** or **mux**, is the unsung hero of processor design. It chooses between two inputs. Hardware can't skip work the way an `if` statement does. It computes *both* answers, then a mux picks one. When you read a processor diagram, the muxes are where the decisions are.

#### An Adder, Then an ALU

A **full adder** adds two bits and an incoming carry, and produces a sum bit and an outgoing carry. Chain eight of them and you can add bytes. Subtraction comes almost free, because in two's complement $x - y = x + \overline{y} + 1$: flip the bits of $y$, and set the first carry to 1.

Add a couple of logic operations and a mux to choose the result, and you have an **arithmetic logic unit (ALU)**, the calculator at the heart of every processor. Here's the inner loop of ours:

```python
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
```

It's small enough to test on *every* possible input, so the script does:

```text
ALU: all 262,144 cases correct
200 + 100 = (44, 0, 1)   7 - 7 = (0, 1, 1)
```

$200 + 100$ doesn't fit in eight bits, so the result is 44 with a carry out of 1. The middle value is the **zero flag**. $7 - 7$ sets it, and that's how a processor tests whether two numbers are equal: subtract and look.

#### Speed Is Distance

Signals take time to pass through gates. In the chain above, the last bit has to wait for a carry to ripple through all the earlier ones. A 64-bit version would wait for 64 steps. Real chips use **carry-lookahead** and related tricks that work out the carries in a tree, so the delay grows with the logarithm of the width instead. The slowest path through any block of logic is its **critical path**, and it sets how fast the clock can tick. Remember that phrase. It's the reason for pipelining in Section 9.

> **Try It Yourself (8 mins):** (a) How many NANDs does `XOR` above use, and how many transistors is that at four per NAND? (b) Using only the functions above, write `majority(a, b, c)`, which is 1 when at least two inputs are 1, and check all eight cases. Where have you just seen that function? (c) What are the result and carry for `alu(5, 9, 1)`? Work it out first, then run it.

### 4. Circuits That Remember

Everything in Section 3 forgets instantly. Change the inputs and the outputs follow. A computer also needs to *hold* a value, and the trick is a loop: feed a gate's output back into its own input, so the circuit keeps itself in place.

A **latch** does that with four NAND gates. It has a data input and an **enable** input. While enable is 1, the output follows the data. When enable drops to 0, the loop closes and the last value stays put.

```python
class DLatch:
    """Four NAND gates in a loop. While enable is 1, q follows d; at 0 it holds."""
    def __init__(self): self.q, self.nq = 0, 1
    def update(self, d, enable):
        s, r = NAND(d, enable), NAND(NOT(d), enable)
        for _ in range(3):               # let the feedback loop settle
            self.q, self.nq = NAND(s, self.nq), NAND(r, self.q)
        return self.q
```

Latches have an awkward habit: while they're open, a change at the input runs straight through. If the output feeds back through some logic to the input, the value could race around the loop several times. The cure is an airlock. Put two latches in a row, and open them on opposite halves of the clock:

```python
class FlipFlop:
    """Two latches back to back: q changes only when the clock goes from 0 to 1."""
    def __init__(self): self.first, self.second = DLatch(), DLatch()
    def update(self, d, clock):
        return self.second.update(self.first.update(d, NOT(clock)), clock)
```

```text
clock data -> q
  0    1      0
  1    1      1
  1    0      1
  0    0      1
  1    0      0
```

Read down the last column. The data input changes on the third row while the clock is already high, and the output ignores it. It takes the new value only when the clock next rises, on the last row. That's a **flip-flop**: it samples its input at the clock's rising edge and holds steady the rest of the time.

#### The Heartbeat

Now the whole design style falls into place. A **register** is a row of flip-flops, 32 or 64 of them, sharing a clock. Between registers sit clouds of logic. On each tick:

1. Registers present their values.
2. Signals ripple through the logic.
3. Everything settles.
4. The next tick captures the results.

The clock must be slow enough for the longest path to settle. At 4 GHz, that's 0.25 nanoseconds, and light itself covers only about 7.5 cm in that time.

#### The Register File, and Two Kinds of RAM

A **register file** is a small stack of registers with addresses. A typical simple processor can read two and write one per cycle, because `add` needs two inputs and one output. Reading is a big mux, and writing uses a **decoder** that turns a register number into one enable line.

Bigger memories can't afford full flip-flops, so they use denser cells:

| Kind | One bit is | Speed | Used for |
| :--- | :--- | :--- | :--- |
| Flip-flop | roughly 20 or more transistors | fastest | registers, pipeline stages |
| **SRAM** (static RAM) | typically 6 transistors in a loop | fast | caches |
| **DRAM** (dynamic RAM) | 1 transistor and 1 tiny capacitor | slower | main memory |

DRAM is cheap because each bit is a speck of charge. The charge leaks, so every row has to be read and rewritten many times per second. That's **refresh**, and Section 17 has more.

> [!NOTE]
> **Setup and hold.** A flip-flop needs its input steady for a moment before and after the clock edge. Break that rule, for example with a signal from a button or from a chip on another clock, and the output can hover between 0 and 1 for a while. That's **metastability**. Designers pass such signals through two flip-flops in a row to make trouble extremely unlikely.

> **Try It Yourself (6 mins):** (a) Add a row to the end of the flip-flop test with clock 0 and data 1, then one with clock 1 and data 1. Predict `q` for both, then run it. (b) Using `MUX`, `alu` and a list of eight `FlipFlop` objects, build a counter that adds 1 on every rising clock edge. Test that after 300 ticks it reads 44. Why 44?

### 5. The Instruction Set: A Contract

A processor understands a short list of very small orders: add these two registers, load four bytes from this address, jump there if this register is zero. The list is the ISA, and it's a contract with two sides. Compilers promise to emit only what's on it. Chips promise that each entry does exactly what the book says, for decades.

This guide uses **RV32I**, the 32-bit base of RISC-V. It has 40 instructions, and you could memorize it over lunch. Real RISC-V chips that run Linux use the 64-bit version with many standard extensions. The **RVA23** profile, ratified in October 2024, lists the set that software for application-class chips can count on.

#### What the Programmer Sees

- **32 registers**, `x0` to `x31`, each 32 bits wide. `x0` is always zero, which is surprisingly handy.
- **A program counter**, `pc`: the address of the current instruction.
- **Memory**: a big array of bytes. Only loads and stores touch it. Arithmetic works on registers. That's called a **load-store architecture**.

Registers also have friendlier names that describe an agreement between programmers, the **calling convention**:

| Name | Register | Job | Who must preserve it? |
| :--- | :--- | :--- | :--- |
| `zero` | `x0` | Always 0 | nobody |
| `ra` | `x1` | Return address | caller |
| `sp` | `x2` | Stack pointer | callee |
| `t0`–`t6` | `x5`–`x7`, `x28`–`x31` | Temporaries | caller |
| `s0`–`s11` | `x8`–`x9`, `x18`–`x27` | Saved values | callee |
| `a0`–`a7` | `x10`–`x17` | Arguments; results in `a0`, `a1` | caller |

"Callee preserves" means a function that wants to use `s0` must put the old value back before it returns. The hardware doesn't care. It's manners, and without it no two compilers' code could work together. *The "Pro Enough" Guide to Reverse Engineering* goes through the same idea on x86-64 and Arm64.

#### The Whole Language, Nearly

| Kind | Examples | Meaning |
| :--- | :--- | :--- |
| Arithmetic and logic | `add a0, a1, a2` | `a0 = a1 + a2`; also `sub`, `and`, `or`, `xor`, shifts, compares |
| With a constant | `addi a0, a0, -1` | constant from −2048 to 2047 |
| Load and store | `lw t0, 8(sp)` / `sw t0, 8(sp)` | 4 bytes at address `sp + 8`; also halves and bytes |
| Branch | `beq a0, a1, label` | jump if equal; also `bne`, `blt`, `bge` and unsigned forms |
| Jump | `jal ra, label` / `jalr` | jump and remember where you were |
| Big constants | `lui a0, 0x80000` | put 20 bits in the top of a register |
| Ask for help | `ecall` | trap into the operating system |

Here's a loop that adds the numbers from 1 to 10:

```asm
    li   a0, 0              # total
    li   t0, 10             # counter
loop:
    add  a0, a0, t0
    addi t0, t0, -1
    bnez t0, loop           # back to loop while t0 is not zero
```

`li` and `bnez` are **pseudo-instructions**: conveniences that the assembler turns into real ones (`addi t0, x0, 10` and `bne t0, x0, loop`). There's no `mv`, no `not` and no `ret` in the hardware either. They're all `addi`, `xori` and `jalr` in costume.

#### Three Contracts Compared

Take a one-line C function, `int add_to(int *p, int v) { return *p += v; }`. This is what LLVM's compilers made of it at `-O2`:

```text
RISC-V (64-bit)           Arm64                     x86-64
lw   a2, 0(a0)            ldr  w9, [x0]             mov  eax, esi
addw a1, a2, a1           mov  x8, x0               add  eax, dword ptr [rdi]
sw   a1, 0(a0)            add  w0, w9, w1           mov  dword ptr [rdi], eax
mv   a0, a1               str  w0, [x8]             ret
ret                       ret
20 bytes                  20 bytes                  7 bytes
```

| | RISC-V | Arm64 | x86-64 |
| :--- | :--- | :--- | :--- |
| Instruction length | 4 bytes, or 2 with the compressed extension | 4 bytes | 1 to 15 bytes |
| General registers | 31 plus zero | 31 plus zero | 16 |
| Can arithmetic read memory? | No | No | Yes |
| Compare and branch | One instruction | Usually sets flags, then branches | Sets flags, then branches |
| Who controls it | An open standard | Arm, licensed | Intel and AMD |

With RISC-V's compressed instructions turned on, the same function shrank to 10 bytes. On x86-64, Intel's **APX** extension doubles the registers to 32, but only on chips that support it.

So which is best? Less depends on this than the internet suggests. Current chips of all three kinds break instructions into internal steps and run them out of order. The ISA matters most for licensing, software compatibility, and the difficulty of the **decoder**: finding where each instruction starts is trivial at a fixed 4 bytes and hard work when they can be anywhere from 1 to 15.

> **Try It Yourself (6 mins):** (a) In the loop above, how many instructions run in total, counting each `li` as one? (b) Write a loop that computes $2^{10}$ using only `li`, `add`, `addi` and `bnez`. (c) Paste `add_to` into Compiler Explorer, choose a RISC-V compiler, and compare `-O0` with `-O2`. Where do the extra loads and stores at `-O0` come from?

### 6. Machine Code by Hand

Assembly is for people. The processor sees only 32-bit numbers, and turning one into the other by hand, once, removes a lot of mystery. You'll also need it for the assembler in Part 4.

Every RV32I instruction is 32 bits, split into fields. There are six layouts:

![The six RISC-V instruction formats drawn as rows of labeled boxes. The register fields rd, rs1 and rs2 sit in the same bit positions in every format that has them.](figures/formats.svg)

*Figure 3. The six RV32I formats. Shaded fields are register numbers. They never move, so the hardware can start reading registers before it knows which instruction it has.*

The fields are:

- **opcode** (7 bits): the broad kind of instruction.
- **rd**, **rs1**, **rs2** (5 bits each): destination and source registers. Five bits, because there are 32 of them.
- **funct3** and **funct7**: which member of the family.
- **imm**: a constant built into the instruction, called an **immediate**.

#### Encoding `addi t0, t1, -3`

It's an I-type instruction. Fill in the boxes:

| Field | Value | Bits |
| :--- | :--- | :--- |
| imm[11:0] | −3 in 12-bit two's complement | `1111 1111 1101` |
| rs1 | `t1` = `x6` | `00110` |
| funct3 | `addi` is 0 | `000` |
| rd | `t0` = `x5` | `00101` |
| opcode | register-with-immediate | `0010011` |

String them together and regroup in fours:

```text
1111 1111 1101 0011 0000 0010 1001 0011
  f    f    d    3    0    2    9    3
```

So the instruction is `0xffd30293`. Check it with our assembler:

```bash
echo "addi t0, t1, -3" > /tmp/one.s && python3 asm.py /tmp/one.s
```

```text
80000000: ffd30293  addi t0, t1, -3
```

#### Going Backward

You find `0x00c12503` in memory. In binary that's `000000001100 00010 010 01010 0000011`. The opcode `0000011` means a load. funct3 is 2, so it loads a word: `lw`. rd is 10, which is `a0`. rs1 is 2, which is `sp`. The immediate is 12. So: `lw a0, 12(sp)`. You've just done by hand what a disassembler does.

#### Two Design Choices Worth Noticing

**The immediates look scrambled.** A branch stores its offset as bits 12, 10–5, 4–1 and 11, in that order. It looks like a prank. But it keeps as many bits as possible in the same place as in the store format, so the hardware needs fewer muxes. The assembler suffers once so that every chip can be a little smaller. Bit 0 isn't stored at all, because instruction addresses are always even.

**Constants are small.** A 12-bit immediate reaches from −2048 to 2047. To build a full 32-bit constant you need two instructions: `lui` for the top 20 bits, and `addi` for the bottom 12. And there's a catch. `addi` sign-extends, so if bit 11 of the constant is 1, it *subtracts*. The fix is to add one to the upper part. To load `0x12345FFF`, use `lui` with `0x12346`, then `addi` with −1. Every RISC-V assembler does this for you, including ours.

#### Bytes in Order

`0xffd30293` is stored in memory as the bytes `93 02 d3 ff`, lowest byte first. That's **little-endian** order, used by RISC-V, x86-64 and, in practice, Arm64. Network protocols send the highest byte first (**big-endian**), which is why networking code is full of functions with names like `htons`.

> **Try It Yourself (8 mins):** (a) Encode `add a0, a1, a2` by hand. It's R-type, with opcode `0110011` and both funct fields 0. (b) Decode `0x40548433`. (c) What two instructions load `0xDEADBEEF` into `a0`? Check all three with `asm.py`.

### 7. Datapath and Control: A CPU You Can Draw

You now have every part: an ALU, a register file, memory and muxes. A processor is those parts plus wires. Here's the simplest complete one, which does an entire instruction in one long clock cycle.

![A single-cycle processor. The program counter feeds instruction memory, which feeds the register file and the immediate builder. A mux picks the ALU's second input. The ALU result goes to data memory or back to the registers through another mux. A control block sends dashed lines to every mux and write enable.](figures/datapath.svg)

*Figure 4. A single-cycle RV32I processor, simplified. Solid lines carry data. Dashed lines are control signals, all worked out from the opcode and funct fields.*

#### Follow One Instruction

Take `lw a0, 12(sp)`:

1. **Fetch.** The program counter's address goes to instruction memory, and out comes `0x00c12503`.
2. **Decode.** Bits 15–19 select `sp` in the register file. The immediate builder extracts 12 and extends it to 32 bits.
3. **Execute.** The mux before the ALU picks the immediate instead of a second register. The ALU adds: `sp + 12`.
4. **Memory.** The sum is an address. Data memory returns the word there.
5. **Write back.** The last mux picks the memory output instead of the ALU result, and it goes into `a0`.

At the next tick, `a0` and the program counter update together, and it starts again. Those five steps show up in nearly every processor ever built. Learn the names.

#### Control Is Just a Table

What makes the same wires do an `add` one moment and a branch the next? A handful of control signals. The control unit is a lookup from opcode to settings:

| Instruction | ALU second input | Write register? | Register gets | Write memory? | Next pc |
| :--- | :--- | :---: | :--- | :---: | :--- |
| `add` | register | yes | ALU result | no | pc + 4 |
| `addi` | immediate | yes | ALU result | no | pc + 4 |
| `lw` | immediate | yes | memory | no | pc + 4 |
| `sw` | immediate | no | – | yes | pc + 4 |
| `beq` | register | no | – | no | target if equal |
| `jal` | – | yes | pc + 4 | no | target |

Everything runs all the time. During an `add`, the immediate builder still produces a number and nobody uses it. Hardware doesn't *decide what to do*; it does everything and decides *what to keep*.

#### Software Version

The emulator you'll build in Part 4 is this picture turned into code. An excerpt from `code/thimble/cpu.py`, for register-register instructions, loads and `jal`'s cousin `lui`:

```python
        if op == 0x33 and (f7 == 0 or f7 == 0x20 and f3 in (0, 5)):      # register-register
            x[rd] = self.alu(f3, f7 == 0x20, a, b)
        elif op == 0x03 and f3 in (0, 1, 2, 4, 5):                       # loads
            value = self.read(a + imm_i & M32, 1 << (f3 & 3))
            x[rd] = value if f3 & 4 else sext(value, 8 << f3) & M32
        elif op == 0x37:                                                 # lui
            x[rd] = inst & 0xFFFFF000
```

The software takes one path through the `if`. The hardware takes all of them and uses a mux.

#### What's Wrong With It?

It works, but it's slow. The clock has to be long enough for the longest instruction, which is the load: instruction memory, then registers, then the ALU, then data memory, then registers again. A humble `add` skips the data memory and then sits idle waiting for the tick. Worse, at any instant only one of the five stages is doing anything useful. That's an expensive factory with one worker walking from station to station. Part 2 hires the rest of the crew.

> **Try It Yourself (6 mins):** Suppose instruction memory takes 200 ps, register reads 100, the ALU 150, data memory 200 and register writes 50. (a) How long does each of `add`, `lw`, `sw` and `beq` need? (b) What's the shortest clock period for the single-cycle design, and its frequency? (c) Which control signals would you set for `lui`, and what's missing from Figure 4 to support it?

## Part 2: Making It Fast

### 8. How Fast Is Fast? The One Equation

Before speeding anything up, agree on what "fast" means. There's one equation for how long a program takes, and it's so central that architects call it the **iron law**:

$$ \text{time} = \text{instructions} \times \frac{\text{cycles}}{\text{instruction}} \times \frac{\text{seconds}}{\text{cycle}} $$

Every performance trick ever invented attacks one of those three terms, usually at some cost to another:

| Term | Who controls it | How it's improved |
| :--- | :--- | :--- |
| Instructions | Your algorithm, the compiler, the ISA | Do less work; vector instructions do several operations each |
| Cycles per instruction (**CPI**) | The microarchitecture, and how well your code suits it | Pipelines, caches, prediction, running several at once |
| Seconds per cycle | Circuit design and manufacturing | Shorter critical paths, better transistors, more power |

People often flip CPI over and quote **IPC**, instructions per cycle. Higher is better. A modern big core can finish several instructions per cycle on friendly code, and far less than one on code that keeps waiting for memory. When someone asks why a program is slow, IPC is the first number to look at (Section 39 shows how).

#### Clock Speed Alone Tells You Nothing

A worked example, with invented numbers. Chip A runs at 5 GHz with a CPI of 1.0 on your program. Chip B runs at 4 GHz with a CPI of 0.6. For a billion instructions:

$$ t_A = \frac{10^9 \times 1.0}{5 \times 10^9} = 0.20\ \text{s} \qquad t_B = \frac{10^9 \times 0.6}{4 \times 10^9} = 0.15\ \text{s} $$

The "slower" chip wins by a third. That's why gigahertz comparisons between different designs mean so little.

#### Amdahl's Law: Know What's Worth Fixing

If a part of a program takes a fraction $p$ of the time and you make that part $s$ times faster, the overall speedup is

$$ S = \frac{1}{(1 - p) + p/s} $$

Say file parsing takes 20% of the run. Make it 10 times faster and the total improves by $1/(0.8 + 0.02) \approx 1.22$. Make it infinitely fast and you only reach 1.25. The law also covers adding cores: if 10% of the work can't be split up, a thousand cores can't get you past 10 times faster. **Measure first, then fix the big thing.** It sounds obvious, and it's ignored daily.

#### The Power Wall

For decades, shrinking transistors also let their voltage drop, so each generation ran faster at about the same heat. In the mid-2000s the voltage stopped falling. The energy to flip a switch goes roughly with the square of the voltage, and power is that energy times how often you do it. Pushing the clock higher now means more heat than a chip can shed. So designers spent their growing supply of transistors on other things: more cores, bigger caches, cleverer prediction, and special-purpose units for graphics, video and AI. That's why the rest of this part exists.

> **Try It Yourself (5 mins):** (a) A program executes 6 billion instructions with a CPI of 0.5 at 3 GHz. How long does it take? (b) A new compiler removes 20% of the instructions, but the remaining ones are heavier, so the CPI rises to 0.6. Better or worse? (c) You can make 60% of a job 3 times faster, or 25% of it 100 times faster. Which wins?

### 9. Pipelining: The Laundry Trick

You have four loads of laundry, and a washer, a dryer and a folding table. Nobody waits for the first load to be folded before starting the second wash. As soon as the washer is free, the next load goes in. Each load takes just as long from start to finish, but finished loads come out much more often.

That's a **pipeline**. Cut the processor from Section 7 at its five stages, put a register at each cut, and let five instructions be in progress at once:

| Stage | Name | Job |
| :--- | :--- | :--- |
| IF | Instruction fetch | Read the instruction at `pc` |
| ID | Decode | Read registers, build the immediate |
| EX | Execute | ALU work, address calculation, branch decision |
| MEM | Memory | Load or store |
| WB | Write back | Put the result in the register file |

The clock now only has to be long enough for the slowest *stage*. With the times from Section 7's exercise, that drops from 700 ps to 200 ps, plus a little for the new registers. Each instruction takes five short cycles, but one *finishes* every cycle, so CPI can approach 1 at 3.5 times the clock rate.

It's not five times faster for two reasons. The stages aren't equal, and the registers cost time too. The third reason is more interesting: instructions depend on each other.

#### Hazards

A **hazard** is a situation where the next instruction can't safely proceed on schedule. There are three kinds:

- **Structural:** two instructions want the same hardware at once. Mostly solved by having enough of it, such as separate instruction and data caches.
- **Data:** an instruction needs a result that isn't ready.
- **Control:** a branch hasn't decided yet, so what should be fetched next?

![A pipeline diagram with instructions as rows and clock cycles as columns. A load is followed by an add that needs its value, so the add waits one cycle. An arrow shows the loaded value being forwarded from the end of the memory stage to the start of execute.](figures/pipeline.svg)

*Figure 5. Four instructions in a five-stage pipeline. The `add` needs the value `lw` is still fetching, so it waits one cycle (hatched). Then the value is forwarded straight to the ALU without waiting for write back.*

#### Forwarding: Don't Wait for the Paperwork

Look at `add t0, t1, t2` followed by `sub t3, t0, t4`. The sum exists at the end of the `add`'s EX stage. But it doesn't reach the register file until WB, two cycles later. Waiting for it would be silly. **Forwarding** (or bypassing) adds wires that carry a fresh result straight back to the ALU's input, with a mux to choose it.

It fixes nearly everything except one case. A load's value doesn't exist until the end of MEM. If the very next instruction needs it, no wire can send data back in time, so the pipeline has to **stall** for a cycle: a bubble moves through where an instruction should have been. This is the **load-use hazard**.

`code/thimble/timing.py` runs real programs on Thimble and counts these penalties. Here's a loop that adds up 200 numbers:

```asm
loop:
    lw   t0, 0(s0)
    add  s2, s2, t0             # uses the loaded value at once: one stall
    addi s0, s0, 4
    addi s1, s1, -1
    bnez s1, loop
```

```text
Data hazards (sum of 200 numbers)
  no forwarding  1009 instructions    808 stalls  2219 cycles  CPI 2.20
  forwarding     1009 instructions    200 stalls  1611 cycles  CPI 1.60
  reordered      1009 instructions      0 stalls  1411 cycles  CPI 1.40
```

Without forwarding there are four stalls per trip around the loop. Forwarding leaves only the load-use one. The last line comes from moving `addi s0, s0, 4` between the load and the `add`. Same instructions, same answer, no stall. Compilers do this constantly. It's called **instruction scheduling**.

What's left in that 1.40? Branches. The loop's `bnez` jumps back 199 times, and this simple pipeline always guesses that it won't.

> [!NOTE]
> **Simplification.** This is the classic teaching pipeline. Real cores have more stages (commonly somewhere between 10 and 20) and many instructions at each. The hazards are the same three.

> **Try It Yourself (7 mins):** (a) Count the stalls, with forwarding: `lw a0, 0(s0)` / `lw a1, 4(s0)` / `add a2, a0, a1` / `sw a2, 8(s0)`. (b) Can you reorder those four to remove the stall? (c) What about `lw a0` / `add a0, a0, a3` / `lw a1` / `add a1, a1, a3`?

### 10. Branch Prediction: Guessing for a Living

About one instruction in five or six in typical code is a branch. In our pipeline the decision comes in the third stage, so by the time it's known, two more instructions have been fetched. In a modern core with a deep pipeline and several instructions per cycle, a hundred or more may be in flight. Stopping at each branch would throw away most of the machine.

So processors guess. If the guess is right, nothing was lost. If it's wrong, the work done since is thrown away, and fetching restarts at the correct place. That's a **misprediction**, and on current big cores it costs somewhere around 10 to 20 cycles.

#### From Dumb to Clever

- **Always guess "not taken."** No memory needed. Terrible for loops, which are taken nearly every time.
- **One bit per branch:** guess whatever it did last time. In a loop, it's wrong twice per visit: once at the exit, and once more on the first trip of the next visit, because the exit is what it remembers.
- **Two bits per branch:** a counter from 0 to 3. Guess "taken" at 2 or 3. One odd outcome isn't enough to change its mind, so a loop costs only one miss per visit.
- **Use history:** record the last several outcomes of *all* branches, mix that pattern with the branch's address, and look up a counter with the result. The predictor can now learn "taken, taken, taken, not taken" and get the exit right too. The simple version is **gshare**.

```python
class TwoBit:
    """A counter from 0 to 3 per branch: two wrong guesses in a row to change its mind."""
    def __init__(self, entries=64): self.count, self.n = [1] * entries, entries
    def guess(self, pc): return self.count[pc // 4 % self.n] >= 2
    def learn(self, pc, taken):
        i = pc // 4 % self.n
        self.count[i] = min(3, self.count[i] + 1) if taken else max(0, self.count[i] - 1)
```

On a loop of four inside a loop of a hundred:

```text
Branch predictors (nested loops)
  NotTaken  399 wrong of 500  accuracy 20.2%  CPI 1.73
  OneBit    202 wrong of 500  accuracy 59.6%  CPI 1.37
  TwoBit    103 wrong of 500  accuracy 79.4%  CPI 1.19
  GShare     12 wrong of 500  accuracy 97.6%  CPI 1.03
```

Real predictors go much further, combining several tables with different history lengths, and are right well over 95% of the time on most code. They also have to guess *where* a jump goes, not only whether it happens. A **branch target buffer (BTB)** remembers destinations, and a small **return stack** remembers where function calls came from.

#### Seeing It on Real Hardware

`code/c/branches.c` adds up the values of at least 128 in an array of random bytes. Then it sorts the array and does it again. The same values, the same number of additions, and the same instructions:

```text
@@BRANCHES@@
```

Shuffled, each branch is a coin flip and the predictor is wrong half the time. Sorted, it's a long run of "no" and then a long run of "yes."

> [!TIP]
> **Before you sort your data to please the predictor:** compilers often remove such branches on their own, using a conditional-select instruction or vector code. The test needed an empty `asm` statement to stop Clang from doing that. Unpredictable branches in a hot loop are worth fixing, but look at the machine code or a profiler first.

> **Try It Yourself (6 mins):** (a) A branch goes T, T, N, T, T, N, forever. After a long time, what accuracy do the one-bit and two-bit predictors reach? (b) A core has a CPI of 0.4 with perfect prediction. One instruction in five is a branch, 3% of branches are mispredicted, and each costs 15 cycles. What's the real CPI? (c) Add a pattern of your own to `timing.py` that defeats `GShare`.

### 11. Out of Order: Superscalar Machines

A pipeline tops out at one instruction per cycle. To beat that, fetch and start several at once. A core that can is **superscalar**, and the number is its **width**. Current high-end cores can decode around eight or more per cycle.

Width alone runs into dependencies quickly. Consider:

```asm
    lw   t0, 0(a0)      # A: misses the cache, takes 300 cycles
    addi t0, t0, 1      # B: needs A
    add  t1, a1, a2     # C: needs nothing above
    sub  t2, t1, a3     # D: needs C
```

C and D have no reason to wait for A. An **in-order** core stalls them anyway. An **out-of-order** core looks ahead, finds work whose inputs are ready, and does it.

#### The Kitchen

Think of a busy restaurant. Orders are taken in sequence. In the kitchen, cooks start whatever they can: the salad doesn't wait for the roast. But plates go out in the order that tables were promised. An out-of-order core has the same three phases:

1. **In order in:** fetch, predict, decode and rename.
2. **Out of order inside:** each instruction waits in a **scheduler** until its inputs arrive, then goes to a free execution unit.
3. **In order out:** results wait in a **reorder buffer** and become official, or **retire**, in program order.

The last phase makes the trick invisible. If instruction 50 causes a page fault, the processor can show the operating system a clean state in which 1 to 49 happened and nothing after did, whatever was really going on inside. That's a **precise exception**, and operating systems depend on it.

#### Register Renaming

Look at this:

```asm
    mul  t0, a0, a1     # writes t0
    sw   t0, 0(s0)
    add  t0, a2, a3     # reuses the NAME t0 for something unrelated
    sw   t0, 4(s0)
```

The `add` doesn't need anything from the `mul`. They only share a name, because the program ran out of register names or the compiler reused one. The hardware keeps a much larger pool of **physical registers**, often several hundred, and gives each new write a fresh one. **Register renaming** removes false dependencies and leaves only the real ones, where a value flows from producer to consumer.

#### What Limits You

With renaming, prediction and a window of hundreds of instructions, two things still hold a program back:

- **The dependency chain.** If each step needs the previous result, no width helps. A linked list is the classic case: you can't fetch the next node until this one arrives.
- **Cache misses.** At several instructions per cycle, a 300-cycle trip to DRAM is long enough to fill the reorder buffer. Then everything stops.

You can see the first limit in ordinary code. Adding a list of floating-point numbers into one variable forms one long chain. Adding into four variables and combining at the end makes four independent chains, and may run several times faster. Compilers won't do that to floating-point code without permission, because it changes the rounding.

#### More Than One Thread per Core

If one thread can't fill a wide core, let two share it. **Simultaneous multithreading (SMT)**, which Intel markets as Hyper-Threading, keeps two sets of registers and mixes both threads' instructions. The system shows twice as many processors, but they share the execution units and caches, so the gain is a modest fraction, never double. Many current designs, including Apple's, leave it out and add more cores instead.

> **Try It Yourself (5 mins):** Assume `lw` takes 4 cycles, everything else 1, unlimited width and perfect renaming. (a) What's the shortest time for A to D above? (b) Now for `lw t0` / `add t1, t0, t0` / `lw t2` / `add t3, t2, t2` / `add t4, t1, t3`, where the loads use unrelated addresses? (c) Which pairs in the renaming example are true dependencies?

### 12. Speculation and Its Shadow: Spectre

Prediction and out-of-order execution add up to **speculation**: doing work before knowing whether it's wanted. When a guess is wrong, the core discards the results. Registers and memory look as if nothing happened, and for decades everyone considered that good enough.

In January 2018, researchers published two families of attacks, **Meltdown** and **Spectre**, that showed it wasn't. The contract covers registers and memory. It says nothing about *timing*. Discarded work still leaves footprints, mainly in the cache. If a mistaken load pulled a line into the cache, that line stays there, and loading it later is measurably faster. Information leaks through the clock on the wall.

#### The Idea, in Outline

Here's the kind of code involved. It's perfectly correct:

```c
if (index < array_length)
    value = table[array[index] * 128];
```

Suppose the branch predictor has learned that `index` is usually in range. Now an attacker supplies a huge one. While the comparison is still waiting for `array_length` to arrive, the core speculates: it reads a byte beyond the array and uses it to choose which line of `table` to load. The check then fails, and the work is thrown away. But one line of `table` is now in the cache, and *which* line depends on the secret byte. Anyone who can time accesses to `table` can tell.

No rule was broken. The program checked its bounds. The processor kept its architectural promise. The gap is between the two.

- **Meltdown** let user programs on affected processors, mostly Intel's, speculatively read kernel memory. It was fixed by giving the kernel its own page tables, and then in newer hardware.
- **Spectre** is a class rather than one bug. Variant 1 is the bounds check above. Variant 2 trains the predictor for *indirect* jumps, so that a victim speculatively runs code the attacker picks.

Because the cause is the design itself, it keeps coming back. In September 2026, for example, researchers at VUSec and Scuola Superiore Sant'Anna published Branch Target Reuse, a variant 2 relative aimed at just-in-time compilers.

#### What It Means for You

- **Keep up with updates.** Defenses arrive as microcode, kernel patches and compiler changes. On Linux, `grep . /sys/devices/system/cpu/vulnerabilities/*` prints the status of each known issue.
- **Keep secrets out of shared address spaces.** Browsers now put different sites in different processes, partly for this reason.
- **Don't let running time depend on secrets.** Cryptographic code avoids secret-dependent branches and table lookups. That's called **constant-time** programming, and it's one more reason to use a well-reviewed library.
- **Expect a bill.** Mitigations cost some speed, mostly in code that enters the kernel often.

This guide stops at the concept. *The "Pro Enough" Cybersecurity Primer* has the wider picture of defending systems.

> [!IMPORTANT]
> A **side channel** is any leak through behavior instead of output: time, power, sound, cache contents. When you design something that handles secrets, ask what an observer could *measure*, as well as what they could read.

> **Try It Yourself (4 mins):** (a) Why doesn't clearing `value` after the failed check help? (b) This function compares a password guess with the real one and returns at the first different character. What does it leak, and how would you fix it? (c) If you have a Linux machine, run the `grep` above and find one entry that says "Not affected" and one that says "Mitigation."

### 13. Caches, Worked with Real Addresses

Main memory is about a hundred times slower than the core. A **cache** is a small, fast memory that keeps copies of what you used recently. It works because programs are creatures of habit:

- **Temporal locality:** if you used something, you'll probably use it again soon.
- **Spatial locality:** if you used something, you'll probably want its neighbors.

It's the books on your desk against the library across town. You keep out the ones you're using, and when you go to the library, you bring back the whole shelf.

#### Lines, Sets and Ways

Caches move data in fixed-size chunks called **lines**. 64 bytes is most common, and Apple's chips use 128. Load one byte and the whole line comes along.

Where can a line go? If anywhere, the hardware would have to search everywhere. If only one place, two popular lines might fight over it. Real caches compromise: the address picks a **set**, and the line may sit in any of that set's few **ways**. An 8-way cache is **8-way set-associative**.

So the hardware cuts each address into three pieces:

- **Offset:** which byte within the line.
- **Index:** which set to look in.
- **Tag:** everything else, stored next to the data to show which line is really there.

![An address split into tag, index and offset. The index selects one set of a two-way cache. Both stored tags are compared with the address's tag at once, and a match selects the data.](figures/cache.svg)

*Figure 6. Looking up `0x80001234` in a 1 KiB, two-way cache with 16-byte lines. Both ways of set 3 are checked at the same time.*

#### Do One by Hand

Our cache holds 1,024 bytes in 16-byte lines, with 2 ways. That makes $1024 / 16 = 64$ lines, in $64 / 2 = 32$ sets. The offset needs $\log_2 16 = 4$ bits, and the index $\log_2 32 = 5$ bits. The tag is the remaining 23.

Take `0x80001234`. The lowest hex digit is the offset: 4. The bits above it are `0x8000123`. The lowest five bits of that are `00011`, so the index is 3. What's left is the tag, `0x400009`.

Now follow five loads through an empty cache:

| Address | Tag | Set | Result | Why |
| :--- | :--- | :---: | :--- | :--- |
| `0x80001234` | `0x400009` | 3 | miss | First visit (**compulsory** miss) |
| `0x80001238` | `0x400009` | 3 | **hit** | Same line. Spatial locality at work |
| `0x80003230` | `0x400019` | 3 | miss | Different line, same set. Takes the second way |
| `0x80005234` | `0x400029` | 3 | miss | Set is full. Evicts the oldest, `0x400009` |
| `0x80001234` | `0x400009` | 3 | miss | It was just evicted (**conflict** miss) |

Four misses in five loads, with 61 of the 64 lines empty. That's what a conflict looks like: the cache wasn't full, the *set* was. The third kind, a **capacity** miss, happens when you use more data than the cache holds.

The choice of whom to evict is the **replacement policy**. Ours is **least recently used (LRU)**. Real caches with many ways use cheaper approximations.

> [!NOTE]
> **Powers of two can bite.** Addresses that are exactly 4,096 bytes apart often land in the same set. Walk down a column of a matrix whose rows are a large power of two long, and you may use a handful of sets while the rest sit empty. If a loop gets mysteriously slow at size 4,096 and is fine at 4,100, this is why.

> **Try It Yourself (8 mins):** A 32 KiB, 8-way cache has 64-byte lines. (a) How many sets? How many offset, index and tag bits for a 32-bit address? (b) Split `0x1000F2C4`. (c) How far apart are two addresses that share a set and an offset? (d) Check with `Cache(32768, 64, 8).split(0x1000F2C4)` from `code/thimble/cache.py`.

### 14. Living with Caches: Levels, Writes and Friendly Code

#### More Than One Level

Small memories are fast and big ones are slow, so chips stack them. A typical core has separate **L1** caches for instructions and data (tens of kilobytes up to a couple hundred), a larger **L2**, and often a shared last-level cache of many megabytes. Here are the numbers this Mac reports for each of its two kinds of core:

| M5 Max | "Super" cores (6) | "Performance" cores (12) |
| :--- | :--- | :--- |
| L1 instruction | 192 KB | 128 KB |
| L1 data | 128 KB | 64 KB |
| L2, shared by a cluster of 6 | 16 MB | 8 MB |
| Line size | 128 bytes | 128 bytes |

The figure of merit is **average memory access time (AMAT)**:

$$ \text{AMAT} = \text{hit time} + \text{miss rate} \times \text{miss penalty} $$

It nests. Suppose L1 takes 4 cycles and misses 5% of the time, L2 takes 14 more and misses 20% of what reaches it, and DRAM takes 300 more:

$$ \text{AMAT} = 4 + 0.05 \times (14 + 0.20 \times 300) = 4 + 0.05 \times 74 = 7.7\ \text{cycles} $$

Now let the L1 miss rate go from 5% to 10%. AMAT becomes 11.4, almost half as slow again. A "95% hit rate" sounds excellent, and going to 90% sounds like a small slip. In a cache, **count the misses, not the hits**.

#### What About Writes?

When you store to a line in the cache, does memory get updated right away?

- **Write-through:** yes, every time. Simple, but it floods the next level.
- **Write-back:** no. Mark the line **dirty** and write it out when it's evicted. Nearly every modern data cache works this way.

If the line isn't in the cache, most designs fetch it first and then write to it. That's **write-allocate**.

#### Prefetching

Hardware watches your access pattern. After a few misses in a steady sequence, it starts fetching ahead of you. Walk through an array and the data is usually there before you ask. Follow pointers scattered around memory, and the prefetcher has nothing to go on. That's why arrays beat linked lists so badly in practice, even where the textbook says they tie.

#### The Famous Loop

C stores a matrix row by row. Here's the same sum twice:

```c
for (int r = 0; r < N; r++) for (int c = 0; c < N; c++) s1 += m[r][c];   // along rows
for (int c = 0; c < N; c++) for (int r = 0; r < N; r++) s2 += m[r][c];   // down columns
```

On Thimble, with the little cache from Section 13 and a 20-cycle miss penalty:

```text
Cache: 64 x 64 matrix of words, 1 KiB two-way cache, 16-byte lines
  by rows     1024 misses in 4096  miss rate 25%  45522 cycles  CPI 2.19
  by columns  4096 misses in 4096  miss rate 100%  106962 cycles  CPI 5.14
```

By rows, each miss brings in four numbers and three get used for free. By columns, each step lands on a different line, and by the time you come back for a line's second number, it's long gone. Section 36 runs this on the real machine, where the gap is far wider.

#### A Short List of Habits

1. **Go through memory in order.** Make the innermost loop the one that moves one element at a time.
2. **Keep hot data together.** If a loop needs one field out of a big struct, store that field in its own array.
3. **Work in blocks.** Process data in pieces that fit in the cache, and finish each before moving on. For matrices, that's called **tiling** or blocking.
4. **Use smaller types.** Half the bytes means half the misses.
5. **Prefer arrays** unless you have a measured reason not to.

> **Try It Yourself (7 mins):** (a) L1 takes 3 cycles and misses 8% of the time. Memory takes 200 more. What's the AMAT? An L2 that takes 12 cycles and catches 75% of L1's misses is added. Now what? (b) An array of 1,000 structs of 64 bytes each has a 4-byte `price` field. How many 64-byte lines do you touch to sum the prices? How many with prices in their own array? (c) Change the cache in `timing.py` to 32-byte lines at the same total size. Predict both miss rates, then run it.

### 15. Many Cores, One Truth: Coherence

Give each core its own cache and you have a new problem. Core 0 and core 1 both have a copy of `x`. Core 0 stores 5 into its copy. What does core 1 see?

If the answer were "the old value, for as long as it likes," shared memory would be useless. Hardware promises **cache coherence**: for any single location, all cores agree on one order of writes, and a write eventually becomes visible to everyone.

#### Single Writer or Many Readers

The rule behind every protocol is simple. At any moment, a line may have **one core that can write it, or any number that can read it, but not both.** Before writing, a core must get everyone else to throw away their copies. The classic protocol gives each line one of four states and is named after them, **MESI**:

```mermaid
stateDiagram-v2
    direction LR
    Invalid --> Exclusive: read, nobody else has it
    Invalid --> Shared: read, others have it
    Exclusive --> Modified: write (silent)
    Shared --> Modified: write (invalidate others)
    Exclusive --> Shared: another core reads
    Modified --> Shared: another core reads (send data)
    Shared --> Invalid: another core writes
    Modified --> Invalid: another core writes
    Exclusive --> Invalid: another core writes
```

*Figure 7. The main MESI transitions for one line in one core's cache. Exclusive exists so that private data can be written without telling anybody.*

- **Modified:** mine alone, and newer than memory.
- **Exclusive:** mine alone, same as memory.
- **Shared:** others may have it too. Read only.
- **Invalid:** nothing useful here.

Small systems keep caches in step by broadcasting requests for all to hear, called **snooping**. Large ones keep a **directory** that records who has what.

#### The Cost of Sharing

Moving a modified line from one core to another takes tens of nanoseconds or more, in the same range as a trip to memory. A counter that every thread updates makes its line bounce from core to core, and the cores mostly wait in line. This is why adding threads can make a program *slower*. The cure is almost always to share less: give each thread its own counter and add them up at the end.

#### False Sharing

Coherence works on lines, not variables. If two threads write two *different* variables that happen to sit in the same line, the hardware can't tell the difference. The line bounces just as hard. This is **false sharing**, and nothing in the source code hints at it.

`code/c/false_sharing.c` runs two threads, each adding to its own counter 100 million times. The only thing that changes is the distance between the counters:

```text
@@FALSE@@
```

Below 128 bytes, the counters share one of this machine's 128-byte lines. The usual fix is to push them apart:

```c
struct counter {
    _Alignas(128) long value;     // 64 is enough on most x86-64 PCs; 128 is safe on both
};
```

C++ offers `std::hardware_destructive_interference_size` for this, where the library supports it. Rust programmers often reach for a cache-padded wrapper from a crate.

> [!CAUTION]
> Coherence is about **one** location at a time. It doesn't promise that writes to *different* locations appear in the order you wrote them. That's the next section, and mixing the two up causes real bugs.

> **Try It Yourself (6 mins):** Two cores start with line L invalid. Give the MESI state in each core after each step: core 0 reads L, core 1 reads L, core 0 writes L, core 1 reads L, core 1 writes L. (b) An `int hits[8]` array has one slot per thread. How many cache lines does it use, and what's the likely problem? (c) Find your machine's line size, then change `LOOPS` in the program and rerun it. Does the step appear where you expect?

### 16. Memory Ordering: When "Before" Isn't

Two threads. All variables start at 0:

```text
Thread 1              Thread 2
x = 1                 y = 1
r1 = y                r2 = x
```

Can both `r1` and `r2` end up 0? Try every way of interleaving the four steps. Whichever thread goes second must see the other's write. So it's impossible. Except that it happens, on every mainstream processor.

#### Store Buffers

A store may have to wait for its cache line to arrive. The core won't sit around, so it puts the value in a private **store buffer** and moves on. Its next load can finish before that store becomes visible to anyone else. If both cores do this, both loads read 0. From the outside, each core has apparently swapped its two instructions.

Here's that test run a million times on an M5 Max, along with a second one, where a thread writes `data` and then `flag`, and another reads `flag` and then `data`:

```text
@@ORDERING@@
```

The first line shows it really does happen. The rare "message passing" surprise is nastier: the reader saw the flag go up, and then read *old* data. The second line of each pair uses stronger operations, and the surprises are gone. (Not seeing a surprise isn't proof that it can't occur. The language standard is what guarantees it.)

#### Models: Who Promises What

A **memory model** is the part of the contract that says which reorderings are allowed.

| Model | Promise | Who |
| :--- | :--- | :--- |
| **Sequential consistency** | As if all threads' steps were shuffled into one list | What you'd naively expect. No mainstream CPU gives it by default |
| **Total store order (TSO)** | Only a store followed by a load of another address may appear swapped | x86-64 |
| **Weak ordering** | Most reorderings allowed unless you forbid them | Arm64, RISC-V |

This is why code that "always worked" on a PC may fail on an Arm machine. The bug was there all along. The PC was hiding it.

And the compiler reorders too, sometimes far more boldly than the hardware. So the promise you want is from your *language*.

#### The Rule That Keeps You Sane

Modern C, C++, Rust, Java and Go share one bargain. A **data race** is when two threads access the same location at the same time, at least one of them writes, and nothing synchronizes them. **If your program has no data races, it behaves as if it were sequentially consistent.** In C and C++, a data race is undefined behavior, and all bets are off.

In practice:

1. **Use locks, channels, or a thread-safe library.** Unlocking and then locking carries all earlier writes across. You get the ordering for free.
2. **For a simple flag or counter, use atomics** with their default ordering, which is sequentially consistent.
3. **To publish data through a flag,** the pair to know is **release** and **acquire**:

```c
data = 42;                                                    // ordinary write
atomic_store_explicit(&ready, 1, memory_order_release);       // everything above is visible first

while (!atomic_load_explicit(&ready, memory_order_acquire)) {}  // once we see 1...
use(data);                                                    // ...we also see 42
```

4. **Never use `volatile` for this.** In C and C++ it's meant for device registers. It provides neither atomicity nor ordering between threads.

Anything weaker than that is for specialists, with a proof and a testing tool in hand.

> **Try It Yourself (5 mins):** (a) List all six interleavings of the four steps at the top and confirm that none gives `r1 == r2 == 0`. (b) In the message-passing test, which outcome is the bad one, and which of the two threads could be to blame? (c) Run `ordering.c` on a different machine if you have one. On x86-64, which of the relaxed tests should still show surprises?

### 17. DRAM: The Slow, Enormous Shelf

At the bottom of the cache hierarchy sits main memory. Its **bandwidth** has grown enormously over the years. Its **latency** has barely moved. Understanding why takes one look inside.

#### Rows, Columns and One Open Page

A DRAM chip is a set of **banks**. Each bank is a grid of cells: one transistor and one capacitor per bit. You can't read a single cell directly. Instead:

1. **Activate** a row. Its thousands of tiny charges spill onto the column wires, and sense amplifiers catch and amplify them into a **row buffer**. This destroys the stored charge, but the amplifiers write it back.
2. **Read** the columns you want from the row buffer.
3. **Precharge** the bank before opening a different row.

Each of those steps takes in the neighborhood of 15 nanoseconds, a figure set by long wires and tiny charges. That gives three cases:

| Situation | Steps | Rough time inside the DRAM |
| :--- | :--- | :--- |
| Row already open (**row hit**) | read | 15 ns |
| Bank idle | activate, read | 30 ns |
| Wrong row open (**row conflict**) | precharge, activate, read | 45 ns |

By the time the request has traveled through the caches, waited in a queue at the **memory controller**, and come back, a full miss costs a program around 100 ns.

So even "random access memory" prefers sequential access. A run of neighbors opens a row once and streams from it.

#### Bandwidth: Many Lanes

You can't shorten the trip much, but you can widen the road. Transfers come in **bursts**, enough to fill a cache line. Different banks work at the same time. And systems have several independent **channels**. A quick estimate: a 64-bit-wide DDR5 module at 6,000 million transfers per second moves $8 \times 6000 \times 10^6 = 48$ GB/s, and two of them give 96 GB/s. The M5 Max used in this guide is rated by Apple at up to 614 GB/s, thanks to a very wide memory interface shared with its GPU.

A single thread that chases pointers gets almost nothing from that. One 128-byte line every 100 ns is only 1.3 GB/s. **Bandwidth needs parallel requests.** Prefetchers, out-of-order cores and multiple threads provide them, as long as your code allows.

$$ \text{requests in flight} = \frac{\text{bandwidth} \times \text{latency}}{\text{line size}} $$

This is **Little's law** from queueing theory, wearing a hardware hat. To use 96 GB/s at 100 ns with 64-byte lines, you need 150 requests outstanding at any moment.

#### Refresh and Errors

The capacitors leak, so the controller refreshes every row many times per second, and the memory is briefly unavailable while it does. Bits also occasionally flip, from particles, wear or plain bad luck. Servers use **ECC** memory, which stores extra bits so that a single flipped bit can be corrected and most larger errors detected. DDR5 chips also do some correction internally, but that isn't the same as end-to-end ECC between the memory and the processor.

Repeatedly activating one row can disturb its neighbors enough to flip their bits. That's **Rowhammer**, first described publicly in 2014, and memory makers have been adding countermeasures since.

*The "Pro Enough" Guide to Modern GPU Design* goes further, with the wider and hotter kinds of memory that GPUs use.

> **Try It Yourself (5 mins):** (a) Ten reads go to the same row of an idle bank. Then ten reads alternate between two rows of one bank. Using the table's times, with one request at a time, compare the totals. (b) What bandwidth does a pointer-chasing loop get with 64-byte lines and 80 ns latency? (c) How many requests must be in flight to use 200 GB/s at 100 ns with 128-byte lines?
