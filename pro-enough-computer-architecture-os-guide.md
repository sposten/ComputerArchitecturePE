# The "Pro Enough" Guide to Computer Architecture & Operating Systems

**By Sam Posten, ProEnough LLC** · [proenough.com](https://proenough.com) · Edition 1.0 (December 2026) · Free under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

Welcome! You press a key and a letter appears. Between those two moments, a few billion switches flipped in the right order, an operating system was interrupted and politely resumed, and several programs that each believe they own the machine took turns without noticing. Most people who write software never look at any of that. Then one day a loop runs sixty times slower than its twin, or a program prints a different answer on Tuesdays, and there's nothing underneath to stand on.

This guide builds the floor. It goes from a single switch, to a processor, to the tricks that make processors fast, to the operating system that shares one processor among hundreds of programs. The two halves are usually taught as separate courses. They make far more sense together, because the hardware has features that exist only for the operating system, and the operating system is shaped by what the hardware makes cheap.

You don't need to be a chip designer or a kernel developer. You need to be **Pro Enough**: able to read a little machine code, guess why something is slow and check the guess, explain what a crash message means, and tell a bug in your program from a surprise in the machine.

The guide has five parts. **Part 1** goes from transistors to a working processor. **Part 2** covers what makes modern processors fast, and the trouble that causes. **Part 3** is the operating system: traps, virtual memory, scheduling, locks and files. **Part 4** is the hands-on project, **"Build Thimble and Bobbin"**: you'll write a small RISC-V computer in Python, an assembler for it, and a preemptive kernel that runs three programs on it (one of them hostile), then measure the same effects on a real machine. **Part 5** compares Linux, macOS and Windows, covers security boundaries and profiling, and ends with a playbook for things that crash, hang or crawl.

**Prerequisites:** you can read simple Python. A little C helps in Parts 2 and 3 (*The "Pro Enough" Guide to C*). Binary and hex are used everywhere; *The "Pro Enough" Guide to Discrete Math* teaches them in its Section 12.

**What was tested:** every program in `code/` was run on an Apple M5 Max Mac with macOS 27, and output shown is real output. The short C fragments were compiled there too. Commands for Linux and Windows were not run for this edition, and neither were the macOS profiling, tracing and debugger commands, except `/usr/bin/time -l`.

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

It's not five times faster, for three reasons. The stages aren't equal. The registers between them cost time too. And the interesting one: instructions depend on each other.

#### Hazards

A **hazard** is a situation where the next instruction can't safely proceed on schedule. There are three kinds:

- **Structural:** two instructions want the same hardware at once. Mostly solved by having enough of it, such as separate instruction and data caches.
- **Data:** an instruction needs a result that isn't ready.
- **Control:** a branch hasn't decided yet, so what should be fetched next?

![A pipeline diagram with instructions as rows and clock cycles as columns. A load is followed by an add that needs its value, so the add waits one cycle. An arrow shows the loaded value being forwarded from the end of the memory stage to the start of execute.](figures/pipeline.svg)

*Figure 5. Four instructions in a five-stage pipeline. The `add` needs the value `lw` is still fetching, so it waits one cycle (hatched), and so does everything behind it. Then the value is forwarded straight to the ALU without waiting for write back.*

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
shuffled   2.38 ns per element  (sum 6296950)
sorted     0.23 ns per element  (sum 6296950)
```

About ten times slower. Shuffled, each branch is a coin flip and the predictor is wrong half the time. Sorted, it's a long run of "no" and then a long run of "yes."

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
   bytes apart         ms
             8         99
            16         99
            32         98
            64         33
           128         25
           256         26
```

Same code, same work, four times slower when the counters are neighbors. macOS reports 128-byte lines on this machine, and the times do keep improving until 128. But most of the gain comes at 64, which suggests that part of the coherence hardware works in 64-byte pieces. Measurements often say more than the spec sheet.

The usual fix is to push them apart:

```c
struct counter {
    _Alignas(128) long value;     // 64 is enough on most x86-64 PCs; 128 is safe on both
};
```

C++ offers `std::hardware_destructive_interference_size` for this, where the library supports it. Rust programmers often reach for a cache-padded wrapper from a crate.

> [!CAUTION]
> Coherence is about **one** location at a time. It doesn't promise that writes to *different* locations appear in the order you wrote them. That's the next section, and mixing the two up causes real bugs.

> **Try It Yourself (6 mins):** (a) Two cores start with line L invalid. Give the MESI state in each core after each step: core 0 reads L, core 1 reads L, core 0 writes L, core 1 reads L, core 1 writes L. (b) An `int hits[8]` array has one slot per thread. How many cache lines does it use, and what's the likely problem? (c) Find your machine's line size, then change `LOOPS` in the program and rerun it. Does the step appear where you expect?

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
store buffering, relaxed:      41 surprises in 1000000
store buffering, seq_cst:       0 surprises in 1000000
message passing, relaxed:       0 surprises in 1000000
message passing, acq/rel:       0 surprises in 1000000
```

The first line shows that it really does happen, about forty times in a million. The second uses stronger operations, and the surprises are gone.

The third line is the instructive one. It shows zero, but several other runs of the same program showed exactly *one* surprise in a million: the reader saw the flag go up, and then read *old* data. Imagine debugging that. **Not seeing a reordering is never proof that it can't happen.** Only the language standard can promise that, and it does for the versions on lines two and four.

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

Modern C, C++, Rust, Java and Go share one bargain. A **data race** is when two threads access the same location at the same time, at least one of them writes, and nothing synchronizes them. **If your program has no data races, and any atomics it uses keep their default ordering, it behaves as if it were sequentially consistent.** (The "relaxed" test above has no data race, but it opted out of the default, so it lost the promise.) In C and C++, a data race is undefined behavior, and all bets are off.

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

## Part 3: The Operating System

### 18. Kernel and User: Who's Allowed to Do What

Put two programs on the processor from Part 1 and trouble starts at once. Either could overwrite the other's memory, talk to the disk directly, or loop forever and never give the machine back. Good manners won't fix that. It takes hardware.

The **kernel** is the part of the operating system that stays in charge. Everything else, including your shell, your browser and most of what people call "the operating system," runs as ordinary programs. The processor enforces the line between them with **privilege levels**:

| | Kernel level | User level | Also |
| :--- | :--- | :--- | :--- |
| RISC-V | S (supervisor) | U (user) | M (machine) below the kernel, for firmware |
| Arm64 | EL1 | EL0 | EL2 for hypervisors, EL3 for secure firmware |
| x86-64 | ring 0 | ring 3 | extra modes for hypervisors and firmware |

In user mode, instructions that would let you take over are forbidden: changing the page tables, turning off interrupts, talking to devices. Try one and the processor stops you and calls the kernel.

#### Three Ways into the Kernel

There's no door that user code can open to "become" the kernel. There's only a **trap**: the hardware switches to the privileged level *and* jumps to an address the kernel chose earlier, in one indivisible step. Three kinds of events cause one:

| Kind | Caused by | Examples | Afterward |
| :--- | :--- | :--- | :--- |
| **System call** | The program asks, on purpose | open a file, send data, exit | Continue after the instruction |
| **Exception** (or fault) | The current instruction went wrong | bad address, page not present, illegal instruction | Fix it and retry, or kill the program |
| **Interrupt** | Something outside, unrelated to this instruction | timer, network card, key press | Continue as if nothing happened |

On RISC-V, with the details of machine mode that Thimble uses, a trap does the following:

1. Saves the current `pc` in `mepc`.
2. Records the reason in `mcause`, and any bad address in `mtval`.
3. Remembers the old privilege level and interrupt setting in `mstatus`, then turns interrupts off.
4. Sets `pc` to the address in `mtvec`.

That's all. It doesn't save registers or switch stacks. The kernel's first instructions do that, very carefully. When it's done, `mret` undoes the steps: it restores the privilege level and jumps to `mepc`.

#### The Timer Is the Crown Jewel

Of all interrupts, one makes operating systems possible. Before starting a program, the kernel sets an alarm. When it goes off, the hardware traps into the kernel, *whether the program likes it or not*. A program stuck in an infinite loop still loses the processor, a few milliseconds later. This is **preemption**. Early personal computers often lacked it, and one frozen app meant reaching for the power switch.

#### How Much Goes in the Kernel?

- A **monolithic** kernel puts drivers, file systems and networking all inside. It's fast, but a bug anywhere can bring down everything. Linux works this way, with loadable modules.
- A **microkernel** keeps only the minimum (memory, threads, messages) and runs the rest as ordinary processes. It's better isolated, with more crossing back and forth. seL4 and QNX are examples.
- **Hybrid** designs mix the two. The kernels of macOS and Windows both get this label. Section 37 compares them.

> **Try It Yourself (5 mins):** (a) Classify each as system call, exception or interrupt: division by zero on x86-64, a packet arriving, `read()`, a store to a read-only page, the scheduler's alarm. (b) Why must changing privilege and jumping to the kernel's address happen in one step? (c) What could a malicious program do if it could turn off interrupts?

### 19. System Calls: Asking Nicely

A **system call** is a function call across a guarded border. You put a number and some arguments in agreed registers and execute a special instruction. The kernel looks up the number in a table, checks everything, does the work, and returns a result.

| | Instruction | Number goes in | Arguments |
| :--- | :--- | :--- | :--- |
| Linux on RISC-V | `ecall` | `a7` | `a0`–`a5` |
| Linux on Arm64 | `svc #0` | `x8` | `x0`–`x5` |
| Linux on x86-64 | `syscall` | `rax` | `rdi`, `rsi`, `rdx`, `r10`, `r8`, `r9` |

You rarely write that yourself. The C library wraps each call in a normal function, and `printf` collects text in a buffer and calls `write` now and then. Linux promises to keep its numbers stable forever. macOS and Windows don't: there you're expected to go through the system library.

#### Never Trust a Pointer

Say a program calls `write(fd, buffer, length)`. The kernel can read *all* of memory. If it just copied from whatever address it was handed, a program could ask it to print the kernel's own secrets. So before the kernel touches a pointer from user space, it checks that the whole range belongs to the caller. The check has to survive nasty cases: a range that starts inside and ends outside, or a length so large that `buffer + length` wraps around to a small number.

You'll write this check for Bobbin in Section 35, where a hostile program tests it. Here's the heart of it:

```asm
    bltu a0, t0, bad_pointer    # starts below its memory?
    bgeu a0, t1, bad_pointer    # starts past the end?
    sub  t1, t1, a0             # bytes left before the end
    bgtu a1, t1, bad_pointer    # longer than that?
```

It never computes `a0 + a1`, so nothing can overflow.

#### What Does It Cost?

`code/c/switch_cost.c` times a plain function call, a trivial system call, and a byte bounced between two processes:

```text
function call             0.5 ns
system call              86.7 ns
pipe round trip        4486.6 ns  (two processes, four system calls)
```

A system call costs a hundred times more than a function call, or worse. The crossing itself is only part of it: saving state, security mitigations and cooled-off caches all contribute. This explains a lot of everyday design:

- **Buffering.** Reading a file one byte per `read` is painfully slow. Read 64 KB at a time.
- **The vDSO.** On Linux, asking for the time usually doesn't enter the kernel at all. The kernel shares a page with the needed data, and a library function reads it directly.
- **Batching.** Linux's `io_uring` lets a program queue many requests in shared memory and submit them in one call, or sometimes none.

#### Watching a Program Talk

Tracing system calls is one of the best debugging tricks there is, because it shows what a program really did. On Linux:

```bash
strace -f -o trace.txt ./myprogram    # every call, with arguments and results
strace -c ./myprogram                 # just a summary table
```

On macOS, `sudo fs_usage -w -f filesys myprogram` shows file activity live. Its `dtruss` tool resembles `strace` but is restricted by System Integrity Protection. On Windows, Process Monitor from Microsoft's Sysinternals fills the same role.

"File not found, but it's right there!" is usually solved in ten seconds: search the trace for `ENOENT` and see which path it *actually* tried.

> **Try It Yourself (5 mins):** (a) If a system call costs 100 ns, how long do the calls alone take to read a 100 MB file one byte at a time? In 64 KB chunks? (b) Why is `if (buffer + length <= end)` a dangerous check? Give an example with 32-bit numbers. (c) On Linux, run `strace -c ls`. Which call is made most often?

### 20. Virtual Memory: Everyone Gets Their Own Map

Print the address of a variable in two running programs and you may well see the same number. Yet they don't collide. Neither address is real. Each is a **virtual address**, which the hardware translates to a **physical address** on every single access, using a map private to each process.

It's the best trick in the whole subject, because one mechanism delivers so much:

- **Isolation.** A program can't name another's memory, let alone read it.
- **Simplicity.** Every program sees the same tidy layout, no matter where its pieces really are.
- **Protection.** Each page has permissions. Code can be readable and executable but not writable. Data can be writable but not executable.
- **Sharing.** One physical copy of a library can appear in hundreds of processes.
- **Laziness.** Memory can be promised now and found later (Section 21).

#### Pages and Page Tables

Mapping individual bytes would need a map larger than memory. So memory is divided into **pages**: 4 KiB on x86-64 and usually on RISC-V and Arm64, and 16 KiB on Apple's chips. The low bits of an address, the **offset**, pass through unchanged. Only the page number is translated.

The map is a **page table**. A flat one for a 32-bit space would need about a million entries per process, mostly empty. So it's a tree: the first level points to second-level tables, and those exist only for regions in use. RISC-V's 32-bit scheme, **Sv32**, has two levels:

![Two-level Sv32 address translation. The top 10 bits of the virtual address index the root table, the next 10 bits index the second table, and the bottom 12 bits are copied as the offset.](figures/sv32.svg)

*Figure 8. Translating `0x00403A10` with Sv32. Each table is exactly one page: 1,024 entries of 4 bytes.*

Each **page table entry** holds a physical page number and flags: valid, readable, writable, executable, user-accessible, accessed and dirty.

`code/sims/paging.py` does the walk from Figure 8:

```text
virtual 0x00403a10 -> VPN[1]=0x1 VPN[0]=0x3 offset=0xa10
  level 1: entry 0x1 at 0x81000004 holds 0x20400401
  level 0: entry 0x3 at 0x8100100c holds 0x20010817
physical 0x80042a10
virtual 0x00800000
  level 1: entry 0x2 at 0x81000008 holds 0x00000000
page fault
```

To read an entry by hand, drop the low 10 bits (flags and spare bits) to get the page number, then multiply by 4,096. `0x20010817 >> 10` is `0x80042`, so the page starts at `0x80042000`. The flags `0x17` are binary `10111`: user, writable, readable, valid. Not executable.

64-bit systems do the same with more levels. Four levels on x86-64 cover 256 TiB of virtual space, and newer processors add an optional fifth.

#### The TLB: A Cache for the Map

Four table reads for each memory access would be ruinous. So the processor remembers recent translations in a **translation lookaside buffer (TLB)**: a small, very fast cache of page numbers. Nearly every access hits. A miss makes the hardware walk the tables, whose entries are often in the ordinary caches.

The TLB covers only a limited **reach**: with 2,000 entries and 4 KiB pages, about 8 MB. Programs that hop around a much larger area suffer TLB misses *on top of* cache misses. **Huge pages** (2 MiB on x86-64) help, because each entry covers 512 times as much. Databases and virtual machines use them for this reason.

When the kernel changes a mapping, stale TLB entries must be thrown out, on every core that might have one. That interruption is a **TLB shootdown**, and it's one hidden cost of unmapping memory in a program with many threads.

> [!NOTE]
> **Switching processes** means pointing the hardware at another root table: `satp` on RISC-V, `cr3` on x86-64, `ttbr0` on Arm64. TLB entries are usually tagged with an address-space number, so the whole TLB needn't be flushed each time.

> **Try It Yourself (7 mins):** (a) Split the virtual address `0x00C05123` into its Sv32 parts. (b) An entry holds `0x2000C40F`. Which physical page is it, and what are the permissions? The flag bits from bit 0 up are V, R, W, X, U. (c) How much memory do page tables take for a process that uses one page of code at the bottom of a 32-bit address space and one page of stack at the top? Compare with a flat table.

### 21. Page Faults: Promises, Copies and Running Out

When translation fails, the hardware raises a **page fault** exception, and the kernel decides what it means. Often it isn't an error at all. It's the kernel's own trick coming due.

| What happened | What the kernel does |
| :--- | :--- |
| First touch of memory you allocated | Finds a free page, fills it with zeros, maps it, retries (**demand paging**) |
| First touch of a file mapped in memory | Reads that page of the file, or finds it already cached |
| Write to a page shared since `fork` | Copies the page, then lets the write proceed (**copy-on-write**) |
| Page was moved out to disk earlier | Reads it back (**swapping in**) |
| Address you have no right to | Sends a signal: "segmentation fault" |

The first four are invisible to your program, except in time. A fault that needs no disk is called **minor**. One that waits for storage is **major**, and thousands of times slower.

#### Memory Isn't There Until You Touch It

`code/c/page_faults.c` asks for 256 MiB, then writes one byte per page, twice:

```text
page size 16384 bytes, mapping 256 MiB
mmap            0.001 ms       0 faults
touch, pass 1  10.686 ms   16384 faults   652.2 ns per page
touch, pass 2   1.073 ms       0 faults    65.5 ns per page
```

Asking was nearly free, because nothing was handed out. The first pass faulted exactly once per page. The second didn't fault at all. This is why a program's "virtual size" can be huge while its **resident set** (what's actually in RAM) is small. Watch the second number.

It also means that success from `malloc` isn't a guarantee. Linux by default **overcommits**: it promises more than it has, betting that you won't use it all. If the bet fails, the **OOM killer** (out of memory) picks a process and ends it. "My server vanished with no error message" is often exactly that. Look for it in `dmesg`.

#### Who Gets Evicted?

When RAM fills up, something has to go. Clean pages from files can simply be dropped, since the disk has a copy. Dirty pages must be written out first. Which one should it be? The best victim is the page that won't be needed for the longest time. That's the **optimal** policy, and it requires seeing the future. Real systems look at the past instead.

Follow the accesses `1 2 3 1 4 1 2 5 1 2 3 4` with room for three pages. With **LRU**, the first three are faults and the next `1` is a hit. Page 4 evicts 2, the least recently used. Then `1` hits, `2` evicts 3, `5` evicts 4, and so on. Here are the total faults:

```text
trace 1 2 3 1 4 1 2 5 1 2 3 4
  FIFO     3 frames:  9  4 frames:  9
  CLOCK    3 frames:  9  4 frames:  9
  LRU      3 frames:  8  4 frames:  7
  OPT      3 frames:  7  4 frames:  6
```

- **FIFO** evicts the oldest arrival, however popular. It has a famous flaw: on some patterns, *more* memory gives *more* faults. On `1 2 3 4 1 2 5 1 2 3 4 5`, our simulator counts 9 faults with three frames and 10 with four. That's **Belady's anomaly**.
- **LRU** never does that. But tracking exact order on every access would cost too much.
- **Clock** is the practical compromise. Pages sit in a circle, and the hardware sets each page's *accessed* bit when it's used. A hand sweeps around. If the bit is set, clear it and move on. If it's clear, evict. On a trace this tiny it does no better than FIFO, but with thousands of pages it approximates LRU well. Linux and others use more elaborate relatives with several lists.

#### Thrashing

LRU has a cliff too. Loop over four pages with room for three, and each page is evicted just before you need it: 20 accesses, 20 faults. With four frames it's 4. When the pages in active use, the **working set**, exceed memory, the machine spends its life moving pages and does almost no work. That's **thrashing**. A computer that suddenly becomes unusable with the disk busy is usually doing this. No clever policy saves you. Close something, or buy memory.

> **Try It Yourself (7 mins):** (a) Work out FIFO by hand on the trace above with three frames and confirm the 9. (b) A minor fault takes 0.5 µs and a major one 100 µs. If one access in 100,000 is a major fault and a normal access takes 100 ns, how much slower is the average? (c) After `fork`, parent and child each write to 10 of the 1,000 pages they share. How many page copies are made, if the parent writes first and both touch the same 10 pages?

### 22. Processes, Threads and the Switch

A **process** is a running program with its own address space, open files and permissions. A **thread** is one flow of execution inside it, with its own registers and stack. Threads in a process share everything else.

| | Shared by all threads in the process | One per thread |
| :--- | :--- | :--- |
| Memory | code, globals, heap | stack |
| Processor state | – | registers, `pc` |
| Kernel resources | open files, user identity, current directory | scheduling state |

A process is a house, and threads are the people in it. They share a kitchen, which is convenient, and also the cause of every argument. Use threads when workers need to share a lot of data. Use processes when you want walls: a crash or break-in stays in one.

#### A Life in Three States

```mermaid
stateDiagram-v2
    direction LR
    [*] --> Ready: created
    Ready --> Running: scheduler picks it
    Running --> Ready: time slice over
    Running --> Blocked: waits for I/O or a lock
    Blocked --> Ready: the wait is over
    Running --> [*]: exits
```

*Figure 9. The states of a thread. Only the scheduler moves a thread to Running. A blocked thread uses no processor time at all.*

Most threads on your computer are **blocked** right now, waiting for a key, a packet or an alarm. That's healthy. Hundreds of processes at 1% load is normal.

#### The Context Switch

The kernel keeps a record for each thread, traditionally called the **process control block (PCB)**: saved registers, state, priority, page table, open files. Switching from A to B takes five steps:

1. Something traps into the kernel: the timer, a system call or a device.
2. Save A's registers in A's record.
3. Choose B.
4. Point the hardware at B's page table, if B is in another process.
5. Load B's registers and return from the trap. The return goes to *B's* `pc`, not A's.

Step 5 is the magic moment. The kernel enters as A and leaves as B, and neither one notices. You'll write this in Section 35, and it's about 90 lines, mostly loads and stores.

The direct cost is a microsecond or so. The indirect cost can be larger, because B finds the caches and TLB full of A's things. The pipe test in Section 19 shows it: each round trip needs two switches and four system calls, about 4.5 µs in total.

#### Making Processes

Unix does it in two steps that look odd at first. `fork()` clones the current process. `exec()` replaces the current program with another. In between, the child can rearrange its own files and settings before the new program starts. That gap is how a shell implements `ls > out.txt`:

```c
pid_t pid = fork();
if (pid == 0) {                                  // the child
    int fd = open("out.txt", O_WRONLY | O_CREAT | O_TRUNC, 0644);
    dup2(fd, 1);                                 // standard output now goes to the file
    execlp("ls", "ls", "-l", (char *)NULL);
    _exit(127);                                  // only reached if exec failed
}
waitpid(pid, NULL, 0);                           // the parent waits
```

Copy-on-write makes `fork` cheap enough, since almost nothing is really copied. Windows uses a single `CreateProcess` call with many options, and Unix systems offer `posix_spawn` along the same lines.

If the parent never calls `wait`, the finished child lingers as a **zombie**: just an entry holding its exit status. If the parent dies first, the child becomes an **orphan** and is adopted by the system's first process.

> **Try It Yourself (6 mins):** (a) How many processes exist after `fork(); fork(); fork();`, counting the original? (b) Which state is each in: a shell at its prompt, a video encoder on a busy machine that's waiting for its turn, a program calling `sleep(10)`? (c) Threads A and B are in one process, and C is in another. Which switch should be cheaper, A to B or A to C? Why?

### 23. Scheduling: Whose Turn Is It?

More threads are ready than there are cores. Who goes next, and for how long? The **scheduler** decides thousands of times a second. There's no perfect answer, because the goals conflict:

- **Turnaround time:** from arrival to completion. It matters for batch jobs.
- **Response time:** from arrival to first getting the processor. It matters for anything with a person attached.
- **Fairness:** nobody starves.
- **Throughput:** more work per second, which means fewer switches.

#### Work It by Hand

Three jobs arrive close together: A at time 0 needs 8 units, B at time 1 needs 4, and C at time 2 needs 2.

![Four timelines of the same three jobs. First come first served runs A, B, C in order. Shortest job first runs A, C, B. Shortest remaining time interrupts A for B and C. Round robin alternates.](figures/schedule.svg)

*Figure 10. The same jobs under four policies. Letters and hatching mark the jobs.*

Take **first come, first served**. A runs from 0 to 8, B to 12, C to 14. Turnaround is finish minus arrival: $8 - 0 = 8$, $12 - 1 = 11$ and $14 - 2 = 12$, for an average of 10.33. Response times are 0, 7 and 10, an average of 5.67. Little C needed two units and waited ten, stuck behind a big job. That's the **convoy effect**, and it's why supermarkets have express lanes.

```text
policy     timeline        turnaround  response
FCFS       AAAAAAAABBBBCC       10.33      5.67
SJF        AAAAAAAACCBBBB        9.67      5.00
SRTF       ABCCBBBAAAAAAA        7.33      0.00
RR q=2     AABBCCAABBAAAA        9.00      1.00
RR q=1     ABACBACBABAAAA        9.33      0.33
```

- **Shortest job first (SJF)** helps a little, but once A has started, nobody can interrupt it.
- **Shortest remaining time first (SRTF)** interrupts whenever someone is closer to finishing. It gives the best possible average turnaround. It also needs to know how long jobs will take, and can starve long ones forever.
- **Round robin (RR)** gives each job a **time slice**, or quantum, in turn. It needs no predictions and nobody starves. Shorter slices mean quicker response and more switching overhead.

Pick a slice too short and the machine does nothing but switch. If a switch costs 5 µs and a slice is 50 µs, overhead is $5/55 \approx 9\%$. At 5 ms it's 0.1%.

#### What Real Systems Do

Real schedulers notice behavior. A thread that sleeps often and runs briefly is probably interactive. One that always uses its full slice is probably crunching numbers.

- **Priorities with adjustment.** Windows has priority levels from 0 to 31 and always runs the highest that's ready. For ordinary threads it raises the priority briefly after a wait ends or a window gets input, then lowers it one level per slice used.
- **Fair sharing.** Linux tracks how much time each thread has had against its fair share. Since version 6.6, it has been moving from the older Completely Fair Scheduler to **EEVDF** (earliest eligible virtual deadline first). Threads owed time are *eligible*, and among those, the one with the earliest deadline runs. A thread that asks for short slices gets earlier deadlines, and so quicker response.
- **Quality-of-service classes.** On Apple systems, a thread says what kind of work it's doing, from user-interactive to background. The scheduler uses that to choose both timing and the type of core.

With multiple cores, each usually has its own queue, and idle cores **steal** work from busy ones. Moving a thread leaves its warm cache behind, so schedulers prefer to keep threads where they were.

> [!TIP]
> **`nice` is a polite request.** Running `nice -n 19 make` gives a big build the lowest ordinary priority, so your desktop stays smooth. It only matters when there's competition. On an idle machine, the build runs just as fast.

> **Try It Yourself (8 mins):** (a) Jobs P (arrives 0, needs 3), Q (arrives 1, needs 5) and R (arrives 3, needs 1). Draw the timelines for FCFS and for RR with slice 2, and compute both averages. When a job arrives just as another is preempted, the newcomer joins the queue first. Check with `scheduler.py`. (b) What does RR turn into as the slice grows very large? (c) A high-priority thread waits for a lock held by a low-priority one, while a medium-priority thread keeps running. What goes wrong?

### 24. Races and Locks

Two threads both run `count++`. It looks like one step. It's three:

```asm
    lw   t0, 0(a0)      # read
    addi t0, t0, 1      # add
    sw   t0, 0(a0)      # write
```

If the threads read the same old value, both add 1 and both write the same result. One update vanishes. This is a **race condition**: the outcome depends on timing. `code/c/race.c` has four threads each add 1 a million times:

```text
expected    4000000
plain       1011700     2.2 ms
mutex       4000000    72.0 ms
atomic      4000000    32.0 ms
```

Three quarters of the plain updates were lost. Run it again and you'll get a different wrong answer. That's what makes races so nasty: they hide in testing, pass on your laptop, and appear in production under load.

#### Mutual Exclusion

The code that touches shared data is a **critical section**, and only one thread at a time may be in it. A **mutex** (short for mutual exclusion) enforces that:

```c
pthread_mutex_lock(&lock);      // wait here if someone else holds it
locked++;
pthread_mutex_unlock(&lock);
```

A mutex is the key to a single bathroom in a café. Hold it while you need to, return it promptly, and don't take it home.

Three rules prevent most trouble:

1. **Every access, every time.** Reading without the lock while someone else writes is still a race. A lock protects *data*, not code. Write a comment next to the data saying which lock guards it.
2. **Keep it short.** No disk access, network calls or callbacks into unknown code while holding a lock.
3. **Always release it,** including on error paths. C++'s `std::lock_guard`, Rust's guards and Python's `with lock:` do it for you.

#### How Do You Build a Lock?

You can't do it with ordinary loads and stores in any practical way, because "check that it's free" and "take it" have to happen together. Hardware provides **atomic instructions** for this:

- **Compare-and-swap:** "if this location holds 0, make it 1, and tell me whether that worked," in one step.
- **Load-reserved / store-conditional:** load a value and watch the address. The later store succeeds only if nobody touched it since. RISC-V and Arm64 both offer this, along with direct atomic operations.

The simplest lock spins: try, and if it fails, try again. A **spinlock** is fine when the wait is a few dozen nanoseconds and the holder is running on another core. Otherwise it burns power doing nothing. A good mutex tries a fast atomic operation first and asks the kernel to put the thread to sleep only when there's contention. On Linux, the system call behind that is called **futex**. An uncontended lock therefore never enters the kernel and costs only a few to a few dozen nanoseconds.

#### Atomics Without Locks

For one counter or flag, use an atomic directly: `atomic_fetch_add(&atomic, 1)`. But atomics don't combine. Two atomic updates in a row aren't one atomic update of both. If two values must stay consistent with each other, use a lock.

#### Let a Tool Find Them

Compile with `-fsanitize=thread` on Clang or GCC, and **ThreadSanitizer** reports data races as the program runs, with both stack traces, even if nothing visibly went wrong. Use it on every threaded program you write in C or C++. In Rust, the compiler rejects data races in safe code before the program runs at all.

> **Try It Yourself (6 mins):** (a) Two threads each run `count++` once, starting at 0. Write out an interleaving of the six instructions that ends with 1. (b) Four threads each do a million plain increments. What's the largest possible final value? (The smallest is a famous puzzle: it's only 2.) (c) Compile `race.c` with `-fsanitize=thread -g` and run it. Which line does it blame?

### 25. Waiting Well: Condition Variables, Semaphores and Deadlock

Locks keep threads apart. Often you also need them to *wait for something*: a queue to have work, a buffer to have space, a job to finish.

#### Condition Variables

Checking in a loop wastes a core. A **condition variable** lets a thread sleep until another says something changed. `code/c/queue.c` is the classic example, a **bounded buffer**: producers add items, consumers remove them, and there are only four slots.

```c
static void put(int v) {
    pthread_mutex_lock(&lock);
    while (count == SLOTS) pthread_cond_wait(&not_full, &lock);   // while, never if
    buf[(head + count++) % SLOTS] = v;
    pthread_cond_signal(&not_empty);
    pthread_mutex_unlock(&lock);
}
```

`pthread_cond_wait` does something subtle. It releases the lock *and* goes to sleep as one step, and takes the lock again before it returns. If those were separate, a signal could slip through the gap and the thread would sleep forever: a **lost wakeup**.

Why `while` and not `if`? Being woken means "check again," not "it's true." Another thread may have grabbed the slot first, and the standard also allows wakeups for no reason at all. With two producers and two consumers and 200,000 items:

```text
consumed 10000100000, expected 10000100000
```

#### Semaphores

A **semaphore** is a counter with waiting built in. `wait` takes one, sleeping while the count is zero, and `post` returns one. Start it at 10 and you have ten permits, which is perfect for "at most ten downloads at once." Start it at 0 and it becomes a signal that remembers being sent. Unlike a mutex, it has no owner: any thread may post. So use a mutex for protection and a semaphore for counting.

#### Deadlock

Thread 1 holds lock A and wants B. Thread 2 holds B and wants A. Both will wait until the end of time.

```mermaid
flowchart LR
    T1["Thread 1"] -->|"wants"| B["Lock B"]
    B -->|"held by"| T2["Thread 2"]
    T2 -->|"wants"| A["Lock A"]
    A -->|"held by"| T1
```

*Figure 11. A deadlock is a circle of waiting. Break any arrow and it's gone.*

A deadlock needs four things at once: exclusive resources, holding one while waiting for another, no way to take one by force, and a circle. Remove any of them. The practical one is the circle: **give your locks an order, and always take them in that order.**

A bank transfer shows it well. Locking "from" and then "to" deadlocks when Alex pays Priya while Priya pays Alex. Locking the account with the lower number first can't:

```c
void transfer(struct account *from, struct account *to, long amount) {
    if (from == to) return;                            // locking twice would hang too
    struct account *first  = from->id < to->id ? from : to;
    struct account *second = from->id < to->id ? to : from;
    pthread_mutex_lock(&first->lock);
    pthread_mutex_lock(&second->lock);
    from->balance -= amount;
    to->balance += amount;
    pthread_mutex_unlock(&second->lock);
    pthread_mutex_unlock(&first->lock);
}
```

Two relatives are worth naming. In **livelock**, threads keep reacting to each other and get nowhere, like two people dodging the same way in a corridor. In **priority inversion**, an important thread waits for a lock held by an unimportant one that never gets to run. The usual fix is **priority inheritance**: the holder temporarily borrows the waiter's priority. The Mars Pathfinder lander hit this bug in 1997, and engineers fixed it from Earth by turning inheritance on.

> [!TIP]
> **The easiest lock is none.** Share by sending messages. Give each piece of data one owner thread and talk to it through a queue. Many hard threading problems disappear when only one thread can touch the thing.

> **Try It Yourself (6 mins):** (a) Change `while` to `if` in `take()` and describe a sequence of events that breaks it with two consumers. (b) Five philosophers sit at a round table with one fork between each pair, and each needs both neighbors' forks to eat. If everyone picks up the left fork first, what happens? Fix it with one rule. (c) How would you use a semaphore to make thread B wait until thread A has loaded a file?

### 26. `malloc`: The Landlord of the Heap

The kernel hands out memory in pages. Your program asks for 24 bytes here and 100 there. In between sits the **allocator**, an ordinary library that lives in your process. It gets big pieces from the kernel (with `mmap`, or `sbrk` on older designs) and rents out small ones.

Its job sounds easy: keep track of what's free. The enemy is **fragmentation**. `code/sims/heap.py` is a small first-fit allocator. Each character below is 16 bytes, `#` used and `.` free:

```text
8 blocks of 100 bytes   ################################################################
free every other one    ........########........########........########........########
free bytes: 512, malloc(200) -> None
free the rest           ................................................................  malloc(200) -> 16
```

Look at the third line. Half the heap is free, and a request for 200 bytes *fails*, because no single gap is big enough. That's **external fragmentation**. There's also **internal fragmentation**: each 100-byte request took 128 bytes, because of a 16-byte header and rounding up.

When neighboring free blocks are merged (**coalescing**), the gaps heal, as the last line shows. Merging is the part people forget:

```python
        self.blocks[i][2] = True
        for j in (i, i - 1):                               # merge with next, then previous
            if 0 <= j < len(self.blocks) - 1 and self.blocks[j][2] and self.blocks[j + 1][2]:
                self.blocks[j][1] += self.blocks.pop(j + 1)[1]
```

#### What Real Allocators Do

Scanning a list is far too slow for a program that allocates millions of times a second. Modern allocators (the ones in glibc and macOS, and replacements such as jemalloc, tcmalloc and mimalloc) share a few ideas:

- **Size classes.** Round requests to a few dozen standard sizes, and keep a separate pool for each. Any free slot in the right pool fits perfectly.
- **Per-thread caches.** Each thread has a private stash, so most calls take no lock.
- **Big requests go straight to the kernel** as their own mapping, and return to it when freed.

The kernel has its own version for its own objects, called a **slab allocator**.

This explains something that puzzles many people: free a lot of memory and the process often doesn't shrink. The allocator keeps pages to reuse, and one live object can hold on to an entire page.

#### The Classic Crimes

| Crime | What happens |
| :--- | :--- |
| **Leak:** never freed | Memory grows until something gives |
| **Use after free** | You read or write someone else's new data |
| **Double free** | The allocator's bookkeeping is corrupted |
| **Overflow** past the end | You damage a neighbor, and the crash comes later, elsewhere |

The last three are the source of a large share of serious security holes in C and C++ programs. **AddressSanitizer** (`-fsanitize=address`) catches them at the moment they happen. *The "Pro Enough" Guide to C* covers its use in Section 29. Languages with garbage collection or ownership rules, such as Rust, rule most of them out.

> [!TIP]
> **An arena is often the answer.** If many objects die together (everything for one web request, one frame of a game, one file being parsed), allocate them by bumping a pointer through one big block, then free the whole block at once. It's the fastest allocator there is, and it can't leak piecemeal.

> **Try It Yourself (6 mins):** (a) In `heap.py`, how many bytes does `malloc(1)` really use? `malloc(113)`? (b) Remove the coalescing loop and run the demo. What does the last line say now? (c) Change first fit to **best fit** (the smallest gap that works) and find a sequence of requests where it does worse.

### 27. Talking to Devices: I/O, DMA and Storage

A processor that can't reach a disk, screen or network is a very expensive heater. Devices connect in one of the plainest ways imaginable: they pretend to be memory. Certain physical addresses lead to a device's **registers** instead of RAM. Store a byte at the right address and it goes out of a serial port. This is **memory-mapped I/O (MMIO)**, and it's how Thimble prints:

```asm
    li   a1, 0x10000000     # the UART
    sb   t0, 0(a1)          # storing to it prints the character
```

In C, device registers are the proper job for `volatile`: it tells the compiler that each read and write matters and must not be removed or merged. Only the kernel can reach those addresses, because it doesn't map them into user programs.

#### How Do You Know It's Done?

- **Polling:** keep asking "ready yet?" It's simple, and fast if the wait is short. Otherwise it wastes the core.
- **Interrupts:** the device taps the processor on the shoulder when it's done. They're ideal for slow or rare events, but each costs a trap. A network card receiving millions of packets per second would drown the machine.
- **Both:** Linux's network code takes one interrupt, then switches to polling while packets keep coming.

#### DMA: Let the Device Carry the Boxes

Copying a megabyte through the processor, a few bytes at a time, would keep it busy for nothing. With **direct memory access (DMA)**, the driver tells the device "here's a buffer at this address, fill it and call me." The device writes to memory on its own, and one interrupt at the end reports completion. Meanwhile, other threads run.

A device that can write anywhere in memory is also a security hazard. An **IOMMU** gives devices their own page tables, so that a faulty or malicious one can reach only the buffers it was given.

#### One Read, Start to Finish

What happens when a program calls `read()` on a file?

1. The program traps into the kernel.
2. The file system works out which blocks hold the data and looks in the **page cache**, the kernel's in-memory copy of recently used file data. If it's there, copy it and return. This is by far the most common case.
3. On a miss, the driver queues a request, and the thread is marked *blocked*. The scheduler runs someone else.
4. The device fetches the data and places it in memory by DMA, then raises an interrupt.
5. The interrupt handler marks the thread *ready*.
6. Some time later the scheduler picks it. The data is copied to the program's buffer, and `read` returns.

Nearly everything in Part 3 happens in those six steps.

#### Two Kinds of Storage

| | Hard disk | Flash SSD |
| :--- | :--- | :--- |
| How | Spinning platters, moving head | Charge trapped in cells; no moving parts |
| Random read | about 10 ms: seek, then wait for rotation | tens to around 100 µs |
| Sequential | a couple hundred MB/s | several GB/s for NVMe drives |
| Quirk | Neighbors are nearly free, jumps are awful | Can't overwrite in place; must erase large blocks first |

A disk at 7,200 rpm turns 120 times a second, so on average you wait half a turn, about 4.2 ms, before the head even sees your data. No software can hurry it.

Flash has the opposite problem. A page must be erased before it's rewritten, and erasing works only on big blocks. So the drive's **flash translation layer** writes new data somewhere else and keeps a map, and cleans up later. That's why SSDs like spare room, and why the **TRIM** command, which tells the drive which blocks are no longer used, helps. **NVMe** is the protocol that lets the system talk to them over PCI Express, with many deep queues instead of one.

> **Try It Yourself (5 mins):** (a) A 7,200 rpm disk has a 9 ms average seek. How many random reads per second can it do? How long for 10,000? (b) The same for an SSD at 80 µs each, one at a time. What if it handles 32 at once? (c) Why did reading a big file for the second time take almost no time?

### 28. File Systems: Names, Blocks and Surviving a Crash

A drive offers a numbered list of blocks. People want `/home/priya/thesis.pdf`. A **file system** connects the two, and its hardest job is staying correct when the power goes out mid-sentence.

#### Inodes: The File Without the Name

In the Unix tradition, each file has an **inode**: a small record with its size, owner, permissions, times, and where its blocks are. The name isn't in there. Names live in **directories**, which are themselves files that contain a list of (name, inode number) pairs.

```mermaid
flowchart LR
    R["Root directory (inode 2)"] -->|"home"| H["Directory (inode 11)"]
    H -->|"notes.txt"| I["Inode 57: size, owner, times, block list"]
    H -->|"same-notes.txt"| I
    I --> D1["Data block 900"]
    I --> D2["Data block 901"]
```

*Figure 12. Two names for one file. Neither is the "real" one. The data is freed when the last name is removed and no program has the file open.*

A few everyday mysteries now make sense:

- **Hard links** are extra names for the same inode. A **symbolic link** is a tiny file that contains a path, so it can dangle.
- **Renaming is instant** within a file system, whatever the size, because only a directory entry changes.
- **You deleted a huge log and got no space back?** Some program still has it open. On Linux or macOS, `lsof +L1` finds such files.
- **"No space left on device" while `df` shows room?** You may be out of inodes. Check with `df -i`.

To list blocks, simple designs use an array of pointers, plus pointers to blocks full of pointers for big files. Newer ones store **extents**: "blocks 9,000 to 9,999," in one entry.

#### The Crash Problem

Appending one block to a file needs three separate writes: mark the block as used in the bitmap, add it to the inode, and write the data. A crash can fall between any two. `code/sims/journal.py` tries every crash point:

```text
No journal, order inode -> bitmap -> data2
  crash after 0 writes: fine, old version
  crash after 1 writes: DANGER: block 2 in use but marked free
  crash after 2 writes: BAD: file contains garbage
  crash after 3 writes: fine, new version
No journal, order data2 -> bitmap -> inode
  crash after 0 writes: fine, old version
  crash after 1 writes: fine, old version
  crash after 2 writes: leak: block 2 lost
  crash after 3 writes: fine, new version
```

A careful order avoids the dangerous states but still leaks. And drives reorder writes too, unless told not to.

#### Journaling and Copy-on-Write

**Journaling** solves it by writing down the plan first. Describe all the changes in a reserved area, then write one small **commit** record. Only then make the changes for real. After a crash, look at the journal: a committed plan is carried out again from the start, and an unfinished one is ignored.

```text
With a journal
  crash after 0 writes, then recovery: fine, old version
  crash after 1 writes, then recovery: fine, old version
  crash after 2 writes, then recovery: fine, new version
  crash after 3 writes, then recovery: fine, new version
  ...
```

Every crash point now gives either the old state or the new one, never a mixture. The cost is writing things twice, so file systems such as ext4 normally journal only the *metadata* (inodes, bitmaps, directories) and take care to write the data first. NTFS, XFS and others also journal.

**Copy-on-write** file systems, such as ZFS, Btrfs and Apple's APFS, never overwrite live data. They write new blocks elsewhere, then switch one pointer at the top. Snapshots come almost free: just keep the old pointer. ZFS and Btrfs also checksum the data, so they can notice silent corruption.

#### Getting It to the Disk, Really

`write()` returns as soon as the data is in the page cache. It may take many seconds to reach the drive. If it matters, call `fsync()`. To replace a file safely, never overwrite it:

1. Write the new contents to a temporary file in the same directory.
2. `fsync` it.
3. `rename` it over the old one. The rename is atomic: everyone sees the old file or the new one, never half of each.
4. `fsync` the directory, if you must be sure that the rename itself survives a crash.

On macOS, `fsync` doesn't force the drive to empty its own cache. Use `fcntl(fd, F_FULLFSYNC)` when you need that.

> **Try It Yourself (6 mins):** (a) Create a file, hard-link it with `ln a b`, and compare `ls -i a b`. Delete `a`. Is the data still there? (b) In the journal simulation, why does crashing after exactly one write give the old version, although the full plan is on disk? (c) Why must the temporary file be in the same file system as the target?

### 29. Boot: From Power Button to Login

When power arrives, RAM is empty and no kernel exists. How does a computer load the program that loads programs? In stages, each just clever enough to find the next. It's named after pulling yourself up by your bootstraps.

1. **Reset.** The processor starts in its most privileged mode, at an address fixed by the hardware. The code there is in read-only memory or flash.
2. **Firmware.** It wakes up the memory controller, checks the hardware and finds a boot device. On PCs, this is **UEFI**.
3. **Boot loader.** It's a small program that can read a file system. It loads the kernel into memory, along with (on Linux) an **initramfs**: a tiny temporary file system with the drivers needed to reach the real one.
4. **Kernel.** It builds page tables, sets its trap handlers, starts the timer and the other cores, finds devices, and mounts the root file system.
5. **The first process.** The kernel starts exactly one user program, with process number 1: **systemd** on most Linux systems, **launchd** on macOS. Everything else descends from it.
6. **Services and login.**

You'll do a miniature version in Part 4: `run_bobbin.py` plays the firmware and the boot loader, and the `boot` code at the top of `bobbin.s` does step 4.

#### A Chain of Trust

If an attacker can replace the kernel, no protection inside it matters. So each stage checks a digital signature on the next before running it. The first link is in hardware and can't be changed.

- **UEFI Secure Boot** on PCs checks the boot loader against keys stored in the firmware. A **TPM** chip can record measurements of each stage, and disk encryption can refuse to unlock if they differ.
- **Macs with Apple silicon** begin in a Boot ROM inside the chip. It leads to a low-level boot loader, then to iBoot, and then to the kernel. A policy file signed by the Secure Enclave says how strict to be, and iBoot also checks the seal on the read-only system volume.
- **Phones** work similarly, usually with fewer choices for the owner.

#### When It Won't Boot

Knowing the stages tells you where to look. The last thing you saw shows how far it got:

| Symptom | Suspect |
| :--- | :--- |
| No lights, no display | Power, memory, firmware |
| "No bootable device" | Boot order, drive, missing boot loader |
| Boot menu appears, then a freeze or panic | Kernel, initramfs, or a driver |
| Text scrolls, then an emergency shell | Root file system, a bad line in `/etc/fstab` |
| Desktop never appears | Graphics driver or a service. Try a text console |

*The "Pro Enough" New User's Guide to Linux* shows how to use a live USB drive to repair a system from outside.

> **Try It Yourself (5 mins):** (a) On Linux, run `systemd-analyze` and `systemd-analyze blame`. Which stage takes longest? On a Mac, run `ps -p 1 -o pid,comm`. (b) Why does Linux need an initramfs if the kernel already contains file system code? (c) Why can't the first link of the chain of trust be stored on the ordinary drive?

## Part 4: Build Thimble and Bobbin

### 30. The Plan: One Small Computer, One Smaller Kernel

Reading about traps is one thing. Watching your own kernel take the processor away from a program that won't give it up is another. In this part you'll build two things:

- **Thimble**, a computer. It has an RV32I processor, 1 MiB of memory, a serial port, a timer, two privilege levels and memory protection, in about 220 lines of Python.
- **Bobbin**, a kernel for it: about 290 lines of RISC-V assembly. It runs several programs at once, protects them from each other, and answers four system calls. (A bobbin winds threads. Sorry.)

Everything is in `code/thimble`. The best way to use this part is to read a section, close the file, and try writing that piece yourself. Then compare.

#### The Memory Map

Software finds hardware by address, so the first design document of any computer is its **memory map**. Thimble borrows addresses from QEMU's `virt` RISC-V board, a widely used virtual machine:

| Address | What's there |
| :--- | :--- |
| `0x00100000` | Power switch: write `0x5555` to turn off |
| `0x02004000` | `mtimecmp`: when to raise the timer interrupt |
| `0x0200BFF8` | `mtime`: a counter that never stops |
| `0x10000000` | Serial port (**UART**): store a byte to print it |
| `0x80000000` | RAM, 1 MiB. Execution starts here |

#### What We're Leaving Out

An honest list, so that you know what's a simplification:

- **No page tables.** Memory protection uses RISC-V's simpler **PMP** (physical memory protection), which is a set of address ranges with permissions. Small embedded chips work this way. Section 20 covered real paging.
- **No supervisor mode.** Bobbin runs in machine mode, the most privileged level.
- **One core, and time counted in instructions.** `mtime` goes up by one per instruction, which makes every run exactly repeatable. Real machines are never that polite.
- **No disk, no keyboard.** Programs are placed in memory before the start.

The rest follows the RISC-V specification: real encodings, real control registers, real trap causes. The port follows QEMU's layout but wasn't tested on QEMU.

#### The Order of Work

```bash
python3 run.py programs/hello.s                     # Sections 31-32: assembler and CPU
python3 timing.py                                   # Section 33: caches and pipelines
python3 test_thimble.py                             # Section 34: traps, among others
python3 run_bobbin.py 300 spinner primes rogue      # Section 35: the kernel
```

> **Try It Yourself (4 mins):** (a) RAM is 1 MiB starting at `0x80000000`. What's the last valid byte address? (b) Bobbin gives program $n$ the 64 KiB starting at `0x80010000 + n × 0x10000`. How many programs would fit in RAM? (The kernel's table has room for eight.) (c) Why is it useful for debugging that time is counted in instructions?

