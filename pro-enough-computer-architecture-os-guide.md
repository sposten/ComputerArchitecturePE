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