### 31. An Assembler in Two Passes

You could write programs as hex by hand, as in Section 6. You'd do it once.

An assembler has one interesting problem. In `beqz t0, done`, the label `done` may appear *later* in the file, so its address isn't known yet. The classic answer is to read the program twice:

1. **Pass one** works out how big everything is and records the address of each label.
2. **Pass two** produces the bytes, looking labels up as needed.

That only works if pass one knows the size of every instruction without knowing label values. All ours are 4 bytes, and each pseudo-instruction always expands to the same number of real ones. (x86 assemblers have it harder: a jump may be 2 or 5 bytes, depending on the distance, which depends on the sizes of other jumps.)

#### Packing the Fields

Each format gets a small function that shifts and ORs the fields from Figure 3:

```python
def enc_r(f7, rs2, rs1, f3, rd, op):
    return f7 << 25 | rs2 << 20 | rs1 << 15 | f3 << 12 | rd << 7 | op

def enc_i(imm, rs1, f3, rd, op):
    check(imm, -2048, 2047, "immediate")
    return (imm & 0xFFF) << 20 | rs1 << 15 | f3 << 12 | rd << 7 | op

def enc_b(off, rs2, rs1, f3):
    check(off, -4096, 4094, "branch offset")
    o = off & 0x1FFF
    return ((o >> 12 & 1) << 31 | (o >> 5 & 63) << 25 | rs2 << 20 | rs1 << 15 | f3 << 12
            | (o >> 1 & 15) << 8 | (o >> 11 & 1) << 7 | 0x63)
```

The `check` calls matter more than they look. Without them, `addi a0, a0, 5000` would silently lose its top bits and become some other number. An assembler that produces wrong code quietly is worse than no assembler.

The instruction tables are plain dictionaries, so adding an instruction is usually one line:

```python
R_TYPE = {"add": (0, 0), "sub": (0, 0x20), "sll": (1, 0), "slt": (2, 0), "sltu": (3, 0),
          "xor": (4, 0), "srl": (5, 0), "sra": (5, 0x20), "or": (6, 0), "and": (7, 0)}
```

#### The Listing

Run it on `hello.s` and read the output next to the source. A part of it:

```text
80000010: 00054283  lbu t0, 0(a0)
80000014: 00028863  beq t0, x0, done
80000018: 00558023  sb t0, 0(a1)
8000001c: 00150513  addi a0, a0, 1
80000020: ff1ff06f  jal x0, loop
```

Branches hold *distances*, not addresses. The `beq` at `...14` jumps to `...24`, so it stores +16. The `jal` at `...20` goes back to `...10`, so it stores −16. That means the code works wherever it's loaded, as long as it moves as a unit.

#### How Do You Know It's Right?

Don't trust a tool because it runs. Compare it with somebody else's. The tests in this repository feed 3,000 random instructions, plus a handful of system ones, to both our assembler and LLVM's. The bytes were identical. The command is in the next section.

> **Try It Yourself (8 mins):** (a) Verify by hand that the `beq` at `0x80000014` encodes an offset of +16. (b) What does the assembler say for `addi a0, a0, 5000`? (c) Add the pseudo-instruction `bgez`'s missing sibling `blez rs, label` (branch if less than or equal to zero) to `expand`. Which real instruction does it become?

### 32. The Processor: Fetch, Decode, Execute, Repeat

A processor is a loop. Here's Thimble's, nearly whole:

```python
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
```

Ignore the timer lines until Section 34. The heart is three steps: read the instruction at `pc`, execute it, and set the new `pc`. Setting `x[0]` back to zero after each step is the software version of a register that ignores writes.

Look at how `Trap` works. When anything goes wrong deep inside `execute`, it raises a Python exception, and the instruction is abandoned before `pc` moves. So the saved address points at the *guilty instruction*. That's Section 11's precise exception, for free.

#### Decoding

The fields never move, so extract them all up front:

```python
        op, rd, f3 = inst & 0x7F, inst >> 7 & 31, inst >> 12 & 7
        rs1, rs2, f7 = inst >> 15 & 31, inst >> 20 & 31, inst >> 25
        a, b = x[rs1], x[rs2]
        imm_i = sext(inst >> 20, 12)
        next_pc = pc + 4 & M32
```

Two helpers do quiet but essential work. Python's integers never overflow, so `& M32` cuts results to 32 bits. And `sext` extends a sign:

```python
def sext(x, bits):                                  # sign-extend the low `bits` bits
    x &= (1 << bits) - 1
    return x - (1 << bits) if x >> (bits - 1) else x
```

Most emulator bugs come from one of those two: a missing mask or a missing sign. The ALU is where signs matter most. `slt` and `sltu` compare the same bits and can give opposite answers:

```python
        if f3 == 2: return int(signed(a) < signed(b))
        if f3 == 3: return int(a < b)
```

With `a = 0xFFFFFFFF` and `b = 1`, the first sees −1 < 1, true. The second sees about four billion < 1, false.

#### Branches

One line covers all six:

```python
            less = signed(a) < signed(b) if f3 < 6 else a < b
            taken = (a == b if f3 < 4 else less) != (f3 & 1)
```

The lowest bit of `funct3` means "opposite," which is how `bne` relates to `beq` and `bge` to `blt`. The designers planned it that way so that hardware needs one comparison and an XOR.

#### Testing Against a Stranger

Hand-written tests check what you thought of. To catch the rest, run random instructions on your machine and on an independent one, from the same starting state, and compare every register. The optional cross-check does this with the Unicorn emulator, and also runs a C program compiled for RV32I:

```bash
uv run --no-project --with unicorn --with ziglang python test_thimble.py --cross
```

```text
ok   20000 random instructions match Unicorn
ok   3006 instructions assemble to the same bytes as LLVM's assembler
ok   C compiled for RV32I ran 23727 instructions and found 4 six-queens solutions
```

The last line deserves a moment. A real compiler's output, for a real instruction set, runs correctly on a processor that fits on a few printed pages. That's the power of a contract.

(It downloads about 110 MB of tools into a temporary environment. The basic tests, `python3 test_thimble.py`, need nothing.)

> **Try It Yourself (10 mins):** (a) Write a program that computes the sum of 1 to 100, and look at `m.x[10]` from Python. (b) Break something on purpose: remove the `sext` from the load line, then run `test_thimble.py`. Which test notices? (c) RISC-V's M extension adds `mul` with opcode `0x33`, funct3 0 and funct7 1. Add it to the assembler and the processor.

### 33. A Cache You Can Watch

Thimble's memory answers instantly, so there's nothing to speed up. But a cache's *behavior* depends only on addresses, so you can model that alone. `cache.py` stores tags and no data:

```python
    def access(self, addr, write=False):
        """Look up one address; returns True on a hit."""
        tag, index, _ = self.split(addr)
        ways = self.sets[index]
        for entry in ways:
            if entry[0] == tag:
                ways.remove(entry)
                ways.append([tag, entry[1] or write])            # now the most recently used
                self.hits += 1
                return True
        self.misses += 1
        if len(ways) == self.ways:
            self.writebacks += ways.pop(0)[1]                    # evict the oldest
        ways.append([tag, write])
        return False
```

Each set is a list ordered from oldest to newest. A hit moves the entry to the end. A miss in a full set drops the front one, and if it was dirty, that counts as a write-back. That's all of Section 13 in 15 lines.

To connect it, the processor calls an optional `watch` function on every fetch, load, store and branch. `timing.py` passes each address to a cache and each branch to a predictor, then adds up cycles. The emulator doesn't know or care. That separation of *what happens* from *how long it takes* is how many serious architecture simulators are organized too.

#### Predict, Then Run

The matrix program from Section 14 has 64 × 64 words, so 16 KiB, against a 1 KiB cache with 16-byte lines. Before running anything, reason it out:

- **By rows:** four words per line, visited one after another. One miss, then three hits: a 25% miss rate.
- **By columns:** each step moves 256 bytes, and so 16 lines ahead. With 32 sets, that visits just two different sets, over and over. Two sets with two ways hold 4 lines, and a column needs 64. Everything is evicted long before it's used again: 100%.

The simulator agreed exactly. When a prediction and a simulation agree, you understand something. When they don't, you're about to learn something.

Now the interesting question: would a bigger cache fix the columns? Double it to 2 KiB and there are 64 sets, so a column visits four of them, with room for 8 lines. Still 100%. You'd need room for all 64 lines *in the sets the column actually visits*. More ways help as much as more size. Changing the loop order costs nothing at all.

> **Try It Yourself (10 mins):** (a) How big would a two-way cache with 16-byte lines have to be for the column walk to reach 25%? Reason first, then test. (b) Keep 1 KiB and make it fully associative (`ways=64`). Does the column walk improve? (c) Give the matrix rows of 260 bytes instead of 256 by changing the steps and the space reserved. What happens to the column walk in the same 1 KiB cache, and why?

### 34. Traps, a Timer and a Fence

So far Thimble runs one program that can do anything. Three additions turn it into a machine an operating system can live on.

#### Taking a Trap

Section 18 listed the steps. Here they are as code:

```python
    def enter_trap(self, cause, tval):
        c, status = self.csr, self.csr[MSTATUS]
        c[MEPC], c[MCAUSE], c[MTVAL] = self.pc, cause, tval & M32
        status &= ~(MPP | MPIE)
        status |= self.mode << 11 | (MPIE if c[MSTATUS] & MIE else 0)
        c[MSTATUS] = status & ~MIE                  # interrupts off inside the handler
        self.mode, self.pc = MACHINE, c[MTVEC] & ~3
```

`mstatus` holds a tiny two-entry memory: the current interrupt-enable bit (`MIE`) and the previous one (`MPIE`), plus the previous privilege level (`MPP`). A trap pushes, and `mret` pops. Interrupts must be off on arrival, because a second trap before the first has saved `mepc` would overwrite it, and the way back would be lost.

The causes you'll meet:

| `mcause` | Meaning | `mtval` holds |
| :--- | :--- | :--- |
| 0 | Misaligned jump target | the address |
| 1 | Instruction fetch not allowed | the address |
| 2 | Illegal instruction | the instruction |
| 3 | Breakpoint (`ebreak`) | the address |
| 4 / 6 | Misaligned load / store | the address |
| 5 / 7 | Load / store not allowed | the address |
| 8 / 11 | `ecall` from user / machine mode | 0 |
| `0x80000007` | Timer interrupt (top bit means "interrupt") | 0 |

#### The Timer

It's two numbers. `mtime` counts up. When it reaches `mtimecmp`, the interrupt is pending until software moves `mtimecmp` into the future. In user mode an enabled machine interrupt is *always* taken. The program can't mask it, because `mstatus` is out of its reach.

#### The Fence

Before each user-mode access, the processor checks the PMP:

```python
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
```

Each entry covers the range from the previous entry's address up to its own, and has read, write and execute permissions. Bobbin uses two: entry 0 says "nothing below the program," and entry 1 says "read, write and execute from there to its top." Above that no entry matches, so access is refused.

Since the UART and the power switch lie outside the fence, a user program can't print or power off by itself. It has to ask.

#### Prove That It Holds

`programs/snoop.s` tries to turn off interrupts by writing to `mstatus` from user mode:

```text
$ python3 run_bobbin.py 300 snoop

[bobbin] killed: pid 0, cause 2, address 0x30029073
[bobbin] nothing left to run, powering off

(805 ticks)
```

Cause 2 is an illegal instruction, and here "address" is really the instruction itself: `0x30029073`. Decode it with Section 6's method and you'll find `csrrw x0, mstatus, t0`. Privileged instructions aren't hidden from user mode. They just don't work there.

> **Try It Yourself (8 mins):** (a) Decode `0x30029073` by hand: opcode, rd, funct3, rs1 and the 12-bit CSR number. (b) A user program runs `lw t0, 1(sp)`. Which cause results? (c) Why would it be a disaster if the trap saved `pc` but the processor stayed in user mode for one more instruction?

### 35. Bobbin: A Kernel in 290 Lines

Now the software side. Bobbin has to boot, catch every trap, answer system calls, switch between programs, and clean up after crashes.

#### Booting

Bobbin starts with two numbers from the loader: how many programs there are, and how long a time slice lasts. It fills in one **process control block** per program (256 bytes, holding 32 saved words plus state and limits), points `mtvec` at its trap handler, enables the timer interrupt, and starts program 0.

#### Saving Everything, With Nothing to Stand On

When a trap arrives, all 31 registers belong to the interrupted program. The kernel can't touch any of them without destroying something. But it needs at least one to hold an address to save them *to*. That chicken-and-egg problem is what the `mscratch` register is for:

```asm
trap:
    csrrw t6, mscratch, t6      # t6 = this process's PCB; its own t6 is parked in mscratch
    sw   x1, 4(t6)
    sw   x2, 8(t6)
    ...
    sw   x30, 120(t6)
    csrr t0, mscratch
    sw   t0, 124(t6)            # finally, the program's own t6
    csrr t0, mepc
    sw   t0, 0(t6)              # and where it was
```

One instruction swaps two registers. While a program runs, `mscratch` quietly holds the address of its PCB. This is the most delicate code in any kernel. Get one offset wrong and programs fail in bizarre ways, much later.

#### Sorting the Mail

```asm
    csrr s1, mcause
    bltz s1, schedule           # top bit set: the timer went off
    li   t0, 8
    bne  s1, t0, kill           # not a system call either: the program did something bad
```

Three destinations: the timer, a system call, or a crime. The number in `a7` selects among the system calls: 1 is `write`, 2 `exit`, 3 `yield` and 4 `getpid`. `yield` needs no code of its own. It jumps to the scheduler.

There's one classic trap for kernel writers. For an `ecall`, the saved `pc` points *at* the `ecall`. Return there and it runs again, forever. So the kernel adds 4 first. After an interrupt it must not, because that instruction hasn't run yet.

#### Choosing and Leaving

The scheduler is round robin: walk the table from the current PCB, wrap at the end, and take the first that's ready. Then `run` moves the memory fence around the chosen program, sets the alarm one slice ahead, loads all 31 registers from its PCB, and executes `mret`. The kernel arrived from one program and leaves into another.

#### Three Programs Walk onto a Chip

- `spinner` prints a dot, burns time in a loop, and never yields. Selfish, but legal.
- `primes` works out primes by repeated subtraction and prints them.
- `rogue` first asks the kernel to print the kernel's own memory, then tries to overwrite it.

With the timer off (slice 0), Bobbin is **cooperative**: a program runs until it exits or yields.

```text
$ python3 run_bobbin.py 0 spinner primes rogue
......
[bobbin] exited: pid 0
02 03 05 07 11 13 17 19 23 29 31 37 41 43 47 53 59 
[bobbin] exited: pid 1
(denied) 
[bobbin] killed: pid 2, cause 7, address 0x80000000
[bobbin] nothing left to run, powering off

(17051 ticks)
```

Everyone waits for the spinner. If it looped forever, nothing else would ever run. Now with an alarm every 300 instructions:

```text
$ python3 run_bobbin.py 300 spinner primes rogue
.02 03 (denied) 
[bobbin] killed: pid 2, cause 7, address 0x80000000
05 07 .11 13 17 19 .23 .29 31 ..37 41 
[bobbin] exited: pid 0
43 47 53 59 
[bobbin] exited: pid 1
[bobbin] nothing left to run, powering off

(23804 ticks)
```

The dots and primes interleave, although neither program contains a single line about sharing. The rogue's `write` was refused, its direct store trapped (cause 7: store not allowed), and it was removed. The others never noticed, and every prime is correct.

![A timeline of the first 6,000 ticks. The spinner, primes and rogue programs take turns, with a stretch of kernel time between each. The rogue program appears briefly near tick 1,000 and is then killed.](figures/bobbin.svg)

*Figure 13. The start of that run, recorded from the simulator. Between any two user programs there's always some kernel time.*

#### The Price of Sharing

The preemptive run took 23,804 ticks against 17,051. Each timer switch costs Bobbin about 110 instructions, and at a slice of 300 that's a heavy tax. Measured over several slices:

| Slice (ticks) | Total ticks | Share spent in the kernel |
| ---: | ---: | ---: |
| 150 | 32,374 | 60% |
| 300 | 23,804 | 46% |
| 1,000 | 18,819 | 32% |
| 3,000 | 17,542 | 27% |
| none | 17,051 | 25% |

(The 25% floor is system calls and messages.) At a slice of 40 the system never finishes at all: the alarm goes off while the kernel is still restoring registers, so the program is interrupted before it executes one instruction. That's Section 23's trade-off, in your own kernel.

> [!TIP]
> **Debugging a kernel:** print from Python, not from the kernel. Add `print(hex(m.pc), m.mode, hex(m.csr[0x342]))` when `m.mode` changes and you have a complete trace of every trap. Being able to stop the universe is the great luxury of an emulator.

> **Try It Yourself (15 mins):** (a) Run `primes primes`. The output is `02 03 02 03 05 05 ...`. Each program keeps text in its own memory at the same offset, so why don't they mix? (b) Add system call 5, `sleep(ticks)`. What new information does the PCB need, and what must the scheduler do when everyone is asleep? (c) The kernel forgets to restore `x18`. Which of the three programs would misbehave? (d) `sys_write` runs with interrupts off. What could a program do to hog the machine that way?

### 36. The Real Machine: Lines, Strides and Faults

Thimble shows the logic. Now see the same effects in silicon. The programs are in `code/c`. Build and run them all:

```bash
cd code/c && make && make run
```

Before you read any numbers, some rules for honest measurement:

- **Repeat and take the best.** Interference from other programs can only slow you down, so the minimum is the cleanest figure. `bestof.py` automates it.
- **Turn on optimization,** then make sure the compiler didn't delete your experiment.
- **Name the machine.** These are from an M5 Max running macOS 27. Other jobs were running on it at the time, so each timing is the best of 12 rounds, and the busiest effects may be a little overstated.
- **Yours will differ.** Look for the same *shapes*, at different places.

#### The Memory Mountain

`latency.c` builds a chain of pointers in random order through a block of memory, then follows it. Each load needs the previous one's answer, so neither prediction nor parallelism can help.

![A line chart of nanoseconds per load against data size, both on logarithmic scales. Loads take under one nanosecond up to 128 kilobytes, a few nanoseconds up to a few megabytes, and around a hundred nanoseconds beyond the 16 megabyte L2 size.](figures/mountain.svg)

*Figure 14. Load latency on an M5 Max. Dashed lines mark the cache sizes the system reports for the faster cores.*

Read it from left to right, like a cross-section of the memory system:

- **Up to 128 KB: 0.7 ns.** Everything fits in the L1 cache, and the line is perfectly flat. The step after it is exactly where the reported L1 size says it should be.
- **256 KB to a few MB: about 3 to 8 ns.** This is L2. It drifts upward instead of staying flat, probably because more pages are in play than the fastest TLB can cover.
- **Around 16 MB: a steep climb.** The data no longer fits in L2, or in the share of it that this program can hold on to.
- **Beyond that: around 110 ns.** That's the trip to DRAM. It's about 160 times slower than L1, from the same line of C.

With the chain laid out *in order* instead of shuffled, 256 MB took under 9 ns per load in a quick test. It's the same memory and the same number of loads, but now the prefetcher can see what's coming.

#### Strides

`stride.c` walks through 256 MiB, touching one integer every so many bytes:

```text
  stride   ns/touch
       4       0.25
       8       0.25
      16       0.26
      32       0.44
      64       0.82
     128       1.87
     256       3.87
     512       4.50
    1024       3.65
    2048       4.15
    4096       4.10
```

Up to 16 bytes, the cost per touch is flat: many touches share each line, and the core itself is the limit. Then it climbs, because each doubling means fewer touches to share the cost of a line. From about 256 bytes on, it stops growing. Every touch already needs a new line, and skipping further can't make it worse. In exchange for one byte or for a hundred, the memory system delivers the same whole line.

#### Rows and Columns

```text
rows        3.4 ms
columns   225.2 ms  (same answer: yes)
```

The columns are 66 times slower. Three effects stack up:

1. Every step down a column needs a different cache line.
2. The compiler can use vector instructions for the row version, adding several numbers at once, but not for the columns.
3. $N$ is 8,192, so rows are exactly 32 KB apart, and the elements of a column crowd into a few cache sets. That's the power-of-two trap from Section 13. Part (c) of the exercise lets you see how much it contributes.

#### False Sharing and Page Faults, Again

You saw these numbers in Sections 15 and 21. Run them yourself now, and ask of each: what's the machine being made to wait for?

- **False sharing:** a cache line traveling between two cores.
- **Page faults:** the kernel, finding and clearing a page. On this machine that's about 0.65 µs per 16 KB page, and most programs pay it without ever knowing.

#### What the Exercise Teaches

Not one of these programs did different *arithmetic* in its fast and slow versions. Every difference came from where the data was and in what order it was touched. The usual advice to improve the algorithm first is right. But after that, the biggest win is usually in the data layout, not in clever instructions.

> **Try It Yourself (15 mins):** (a) Run `latency` on your machine and mark the steps. Do they match the cache sizes your system reports? (b) In `latency.c`, change the shuffle so that the chain goes through memory in order. What happens to the big sizes, and why? (c) In `matrix.c`, change `N` from 8192 to 8200. Compare the column time *per element* before and after. What does Section 13 predict?

## Part 5: Out in the World

### 37. Linux, macOS and Windows: Three Answers to the Same Questions

All three do what Bobbin does, times ten thousand: privilege levels, preemption, virtual memory, system calls, files. They differ in history and taste.

| | Linux | macOS | Windows |
| :--- | :--- | :--- | :--- |
| Kernel | Linux: monolithic, with loadable modules | **XNU**: Mach plus a large BSD layer, called hybrid | **NT**: layered, often called hybrid |
| Source | Open (GPLv2) | Kernel source published by Apple; most of the system is closed | Closed |
| Ancestry | A new kernel in the Unix style, 1991 | Mach and BSD, by way of NeXTSTEP | New design, first shipped in 1993 |
| Runs on | Nearly everything | Apple silicon only, since macOS 27 | x86-64 and Arm64 PCs |
| New process | `fork`/`clone`, `exec` | `fork`, `exec`, `posix_spawn` | `CreateProcess` |
| Programs are | ELF files | Mach-O files | PE files |
| Stable interface | The system calls themselves | The system libraries | The Win32 and related DLLs |
| Main file systems | ext4, XFS, Btrfs | APFS | NTFS, ReFS |
| Drivers | Mostly in the kernel, shipped with it | Moving out of the kernel (DriverKit) | Kernel and user-mode frameworks |
| First process | systemd, usually | launchd | System, then the Session Manager |

#### A Little Character

**Linux** is the one you'll meet on servers, in the cloud, in containers, on Android and in embedded devices. A new version comes out roughly every nine or ten weeks. In December 2026 the newest is 7.4, and some earlier versions get years of support as **longterm** releases. It's also the easiest to study: you can read any line of it, and `/proc` and `/sys` expose its insides as files. Rust has been an official part of the kernel, alongside C, since support stopped being labeled experimental in version 7.0.

**macOS** shares its kernel with iOS. Mach contributes tasks, threads, virtual memory and message passing. BSD contributes processes, files, networking and the familiar Unix interface. In practice the two live together in one kernel address space, so it isn't a true microkernel. Recent versions focus on limiting what even the kernel can do: a separate, more privileged monitor guards the page tables on newer Macs.

**Windows NT** was designed with a clear internal structure: an *executive* of services for processes, memory, I/O and security, above a small kernel, above a hardware abstraction layer. Nearly everything is an **object** with a handle and an access control list, and I/O was asynchronous from the start. The current annual release is Windows 11 version 26H2. With **WSL 2**, Windows runs a real Linux kernel in a light virtual machine.

#### What Carries Over

Ideas move easily. All three have a page cache, copy-on-write, memory-mapped files, thread pools, an efficient "tell me when any of these is ready" call (`epoll` and `io_uring`, `kqueue`, I/O completion ports), and sandboxing. Learn one deeply and the others become a matter of vocabulary.

Which one is best? For servers and learning, Linux, without much argument. For your desk, use whichever runs your tools and annoys you least.

> **Try It Yourself (6 mins):** Find your own kernel. Run `uname -a` on Linux or macOS, or `ver` in a Windows command prompt. Then find the equivalent of "list my processes with their memory use" on your system, and identify the resident set column. Does the sum over all processes exceed your RAM? If so, how can that be?

### 38. Walls Within Walls: Security, Containers and VMs

The kernel's border protects programs from each other. But by default, on a classic Unix system, *every program you run can do everything you can*. A game can read your tax files. Modern systems add more walls.

#### Users, Then Finer Pieces

- **Users and permissions** answer "whose file is this?" Permission bits and access control lists are the original wall.
- **Splitting root.** Linux **capabilities** break the all-powerful user into a few dozen powers. A web server that only needs a low port number can have just that.
- **Mandatory policies.** SELinux and AppArmor on Linux, and System Integrity Protection on macOS, enforce rules that even an administrator's process can't casually override.
- **Sandboxes.** An app declares what it needs and gets nothing else. Phone apps, browser tabs and Mac App Store apps all work this way. Linux programs can use **seccomp** to give up system calls they'll never need. That shrinks the target, since every system call is a door into the kernel.

The common principle is **least privilege**: give each piece only what its job requires.

#### Making Memory Bugs Harder to Exploit

If an attacker finds an overflow, several defenses stand in the way. **No-execute** pages prevent running injected data as code. **ASLR** (address space layout randomization) moves things around on each run, so addresses can't be guessed. **Stack canaries** detect overwritten return addresses. Newer processors help directly: Arm's pointer authentication signs return addresses, and memory tagging can catch many stray accesses. These raise the cost of an attack. Memory-safe languages remove much of the cause.

#### Containers and Virtual Machines

People mix these up. The question to ask is: **how many kernels are there?**

| | Container | Virtual machine |
| :--- | :--- | :--- |
| Kernels | One, shared with the host | One per machine |
| The wall is | The kernel's own bookkeeping | Processor privilege levels and a hypervisor |
| Starts in | Well under a second, usually | Seconds; less for stripped-down ones |
| Overhead | Very small | Small, plus memory for each guest's own system |
| A kernel bug in the host | Can break all of them | Much harder to reach |

A Linux **container** is an ordinary process with a restricted view. **Namespaces** change what it can see (its own process list, network, files), and **cgroups** limit what it can use (CPU, memory). Bobbin's `getpid` could lie to a program in two lines. That's a namespace.

A **virtual machine** runs a whole kernel in a level that *believes* it's in charge. Hardware support adds a privilege level underneath for the **hypervisor**, and a second set of page tables that translate the guest's "physical" addresses into real ones.

*The "Pro Enough" Guide to VMs, Docker & Kubernetes* covers both properly, starting with its Section 4 on hardware virtualization and Section 13 on what a container really is. If you run code you don't trust, use a VM, or a container inside one.

> [!WARNING]
> Explore security features only on systems you own or have written permission to test. Curiosity isn't a legal defense.

> **Try It Yourself (5 mins):** (a) For each, say which wall you'd use: a plugin from an unknown author, two services from your own team, a database process that never needs the network. (b) Why does running `uname -r` in a container print the *host's* kernel version? (c) Run any small program twice that prints the address of a local variable. Do the addresses change? Which defense is that?

### 39. Ask the Machine: Counters and Profilers

Guessing at performance is a national sport among programmers, and most of us lose. The hardware will tell you if you ask.

#### Start with Four Numbers

Run `time ./program` and compare:

- **real:** elapsed time.
- **user:** processor time in your code.
- **sys:** processor time in the kernel for you.

| Pattern | Reading |
| :--- | :--- |
| user ≈ real | Busy computing on one core. Profile the code |
| user + sys much less than real | *Waiting*: disk, network, locks, sleep. A CPU profiler won't help |
| user much more than real | Several cores at work |
| sys is large | Too many system calls or page faults |

The fourth number is **peak memory**. Use `/usr/bin/time -v` on Linux or `/usr/bin/time -l` on macOS. The macOS version also prints instructions retired and cycles elapsed on Apple silicon. Divide them and you have IPC with no extra tools.

#### Sampling: Where Does the Time Go?

A **sampling profiler** interrupts the program about a thousand times a second and notes where it was. Functions that show up often are where the time goes. On Linux:

```bash
perf record -g ./program      # collect samples with call stacks
perf report                   # browse the result
```

On macOS, use Instruments (part of Xcode) with the Time Profiler template, or `sample <pid>` for a quick look. On Windows, use Windows Performance Recorder and Analyzer, or Visual Studio's profiler. A **flame graph** turns the samples into a picture: width is time, height is call depth. Look for wide plateaus.

#### Counters: Why Is It Slow?

Processors contain **performance counters** that count events: cycles, instructions, cache misses, branch misses. On Linux:

```bash
perf stat -e cycles,instructions,cache-misses,branches,branch-misses ./program
```

| What you see | What it suggests | What to try |
| :--- | :--- | :--- |
| IPC of 2 or more | The core is happily busy | Do less work: a better algorithm, vector instructions |
| IPC well under 1, many cache misses | Waiting for memory | Order of access, smaller data, blocking |
| Branch misses above a few percent | Unpredictable decisions | Sort, or restructure; let the compiler use selects |
| Many page faults | Touching new memory constantly | Reuse buffers |
| Many context switches | Waiting or fighting over locks | Fewer or shorter critical sections |

Counters are limited in virtual machines and containers, so `perf` may say "not supported" in the cloud. That's a policy, not a fault.

#### The Loop That Works

1. Decide on a number that matters, and measure it.
2. Profile. Find the biggest piece.
3. Make *one* change, for a stated reason.
4. Measure again. Keep it or undo it.
5. Stop when it's fast enough.

> [!CAUTION]
> **Benchmarks lie by default.** Laptops change clock speed with heat and battery, the first run fills caches, and other programs interfere. Run several times, report the spread as well as the best, and be suspicious of any improvement smaller than the noise.

> **Try It Yourself (8 mins):** (a) Run `/usr/bin/time -l` (macOS) or `perf stat` (Linux) on `bin/matrix` and `bin/branches`. Which has the lower IPC? (b) A program shows real 10.0 s, user 0.8 s, sys 0.3 s. Is a faster processor likely to help? What would you check? (c) Two versions take 1.00, 1.04, 0.99 s and 0.97, 1.03, 1.00 s. Is the second one faster?

### 40. It Crashed, Hung or Crawled, Now What?

Something's wrong. Don't change anything yet. First work out *which kind* of wrong, because each has its own first question.

```mermaid
flowchart TD
    S["Something is wrong"] --> Q1{"Is the process gone?"}
    Q1 -->|"yes"| C["CRASHED: read the signal, get a stack trace"]
    Q1 -->|"no"| Q2{"Is it using CPU?"}
    Q2 -->|"none"| H["HUNG: what is it waiting for?"]
    Q2 -->|"yes"| Q3{"Is it making progress?"}
    Q3 -->|"no"| L["LOOPING: sample it twice"]
    Q3 -->|"yes, slowly"| W["CRAWLING: CPU, memory, disk or lock?"]
```

*Figure 15. Four different problems that all get reported as "it's broken."*

#### It Crashed

The message is a statement from the hardware or kernel. Translate it:

| Message | Cause | Look for |
| :--- | :--- | :--- |
| Segmentation fault (`SIGSEGV`) | Page not mapped, or not allowed | Null pointer (address near 0), use after free, runaway recursion |
| Bus error (`SIGBUS`) | Address valid but can't be served | Mapped file that got shorter, misalignment; on macOS also some protection faults |
| Illegal instruction (`SIGILL`) | Not an instruction this chip knows | Built for a newer processor, or a deliberate compiler trap |
| Trace trap (`SIGTRAP`) | Breakpoint or built-in check | A failed runtime check, common in Swift |
| Aborted (`SIGABRT`) | The program stopped itself | An `assert`, or the allocator found corruption. Read the line above |
| Floating point exception (`SIGFPE`) | Usually *integer* division by zero | Any `/` or `%` |
| Killed (`SIGKILL`) | Somebody else killed it | The OOM killer: check `dmesg` on Linux |

Then get a stack trace. Run it in `lldb` or `gdb`, type `run`, and after the crash `bt`. If it isn't obvious, rebuild with `-g -fsanitize=address,undefined` and run again. That often names the exact line and the earlier mistake.

An exit status over 128 in a shell means "killed by signal," with the number added: 139 is $128 + 11$, a segmentation fault, and 137 is $128 + 9$, killed.

#### It Hangs

A process with 0% CPU is blocked. Ask what for:

- **A lock.** Attach a debugger (`gdb -p <pid>` or `lldb -p <pid>`) and print every thread's stack: `thread apply all bt` in gdb, `bt all` in lldb. Two threads both waiting inside a lock call is a deadlock until proven otherwise. Fix the order (Section 25).
- **Input or network.** On Linux, `strace -p <pid>` shows the call it's stuck in. Stuck in `read` on descriptor 0? It's waiting for *you*. Always set timeouts on network calls.
- **A lost wakeup.** One thread sleeps on a condition variable that nobody will signal. Check that the wait is in a `while` loop and that the shared state changes under the lock.
- **Can't be killed, even with `kill -9`?** In state `D` on Linux, it's waiting inside the kernel, usually for a disk or network mount. Fix the device.

100% CPU with no progress is an endless loop or a livelock. Sample the stack a few times. What's always there is the culprit.

#### It Crawls

Look at the whole machine before your code. Something else may be hogging it.

1. **Memory first.** Is it swapping? Look at `free -h` and `vmstat 1` on Linux, or memory pressure in Activity Monitor. A thrashing machine makes everything slow, and no code change helps.
2. **CPU or waiting?** Use `time`, as in Section 39.
3. **Waiting on disk?** `iostat -x 1` on Linux, Activity Monitor's Disk tab, or Resource Monitor on Windows. Many small reads? Batch them.
4. **Computing?** Profile, and look at the widest piece.
5. **Slower with more threads?** Suspect lock contention, then false sharing.
6. **Slow only at certain sizes?** A cache boundary, or a power-of-two conflict (Section 13).
7. **Was it fast last week?** Look for what changed: data size, a library, an update. `git bisect` finds the commit.

#### It's Wrong Only Sometimes

That's usually timing or uninitialized memory. Run ThreadSanitizer, then AddressSanitizer. Run it a thousand times in a loop, on a loaded machine. If it fails on Arm but not on x86, suspect memory ordering (Section 16). If adding a `print` makes it go away, it's a race, and it isn't fixed.

#### Habits That Save Hours

- **Reproduce it first,** with the smallest input that fails.
- **Change one thing at a time,** and write down what you tried.
- **Suspect your code before the compiler, the compiler before the kernel, and the kernel before the processor.** The order of likelihood is steep.
- **Read the actual message.** All of it.

#### You're Pro Enough Now

You started with a switch, built an adder and a register from it, and ended with a kernel that takes the processor away from programs that won't share. Along the way you worked a cache by hand, scheduled three jobs, walked a page table, and measured the real thing. None of the layers is magic. Each makes a promise and works hard to keep it.

Where next? *The "Pro Enough" Guide to Compiler Design* covers the layer just above, *Modern GPU Design* a very different kind of processor, *Reverse Engineering* the art of reading what's already compiled, and *Embedded Electronics* the place where you *are* the operating system. If Bobbin was fun, look at MIT's xv6, a complete small Unix for RISC-V. You'll recognize more of it than you expect.

> **Try It Yourself (6 mins):** Diagnose each in one sentence and name your first command. (a) A program exits with status 137 on a small cloud server. (b) A web service stops answering; it uses 0% CPU and has 200 threads. (c) A program runs 20 times slower than yesterday, and the disk light is always on. (d) A test fails about once in 500 runs, never under the debugger.

## Appendix A: The "Pro Enough" Computer Architecture & OS Cheat Sheet

### Formulas

| To find | Use | Example |
| :--- | :--- | :--- |
| Run time | instructions × CPI ÷ clock rate | $10^9 \times 0.6 / 4\ \text{GHz} = 0.15$ s |
| Speedup of a part (Amdahl) | $1/((1-p) + p/s)$ | $p=0.2$, $s=10$: 1.22 |
| Average memory access time | hit time + miss rate × penalty | $4 + 0.05 \times 74 = 7.7$ cycles |
| Real CPI | base + stalls per instruction | $0.4 + 0.2 \times 0.03 \times 15 = 0.49$ |
| Number of cache sets | size ÷ (line × ways) | 32 KiB ÷ (64 × 8) = 64 |
| Offset / index bits | $\log_2$ line / $\log_2$ sets | 6 / 6 |
| TLB reach | entries × page size | 2,000 × 4 KiB ≈ 8 MB |
| Requests in flight (Little) | bandwidth × latency ÷ line | 96 GB/s × 100 ns ÷ 64 = 150 |
| Average disk rotation wait | half a turn | 7,200 rpm: 4.2 ms |
| Switching overhead | switch ÷ (switch + slice) | 5 µs and 50 µs: 9% |

### Numbers Worth Remembering

| Thing | Rough size |
| :--- | :--- |
| One cycle at 4 GHz | 0.25 ns |
| L1 / L2 / DRAM load | 1 / 5 / 100 ns |
| Branch misprediction | 10–20 cycles |
| System call | around 100 ns and up |
| Context switch | about a microsecond or more, plus cold caches |
| SSD random read | tens to about 100 µs |
| Disk random read | about 10 ms |
| Cache line | 64 bytes (128 on Apple silicon) |
| Page | 4 KiB (16 KiB on Apple silicon) |

### RV32I at a Glance

| Job | Instructions |
| :--- | :--- |
| Arithmetic | `add sub addi lui auipc` |
| Logic and shifts | `and or xor andi ori xori sll srl sra slli srli srai` |
| Compare into a register | `slt sltu slti sltiu` |
| Load / store | `lb lh lw lbu lhu` / `sb sh sw` |
| Branch | `beq bne blt bge bltu bgeu` |
| Jump | `jal jalr` |
| System | `ecall ebreak fence` (privileged: `mret wfi`; Zicsr extension: `csrrw csrrs csrrc`) |

### Thimble and Bobbin

| Job | Command (in `code/thimble`) |
| :--- | :--- |
| Run a bare program | `python3 run.py programs/hello.s` |
| See machine code | `python3 asm.py programs/hello.s` |
| Boot the kernel | `python3 run_bobbin.py 300 spinner primes rogue` |
| Pipeline, predictors, cache | `python3 timing.py` |
| Run the tests | `python3 test_thimble.py` |
| System calls (`a7`) | 1 write(`a0` buffer, `a1` length), 2 exit, 3 yield, 4 getpid |

### Looking at a Live System

| Question | Linux | macOS |
| :--- | :--- | :--- |
| Processor and caches | `lscpu` | `sysctl hw machdep.cpu` |
| Page size | `getconf PAGESIZE` | `getconf PAGESIZE` |
| Who's using CPU and memory? | `top` or `htop` | `top` or Activity Monitor |
| Swapping? | `vmstat 1`, `free -h` | `vm_stat 1`, `sysctl vm.swapusage` |
| Time, memory, faults of one run | `/usr/bin/time -v cmd` | `/usr/bin/time -l cmd` |
| Cycles, IPC, misses | `perf stat cmd` | Instruments (CPU Counters) |
| Where does time go? | `perf record -g cmd` | `sample pid`, Instruments |
| System calls | `strace -f cmd` | `sudo fs_usage -w pid` (file activity) |
| Every thread's stack | `gdb -p pid`, `thread apply all bt` | `lldb -p pid`, `bt all` |
| Open files | `lsof -p pid` | `lsof -p pid` |
| Kernel messages | `dmesg` | `log show --last 5m` |

### Quick Diagnosis

| Symptom | First suspect | First move |
| :--- | :--- | :--- |
| Segmentation fault | Bad pointer | AddressSanitizer |
| Exit status 137 | Out of memory, killed | `dmesg` |
| 0% CPU, stuck | Lock or I/O wait | All threads' stacks |
| 100% CPU, stuck | Endless loop | Sample the stack |
| Slow, low IPC | Cache misses | Access order, data layout |
| Slower with more threads | Lock contention, false sharing | Per-thread data, padding |
| Different answer each run | Data race | ThreadSanitizer |
| Works on x86, fails on Arm | Memory ordering | Locks or acquire/release |

## Appendix B: The "Pro Enough" Glossary

### A

- **ABI (application binary interface):** The machine-level agreement between compiled pieces: calling convention, data layout, system call rules.
- **Acquire / release:** A pair of memory orderings. Once an acquire load sees a value stored with release, everything written before that store is visible too.
- **AddressSanitizer (ASan):** A compiler option that detects overflows, use after free and similar memory errors at run time.
- **Allocator:** The library code behind `malloc` that divides big pieces of memory into small ones.
- **ALU (arithmetic logic unit):** The circuit that adds, subtracts and does bitwise logic.
- **AMAT (average memory access time):** Hit time plus miss rate times miss penalty.
- **Amdahl's law:** The limit on total speedup when only part of a program gets faster.
- **APFS (Apple File System):** Apple's copy-on-write file system.
- **AppArmor:** A Linux security module that restricts programs by policy.
- **APX (Advanced Performance Extensions):** An Intel extension that doubles x86-64's general registers to 32.
- **Architecture:** The contract a processor offers to software. See ISA.
- **Arena:** A block from which many objects are allocated and then freed all at once.
- **Arm64 (AArch64):** The 64-bit Arm instruction set, used in phones, Apple silicon and many servers.
- **ASLR (address space layout randomization):** Loading code and data at random addresses, to make attacks harder.
- **Assembler:** A program that turns assembly text into machine code.
- **Associativity:** How many places in a cache a given line may occupy.
- **Atomic operation:** One that other threads can never see half done.

### B

- **Bandwidth:** How much data moves per second.
- **Bank:** An independent section of a DRAM chip with its own row buffer.
- **Belady's anomaly:** More memory causing more page faults, possible with FIFO.
- **Best fit / first fit:** Allocator policies: the smallest gap that works, or the first one found.
- **Big-endian / little-endian:** Storing a number's highest or lowest byte first.
- **Blocked:** The state of a thread waiting for something other than the processor.
- **Bobbin:** This guide's toy kernel.
- **Boot loader:** The program that loads the kernel into memory.
- **Bounded buffer:** A fixed-size queue between producers and consumers.
- **BPF:** A way to run small verified programs inside the Linux kernel.
- **Branch prediction:** Guessing which way a branch will go before it's known.
- **BSD:** A family of Unix systems. Part of its code lives on in macOS.
- **BTB (branch target buffer):** Remembers where branches jumped to.
- **Btrfs:** A Linux copy-on-write file system.
- **Burst:** A group of consecutive transfers from one DRAM access.
- **Bus error:** A memory access that the system can't carry out, even though the address may be mapped.

### C

- **Cache:** Small, fast memory holding copies of recently used data.
- **Cache coherence:** The guarantee that all cores agree on the value and write order of each single location.
- **Cache line:** The fixed-size block that caches move and track.
- **Callee / caller:** The function being called, and the one calling it.
- **Calling convention:** The rules for passing arguments and preserving registers.
- **Capabilities (Linux):** Separate pieces of the root user's power.
- **Carry-lookahead:** An adder design that computes carries in parallel.
- **CFS (Completely Fair Scheduler):** Linux's main scheduler before the move to EEVDF.
- **cgroups:** A Linux feature that limits the resources a group of processes may use.
- **Channel:** An independent path between a memory controller and memory.
- **CLINT:** The simple timer and software-interrupt device on many RISC-V systems, whose timer registers Thimble imitates.
- **Clock algorithm:** Page replacement that approximates LRU with one "used" bit per page.
- **CMOS:** The circuit style that pairs PMOS and NMOS transistors.
- **Coalescing:** Merging neighboring free blocks in an allocator.
- **Commit record:** The small journal write that makes a set of changes official.
- **Compare-and-swap:** An atomic instruction that changes a value only if it equals an expected one.
- **Compiler Explorer:** A website that shows compiled machine code next to its source.
- **Condition variable:** A way for threads to sleep until shared state changes.
- **Conflict / capacity / compulsory miss:** A cache miss because a set is full, the cache is too small, or the data was never seen before.
- **Constant-time code:** Code whose running time doesn't depend on secret values.
- **Container:** A process (or several) with a restricted view of the system, sharing the host's kernel.
- **Context switch:** Saving one thread's state and loading another's.
- **Convoy effect:** Short jobs stuck behind a long one.
- **Cooperative multitasking:** Programs keep the processor until they give it up. The opposite of preemption.
- **Copy-on-write (COW):** Sharing data until someone writes, then copying only what changes.
- **Core:** One complete processor on a chip.
- **CPI / IPC:** Cycles per instruction, and instructions per cycle.
- **Critical path:** The slowest route through a circuit. It limits the clock rate.
- **Critical section:** Code that only one thread may execute at a time.
- **CSR (control and status register):** A special RISC-V register that controls the processor.

### D

- **Data race:** Two threads accessing one location at the same time without synchronization, with at least one writing.
- **Datapath:** The parts of a processor through which data flows.
- **DDR5:** The current mainstream standard for PC and server memory.
- **Deadlock:** A circle of threads each waiting for the next.
- **Decoder:** A circuit that turns a number into a selection, or an instruction into control signals.
- **Demand paging:** Supplying memory pages only when they're first touched.
- **Directory (coherence):** A record of which cores hold which lines.
- **Directory (file system):** A file that lists names and inode numbers.
- **Dirty:** Changed in the cache or memory, but not yet written to the level below.
- **DMA (direct memory access):** Devices reading and writing memory without the processor copying the data.
- **dmesg:** A Linux command that prints kernel messages.
- **DRAM:** Main memory that stores bits as charge on tiny capacitors.
- **Driver:** Kernel or system code that operates a particular device.
- **DriverKit:** Apple's framework for drivers that run outside the kernel.
- **dtruss:** A macOS tool for tracing system calls, limited by System Integrity Protection.

### E

- **ECC (error-correcting code):** Extra bits that let memory detect and fix errors.
- **EEVDF (earliest eligible virtual deadline first):** The algorithm behind Linux's current default scheduler.
- **EL0–EL3:** Arm64's privilege levels.
- **ELF, Mach-O, PE:** The executable file formats of Linux, macOS and Windows.
- **ENIAC:** An early electronic computer, completed in 1945.
- **ENOENT:** The Unix error code for "no such file or directory."
- **epoll, kqueue, I/O completion ports:** Ways to wait for many I/O events at once on Linux, macOS/BSD and Windows.
- **Eviction:** Removing something from a cache or from memory to make room.
- **Exception:** A trap caused by the current instruction.
- **exec:** Replacing a process's program with another.
- **ext4:** The most common traditional Linux file system.
- **Extent:** A run of consecutive disk blocks recorded as one entry.

### F

- **False sharing:** Threads slowing each other down by writing different variables in the same cache line.
- **Fault:** An exception that may be fixed and retried, such as a page fault.
- **FCFS, SJF, SRTF, RR:** Scheduling policies: first come first served, shortest job first, shortest remaining time first, round robin.
- **Fetch, decode, execute, memory, write back:** The five classic steps of an instruction.
- **FIFO:** First in, first out.
- **Firmware:** Software stored in a device or on the motherboard that runs before the operating system.
- **Flag:** A one-bit result such as zero or carry.
- **Flame graph:** A picture of profiler samples in which width means time.
- **Flash translation layer:** An SSD's internal map from block numbers to physical locations.
- **Flip-flop:** A circuit that stores one bit and changes only on a clock edge.
- **fork:** Creating a copy of the current process.
- **Forwarding (bypassing):** Sending a result straight to the next instruction before it's written to a register.
- **Fragmentation:** Free memory wasted because it's in pieces (external) or because blocks are rounded up (internal).
- **fs_usage:** A macOS tool that shows file system activity live.
- **fsync:** A system call that forces a file's data toward the storage device.
- **Full adder:** A circuit that adds two bits and a carry.
- **funct3, funct7:** RISC-V instruction fields that select a member of an instruction family.
- **Futex:** The Linux system call underneath most locks.

### G

- **Gate:** A small circuit computing a logical function. Also, the control terminal of a transistor.
- **gdb, lldb:** Command-line debuggers.
- **gshare:** A branch predictor indexed by the branch address combined with recent history.

### H

- **Hard link:** An additional name for the same file.
- **Hazard:** A reason that an instruction can't proceed on schedule in a pipeline.
- **Heap:** The region from which `malloc` allocates.
- **htop:** A friendlier version of `top`.
- **Huge page:** A page much larger than normal, such as 2 MiB.
- **Hybrid kernel:** A label for designs between monolithic and microkernel.
- **Hyper-Threading:** Intel's name for SMT.
- **Hypervisor:** Software that runs virtual machines.

### I

- **iBoot:** Apple's boot loader stage that verifies and loads the kernel.
- **Immediate:** A constant stored inside an instruction.
- **initramfs:** A small temporary file system used while Linux starts.
- **Inode:** The record describing a file: everything but its name.
- **In-order core:** One that starts instructions strictly in program order.
- **Instruction scheduling:** Reordering instructions, usually by the compiler, to avoid stalls.
- **Instruments:** Apple's profiling application, part of Xcode.
- **Interrupt:** A trap caused by something outside the current instruction.
- **IOMMU:** Hardware that translates and restricts device access to memory.
- **iostat:** A tool that shows disk activity.
- **io_uring:** A Linux interface for submitting I/O requests in batches.
- **Iron law:** Time equals instructions times cycles per instruction times seconds per cycle.
- **ISA (instruction set architecture):** The instructions and behavior that a processor promises.

### J

- **jemalloc, tcmalloc, mimalloc:** Popular replacement memory allocators.
- **Journaling:** Writing planned changes to a log before making them, to survive crashes.

### K

- **Kernel:** The privileged core of an operating system.

### L

- **L1, L2, last-level cache:** Cache levels, from smallest and fastest to largest.
- **Latch:** A circuit that stores a bit and passes its input through while enabled.
- **Latency:** How long one thing takes.
- **launchd:** The first process on macOS.
- **Least privilege:** Giving each part only the access that it needs.
- **Little's law:** Items in a system equal arrival rate times time spent inside.
- **Livelock:** Threads that stay busy reacting to each other without progress.
- **LLVM / Clang:** A widely used compiler toolkit and its C-family compiler.
- **Load-store architecture:** One where only loads and stores access memory.
- **Load-use hazard:** Needing a loaded value in the very next instruction.
- **Locality:** The tendency to reuse data (temporal) or its neighbors (spatial).
- **Longterm release:** A Linux kernel version maintained for years.
- **Lost wakeup:** A signal that arrives just before the waiter goes to sleep, and is missed.
- **LRU (least recently used):** Evicting whatever was used longest ago.
- **lsof:** A tool that lists open files.

### M

- **Mach:** The research kernel that is one ancestor of XNU.
- **Machine mode (M):** RISC-V's most privileged level.
- **Major / minor fault:** A page fault that does or doesn't need to wait for storage.
- **Mandatory access control:** Security policy that programs and users can't override.
- **mcause, mepc, mie, mip, mscratch, mstatus, mtval, mtvec:** The RISC-V machine-mode registers for trap reason, return address, interrupt enables, pending interrupts, scratch space, status, extra detail, and handler address.
- **Meltdown:** A 2018 attack that read kernel memory through speculative execution.
- **Memory controller:** The circuit that schedules requests to DRAM.
- **Memory map:** The list of which addresses lead to which memory or device.
- **Memory model:** The rules for the order in which threads may see each other's writes.
- **Memory tagging:** Hardware that marks memory and pointers with small tags to catch stray accesses.
- **MESI:** A coherence protocol with states Modified, Exclusive, Shared and Invalid.
- **Metastability:** A flip-flop hovering between 0 and 1 after a badly timed input.
- **Microarchitecture:** How a particular chip implements its ISA.
- **Microcode:** Small internal programs that implement some instructions, updatable on many processors.
- **Microkernel:** A kernel with only the bare minimum inside.
- **Misprediction:** A wrong guess about a branch, which costs the work done since.
- **mmap:** A system call that maps files or fresh memory into a process.
- **MMIO (memory-mapped I/O):** Controlling devices by reading and writing special addresses.
- **Monolithic kernel:** One with drivers and file systems inside.
- **mret:** The RISC-V instruction that returns from a machine-mode trap.
- **mtime / mtimecmp:** The RISC-V timer and its alarm setting.
- **Mutex:** A lock that one thread can hold at a time.
- **Mux (multiplexer):** A circuit that selects one of several inputs.

### N

- **Namespace (Linux):** A private view of some system resource, used by containers.
- **NAND:** A gate whose output is 0 only when all inputs are 1. Every other gate can be built from it.
- **nice:** A command and value that lower or raise a process's scheduling weight.
- **NMOS / PMOS:** Transistors that turn on with a high or a low gate, respectively.
- **NT:** The kernel family behind modern Windows.
- **NTFS, ReFS:** Windows file systems.
- **NVMe:** The protocol for SSDs attached by PCI Express.

### O

- **Offset, index, tag:** The three parts into which a cache divides an address.
- **OOM killer:** The Linux mechanism that ends a process when memory runs out.
- **Opcode:** The bits that identify an instruction's type.
- **Optimal replacement:** Evicting the page needed furthest in the future. A yardstick, not a practical policy.
- **Orphan:** A process whose parent has exited.
- **Out-of-order execution:** Starting instructions as their inputs become ready rather than in program order.
- **Overcommit:** Promising more memory than exists.

### P

- **Page:** The unit of virtual memory, commonly 4 or 16 KiB.
- **Page cache:** The kernel's in-memory copy of file data.
- **Page fault:** The exception raised when an address can't be translated or isn't allowed.
- **Page table, page table entry (PTE):** The map from virtual to physical pages, and one line of it.
- **PCB (process control block):** The kernel's record of a process or thread.
- **PCI Express (PCIe):** The standard high-speed connection for SSDs, graphics cards and other devices.
- **perf:** Linux's profiling and counter tool.
- **Performance counter:** A hardware register that counts events such as cache misses.
- **Physical address:** A real location in memory or a device.
- **PID:** Process identifier.
- **Pipeline:** Overlapping the steps of several instructions.
- **PMP (physical memory protection):** RISC-V's address-range permissions, set by machine mode.
- **Pointer authentication:** Arm hardware that signs pointers to detect tampering.
- **Polling:** Repeatedly asking whether something is ready.
- **posix_spawn:** A combined alternative to `fork` and `exec`.
- **Precise exception:** One where all earlier instructions are complete and no later ones have had visible effects.
- **Preemption:** Taking the processor away from a running thread.
- **Prefetching:** Loading data before it's requested.
- **Priority inversion / inheritance:** An important thread stuck behind an unimportant one, and the fix of lending it priority.
- **Privilege level:** A processor mode that determines what's allowed.
- **Process:** A running program with its own address space.
- **Process Monitor:** A Microsoft Sysinternals tool that records file, registry and process activity.
- **Program counter (pc):** The address of the current instruction.
- **Pseudo-instruction:** An assembler convenience that expands to real instructions.

### Q

- **QEMU:** An open-source machine emulator. Thimble borrows its `virt` board's addresses.
- **QNX, seL4:** Two well-known microkernels.
- **Quality of service (QoS) class:** A label telling Apple's scheduler how urgent some work is.
- **Quantum:** See time slice.

### R

- **Race condition:** A bug where the result depends on timing.
- **rd, rs1, rs2:** The destination and source register fields of a RISC-V instruction.
- **Refresh:** Rewriting DRAM regularly so its charge doesn't leak away.
- **Register:** A small storage location inside the processor.
- **Register file:** The set of registers with its read and write ports.
- **Register renaming:** Mapping register names to a larger set of physical registers, to remove false dependencies.
- **Reorder buffer:** The structure that lets out-of-order results become official in order.
- **Resident set:** The part of a process's memory that's really in RAM.
- **Response time:** Time from arrival to first running.
- **Retire:** To make an instruction's results official.
- **Return stack:** A small predictor that remembers where function calls came from.
- **RISC:** Reduced instruction set computer: a design style with simple, regular instructions.
- **RISC-V:** An open, royalty-free instruction set.
- **Row buffer:** The open row in a DRAM bank.
- **Row hit / row conflict:** A DRAM access whose row is already open, or that must first close another.
- **Rowhammer:** Flipping bits in DRAM by repeatedly activating nearby rows.
- **Rust:** A systems language whose compiler prevents most memory errors and data races.
- **RV32I:** The 32-bit base integer instruction set of RISC-V.
- **RVA23:** A RISC-V profile listing required extensions for application processors.

### S

- **Sampling profiler:** A tool that periodically records where a program is.
- **Sandbox:** An environment with deliberately limited access.
- **satp:** The RISC-V register that holds the root page table's location.
- **sched_ext:** A Linux feature for writing schedulers in BPF, added in 6.12.
- **Scheduler:** The part of a kernel that picks the next thread, or the part of a core that picks the next instruction.
- **seccomp:** A Linux feature that lets a process give up system calls.
- **Secure Boot:** Firmware checking signatures on boot software.
- **Secure Enclave:** A separate security processor in Apple chips.
- **Segmentation fault:** The signal for accessing memory you're not allowed to.
- **SELinux:** A Linux mandatory access control system.
- **Semaphore:** A counter that threads can wait on.
- **Sequential consistency:** Behavior as if all threads' steps happened in one shared order.
- **Set:** The group of places in a cache where a given line may go.
- **Side channel:** A leak through timing, power or other behavior.
- **Sign extension:** Widening a number while keeping its sign.
- **Signal:** A Unix notification to a process, such as `SIGSEGV` or `SIGKILL`.
- **SIMD:** Single instruction, multiple data: one instruction working on several values.
- **Slab allocator:** A kernel allocator with a pool per object type.
- **SMT (simultaneous multithreading):** Running two or more threads on one core at once.
- **Snooping:** Keeping caches coherent by listening to shared requests.
- **Spectre:** A class of attacks that trick a processor into leaking data through speculation.
- **Speculation:** Doing work before knowing whether it's needed.
- **Spinlock:** A lock that waits by looping.
- **SRAM:** Fast memory built from transistor loops, used in caches.
- **SSD:** A solid-state drive, made of flash memory.
- **Stack:** Memory for function calls, one per thread.
- **Stack canary:** A value placed to detect overwritten return addresses.
- **Stall (bubble):** A cycle in which a pipeline stage does nothing.
- **Starvation:** Never getting a turn.
- **Store buffer:** Where a core holds stores until they reach the cache.
- **strace:** A Linux tool that shows a program's system calls.
- **Superscalar:** Able to start more than one instruction per cycle.
- **Supervisor mode (S):** The RISC-V level for operating system kernels.
- **Sv32:** RISC-V's two-level paging scheme for 32-bit addresses.
- **Swap:** Disk space that holds pages moved out of memory.
- **Symbolic link:** A file that contains the path of another.
- **System call:** A program's request to the kernel.
- **System Integrity Protection (SIP):** macOS restrictions that apply even to administrators.
- **systemd:** The first process and service manager on most Linux systems.

### T

- **Test finisher:** The small QEMU device that Thimble's power switch imitates.
- **Thimble:** This guide's toy computer.
- **Thrashing:** Spending nearly all the time moving pages instead of working.
- **Thread:** One flow of execution within a process.
- **ThreadSanitizer (TSan):** A compiler option that detects data races.
- **Throughput:** How much work finishes per unit of time.
- **Tiling (blocking):** Processing data in cache-sized pieces.
- **Time slice:** How long a thread may run before the scheduler steps in.
- **Time-sharing:** Letting several users or programs share one computer by switching quickly.
- **TLB (translation lookaside buffer):** A cache of recent address translations.
- **TLB shootdown:** Making other cores discard stale translations.
- **TPM:** A security chip that stores keys and boot measurements.
- **Transistor:** An electronic switch, the basic part of a chip.
- **Trap:** A controlled jump into privileged code.
- **TRIM:** The command that tells an SSD which blocks are unused.
- **TSO (total store order):** x86-64's fairly strict memory model.
- **Turnaround time:** Time from arrival to completion.
- **Two's complement:** The standard way to represent negative integers in binary.

### U

- **UART:** A simple serial port.
- **UEFI:** Modern PC firmware.
- **Unicorn:** An emulator library used here to cross-check Thimble.
- **Unix:** The 1969 operating system whose ideas shaped Linux and macOS.
- **Use after free:** Using memory that has already been released.
- **User mode:** The restricted level at which ordinary programs run.
- **uv:** A fast Python tool that can run scripts with temporary packages.

### V

- **vDSO:** A bit of kernel-provided code in every Linux process that answers some calls without a trap.
- **Virtual address:** The address a program uses, translated by hardware.
- **Virtual machine:** A simulated computer that runs its own kernel.
- **Virtual memory:** Giving each process its own address space, backed by RAM and disk.
- **vmstat:** A Linux tool that shows memory, swapping and processor activity.
- **volatile:** A C keyword for accesses that must really happen, such as device registers. Not a threading tool.

### W

- **Way:** One of the places within a cache set.
- **wfi:** The RISC-V "wait for interrupt" instruction.
- **Work stealing:** Idle cores taking waiting threads from busy ones.
- **Working set:** The pages that a program is actively using.
- **Write-allocate:** Fetching a line into the cache on a write miss.
- **Write-back / write-through:** Updating memory only on eviction, or on every write.
- **WSL (Windows Subsystem for Linux):** A real Linux kernel in a light virtual machine on Windows (in version 2).

### X

- **x86-64:** The 64-bit instruction set of Intel and AMD processors.
- **XFS:** A journaling Linux file system that's strong with large files.
- **XNU:** The kernel of macOS and iOS.
- **xv6:** MIT's small teaching operating system for RISC-V.

### Z

- **ZFS:** A copy-on-write file system with checksums and snapshots.
- **Zicsr:** The RISC-V extension with instructions for control registers.
- **Zig:** A programming language whose toolchain bundles LLVM. Used here as a cross-compiler.
- **Zombie:** A finished process whose parent hasn't collected its exit status.

## Appendix C: Where to Learn More

### Reading the Classics Alongside

| This guide | *Computer Organization and Design* (RISC-V) | *Operating Systems: Three Easy Pieces* | *Computer Systems: A Programmer's Perspective* |
| :--- | :--- | :--- | :--- |
| Part 1 (§3–7) | Instructions; arithmetic; the processor | – | Machine-level programs; processor architecture |
| §8–12 | Performance; pipelining | – | Optimizing program performance |
| §13–17 | Memory hierarchy; parallel processors | – | The memory hierarchy |
| §18–23 | Virtual memory section | Virtualization | Exceptional control flow; virtual memory |
| §24–25 | – | Concurrency | Concurrent programming |
| §26–28 | – | Free-space management; Persistence | Dynamic memory; system-level I/O |

### Books

- ***Computer Organization and Design, RISC-V Edition*** (Patterson and Hennessy; 2nd edition, 2020): the standard first course. Its processor chapter is the full version of our Sections 7 and 9.
- ***Computer Architecture: A Quantitative Approach*** (Hennessy, Patterson and Kozyrakis; 7th edition, 2025): the graduate-level sequel. Read it after the first one.
- ***Computer Systems: A Programmer's Perspective*** (Bryant and O'Hallaron; 3rd edition): the best single book for programmers who want to know what's underneath. Uses x86-64.
- ***Operating Systems: Three Easy Pieces*** (Remzi and Andrea Arpaci-Dusseau): free online, friendly, and full of simulators and homework. Start here for operating systems.
- ***Modern Operating Systems*** (Tanenbaum and Bos) and ***Operating System Concepts*** (Silberschatz, Galvin and Gagne): the two traditional course texts, broad and thorough.
- ***The Elements of Computing Systems*** (Nisan and Schocken; 2nd edition): build a computer from NAND gates to a small operating system. The book behind Nand to Tetris.
- ***Code*** (Charles Petzold; 2nd edition): the gentlest route from flashlights to processors, for anyone.
- ***The Linux Programming Interface*** (Michael Kerrisk; No Starch Press): the reference for Linux system calls.
- ***Systems Performance*** (Brendan Gregg; 2nd edition): how professionals investigate slow systems.
- ***The Art of Multiprocessor Programming*** (Herlihy, Shavit and others): locks and lock-free structures, properly.

### Free Courses and Official Documents

- **[Nand to Tetris](https://www.nand2tetris.org):** the course that goes with *The Elements of Computing Systems*.
- **[MIT 6.1810](https://pdos.csail.mit.edu/6.1810/):** operating systems through xv6, with labs, lecture notes and the short xv6 book.
- **[OSTEP](https://pages.cs.wisc.edu/~remzi/OSTEP/):** the free chapters and homework.
- **[RISC-V specifications](https://docs.riscv.org/reference/home/index.html):** the ratified manuals. The unprivileged one is surprisingly readable.
- **[Linux kernel documentation](https://docs.kernel.org):** start with the scheduler and memory-management guides.
- **[Apple Platform Security](https://support.apple.com/guide/security/welcome/web)** and Apple's published **[XNU source](https://github.com/apple-oss-distributions/xnu)**.
- **Microsoft Learn** on Windows processes, threads and memory, and the book ***Windows Internals*** for depth.
- **[What Every Programmer Should Know About Memory](https://people.freebsd.org/~lstewart/articles/cpumemory.pdf)** (Ulrich Drepper, 2007): old numbers, lasting ideas.

### Tools and Sites

- **[Compiler Explorer](https://godbolt.org):** what did the compiler do?
- **[Ripes](https://github.com/mortbopet/Ripes):** a visual RISC-V pipeline and cache simulator. An ideal companion to Section 9.
- **[RARS](https://github.com/TheThirdOne/rars):** a RISC-V assembler and simulator for learning.
- **[CPUlator](https://cpulator.01xz.net):** simulators for several processors in the browser.
- **[Chips and Cheese](https://chipsandcheese.com):** detailed measurements of real processors.
- **[LWN.net](https://lwn.net):** the best reporting on the Linux kernel.
- **[Brendan Gregg's site](https://www.brendangregg.com):** profiling methods and flame graphs.
- **[OSDev Wiki](https://wiki.osdev.org):** for when you want your kernel to boot on a real PC.
- **[Computer History Museum](https://computerhistory.org):** the stories behind the 90-second version.

### Sibling Guides

*The "Pro Enough" Guide to C*, *Electronics Fundamentals*, *Discrete Math*, *Compiler Design*, *Modern GPU Design*, *Reverse Engineering*, *VMs, Docker & Kubernetes*, *New User's Guide to Linux* and *Algorithms & Data Structures* all connect directly to this one.

## Appendix D: Answers to the Try It Yourself Problems

**§1.** Yours will vary. Typical values are 4,096-byte pages with 64-byte lines on a PC, and 16,384 with 128 on Apple silicon.

**§2.** (a) 0.25 ns. (b) 400 cycles, or up to 1,600 instructions.

**§3.** (a) Four NANDs, so 16 transistors. (b) `OR(AND(a, b), AND(c, OR(a, b)))`. It's the full adder's carry out. (c) Result 252 with carry 0. In a subtraction, carry 0 means that a borrow happened: $5 - 9 = -4$, and $256 - 4 = 252$.

**§4.** (a) 0, then 1: nothing changes until the clock rises. (b) Eight bits wrap at 256, and $300 - 256 = 44$. For each tick, compute `alu(v, 1, 0)[0]`, then update every flip-flop with its bit, first with clock 0 and then with clock 1.

**§5.** (a) $2 + 10 \times 3 = 32$. (b) `li a0, 1` / `li t0, 10` / `loop: add a0, a0, a0` / `addi t0, t0, -1` / `bnez t0, loop`. (c) At `-O0` every variable lives on the stack, so each use is a load and each change is a store.

**§6.** (a) `0x00c58533`. (b) `sub s0, s1, t0`. (c) `lui a0, 0xDEADC` and `addi a0, a0, -273`. The low part, `0xEEF`, counts as negative, so the upper part goes up by one.

**§7.** (a) `add` 500 ps, `lw` 700, `sw` 650, `beq` 450. (b) 700 ps, about 1.43 GHz. (c) Write register: yes; write memory: no; next pc: +4. The figure has no way to send an immediate to the register file without adding a register to it. Add an input to the last mux, or let the ALU's first input be zero.

**§8.** (a) 1.0 s. (b) $4.8 \times 10^9 \times 0.6 / (3 \times 10^9) = 0.96$ s: slightly better. (c) $1/(0.4 + 0.2) = 1.67$ against $1/(0.75 + 0.0025) \approx 1.33$. The first.

**§9.** (a) One: `add` needs `a1` from the load right before it. (b) No. The `add` needs both loads and the `sw` needs the `add`, so there's nothing to put in the gap. (c) Two stalls as written. Do both loads first, then both `add`s: none.

**§10.** (a) One-bit: 1/3, since it's wrong at each N and at the T after it. Two-bit: 2/3. (b) $0.4 + 0.2 \times 0.03 \times 15 = 0.49$. (c) Anything without a short repeating pattern works, such as branching on bits of a pseudo-random number.

**§11.** (a) 5 cycles: A takes 4 and B follows, while C and D finish in the first 2. (b) 6: both loads together (4), both `add`s (1), then `t4` (1). (c) `mul` to the first `sw`, and `add` to the second `sw`. (Both `sw`s also need `s0`.)

**§12.** (a) The leak isn't in `value`. It's in *which* cache line was loaded. (b) The time shows how many leading characters are right, so an attacker can guess one at a time. Compare every character no matter what, using a library's constant-time comparison, and store password hashes instead of passwords. (c) Varies by processor and kernel version.

**§13.** (a) $32{,}768 / (64 \times 8) = 64$ sets: 6 offset, 6 index, 20 tag bits. (b) Tag `0x1000F`, index 11 (`0xB`), offset 4. (c) A multiple of $64 \times 64 = 4{,}096$ bytes. (d) It returns `(65551, 11, 4)`, and 65551 is `0x1000F`.

**§14.** (a) $3 + 0.08 \times 200 = 19$ cycles. With L2: $3 + 0.08 \times (12 + 0.25 \times 200) = 7.96$. (b) 1,000 lines, against 63. (c) Rows 12.5%, because eight words share a line. Columns stay at 100%.

**§15.** (a) As core 0 / core 1: E/I, S/S, M/I, S/S, I/M. (b) It's 32 bytes, so one line (or two if it straddles a boundary), and all eight threads fight over it: false sharing. (c) Varies. The biggest improvement should come at the line size, or at half of it as on the M5 Max.

**§16.** (a) Whichever order you choose, the last read comes after both writes, so it sees a 1. (b) `flag` = 1 with `data` = 0. The writer's stores may have become visible out of order, or the reader's loads may have run out of order. (c) Only store buffering. x86-64 keeps stores in order and loads in order.

**§17.** (a) $30 + 9 \times 15 = 165$ ns, against $30 + 9 \times 45 = 435$ ns. (b) $64 / 80\ \text{ns} = 0.8$ GB/s. (c) $200 \times 10^9 \times 10^{-7} / 128 \approx 157$.

**§18.** (a) Exception, interrupt, system call, exception, interrupt. (b) If privilege rose first, user code would run with full power for a moment. If the jump came first, kernel code would run without it. (c) Keep the processor forever, since the timer couldn't take it back.

**§19.** (a) $10^8 \times 100$ ns = 10 s. In 64 KB chunks, about 1,500 calls: 0.15 ms. (b) The sum can wrap around: `0xFFFFF000 + 0x2000` is `0x1000`, which looks small and passes. (c) Varies.

**§20.** (a) VPN[1] = 3, VPN[0] = 5, offset `0x123`. (b) Page `0x80031000`. Flags `0x0F`: valid, readable, writable, executable, and *not* accessible to user mode. (c) A root and two second-level tables: 3 pages, 12 KiB. A flat table takes $2^{20} \times 4$ bytes = 4 MiB.

**§21.** (a) Faults on 1, 2, 3; hit on 1; faults on 4 (evicts 1), 1 (evicts 2), 2 (evicts 3), 5 (evicts 4); hits on 1 and 2; faults on 3 and 4. Nine. (b) $100 + 100{,}000 / 100{,}000 = 101$ ns, 1% slower. At one in 1,000 it would be twice as slow. (c) 10. After the parent has copied a page, the child is the only owner of the original and can write to it directly.

**§22.** (a) 8. (b) Blocked, ready, blocked. (c) A to B: same address space, so the page table and TLB stay useful, and probably much of the cache.

**§23.** (a) FCFS: `PPPQQQQQR`, turnaround 5.33, response 2.33. RR: `PPQQPRQQQ`, turnaround 5.33, response 1.00. (b) First come, first served. (c) Priority inversion: the medium thread keeps the low one from running, so the lock is never released.

**§24.** (a) T1 `lw` (0), T2 `lw` (0), T1 `addi`, T1 `sw` (1), T2 `addi`, T2 `sw` (1). (b) 4,000,000. (c) The `plain++` line in `f_plain`.

**§25.** (a) Consumer 1 waits on an empty buffer. A producer adds an item and signals. Before consumer 1 gets the lock, consumer 2 takes the item. Consumer 1 then continues with `if`, and takes from an empty buffer. (b) Everyone holds one fork and waits: deadlock. Number the forks, and always pick up the lower-numbered one first. (c) Start at 0. A posts after loading; B waits before using the file.

**§26.** (a) 32 and 144. (b) `None`: there are plenty of free bytes but no large block. (c) With a 256-byte heap: allocate 96, allocate 48, free the 96, allocate 48, free the *first* 48, allocate 64, allocate 96. First fit succeeds. Best fit fails at the last step, because the third allocation went into the small gap at the end and split up the space.

**§27.** (a) $9 + 4.2 = 13.2$ ms, about 76 per second. 10,000 take a bit over 2 minutes. (b) 12,500 per second, 0.8 s. With 32 at once, 25 ms. (c) The page cache still had it.

**§28.** (a) Same inode number, and yes: `b` still names the file. (b) There's no commit record, so recovery can't know that the plan is complete. (c) A rename only changes directory entries. Moving between file systems means copying, which isn't atomic.

**§29.** (a) Varies. (b) The driver for the disk, RAID or encryption that holds the root file system may be a module stored *on* that file system. (c) Anyone who could change the drive could change the check.

**§30.** (a) `0x800FFFFF`. (b) 15. (c) Every run is identical, so a bug happens at the same tick each time.

**§31.** (a) In `0x00028863`, bits 11–8 are `1000`, which are offset bits 4–1. That's $8 \times 2 = 16$, and the other offset bits are 0. (b) `line 1: addi: immediate 5000 is outside -2048..2047`. (c) `bge x0, rs, label`.

**§32.** (a) 5050. (b) `test_bytes_sign_extend`. (c) Add `"mul": (0, 1)` to `R_TYPE`, and before the register-register line add a case for `f7 == 1 and f3 == 0` that sets `x[rd] = a * b & M32`.

**§33.** (a) 16 KiB. A column visits one set in 16, so you need 512 sets to hold 64 lines. (b) Yes, to 25%: the 64 lines now fit anywhere, and the cache holds exactly 64. (c) It falls from 100% to about 50%. The steps no longer line up with the set count, so the column spreads over all the sets.

**§34.** (a) Opcode `0x73` (system), rd 0, funct3 1 (`csrrw`), rs1 5 (`t0`), CSR `0x300` (`mstatus`). (b) 4, a misaligned load. (c) The handler's first instruction lies outside the program's fence, so it would fault. That trap would overwrite `mepc` and `mcause` before they were saved, and the cause of the first trap would be lost.

**§35.** (a) Same offset, different base address: each program was loaded in its own 64 KiB. (b) A wake-up time. If nobody is ready but someone is asleep, set the alarm for the earliest wake-up and wait (`wfi`). (c) None of them: no program here uses `x18`. That's what makes such bugs so dangerous. They wait for the first program that does. (d) Ask it to print all 64 KiB in one call.

**§36.** (a) Varies. (b) They drop dramatically, because the prefetcher sees a steady pattern. (c) The conflicts from Section 13 should ease, because rows are no longer a power of two apart. On the M5 Max, the column time fell from about 220 ms to 84 ms, although there was slightly *more* data.

**§37.** Yes, it can. Shared libraries and other shared pages are counted once for every process that maps them.

**§38.** (a) A virtual machine or strong sandbox; containers; a sandbox without network access (a network namespace or `seccomp`). (b) There's only one kernel. (c) They normally do: ASLR.

**§39.** (a) On the M5 Max, `matrix` had an IPC of about 0.3 and `branches` about 1.2. The first spends most of its time waiting for memory. (b) No. It used only 1.1 s of processor time and waited for 8.9. Check disk, network and locks. (c) You can't tell. The averages (1.01 and 1.00) differ by much less than the spread.

**§40.** (a) The OOM killer ended it: `dmesg`. (b) Threads are stuck on a lock or an exhausted pool: get all stacks with `gdb -p` or `lldb -p`. (c) Thrashing: `vmstat 1`. (d) A race: rebuild with `-fsanitize=thread`.
