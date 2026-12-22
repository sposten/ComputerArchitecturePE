# ComputerArchitecturePE — The "Pro Enough" Guide to Computer Architecture & Operating Systems

A friendly, practical, zero-gatekeeping guide to what's under your programs: from a switch to a processor, through pipelines, caches and many cores, to the operating system that shares it all. You build a small RISC-V computer and a preemptive kernel, then measure the same effects on a real machine.

## Files in This Repository

- **[`pro-enough-computer-architecture-os-guide.md`](pro-enough-computer-architecture-os-guide.md)** — Full Markdown source (with Mermaid diagrams, math, tables, and exercises).
- **[`pro-enough-computer-architecture-os-guide.html`](pro-enough-computer-architecture-os-guide.html)** — Standalone, offline, print-ready HTML handout.
- **[`pro-enough-computer-architecture-os-guide.pdf`](pro-enough-computer-architecture-os-guide.pdf)** — Ready-to-share PDF version.
- **[`figures/`](figures/)** — 9 SVG figures and `make_figures.py`, the script that regenerates them.
- **[`code/thimble/`](code/thimble/)** — Thimble, a RISC-V (RV32I) computer in Python, with its assembler, cache and pipeline models, the Bobbin kernel in assembly, user programs and tests.
- **[`code/sims/`](code/sims/)** — Small simulations of logic gates, scheduling, paging, journaling and a heap.
- **[`code/c/`](code/c/)** — Benchmarks and threading demos in C, with results from an Apple M5 Max.

## What's Inside

1. **Part 1: From a Switch to a Computer** — A 90-second history, the lab, gates and an ALU, flip-flops, the RISC-V instruction set, machine code by hand, and a processor you can draw.
2. **Part 2: Making It Fast** — The iron law, pipelines, branch prediction, out-of-order execution, Spectre, caches worked by hand, coherence, memory ordering and DRAM.
3. **Part 3: The Operating System** — Traps, system calls, virtual memory, page faults, processes and threads, scheduling, locks, deadlock, `malloc`, devices, file systems and boot.
4. **Part 4: Build Thimble and Bobbin** — A running project: an assembler, a processor, a cache model, traps and memory protection, and a kernel that survives a hostile program, then the real machine, measured.
5. **Part 5: Out in the World** — Linux, macOS and Windows compared, sandboxes, containers and VMs, profiling, and a "crashed, hung or crawled, now what?" playbook.
6. **Appendix A:** Cheat Sheet (formulas, numbers, instructions, commands, quick diagnosis).
7. **Appendix B:** A–Z Glossary.
8. **Appendix C:** Where to Learn More, with a textbook pairing.
9. **Appendix D:** Answers to the Try It Yourself Problems.

## Build

```bash
~/Claude/pe-guides-kit/.venv/bin/python ~/Claude/pe-guides-kit/build_guide.py pro-enough-computer-architecture-os-guide.md
```

Regenerate the figures with `uv run --no-project --with numpy --with matplotlib python figures/make_figures.py`. To try the code, start with `cd code/thimble && python3 run_bobbin.py 300 spinner primes rogue`.

## Read It Online

The latest edition of every guide in the series is at **[proenough.com/guides](https://proenough.com/guides/)**.

## Suggest a Change

Corrections and improvements are welcome. [Open an issue](../../issues/new/choose) to flag a mistake, or send a pull request that edits `pro-enough-computer-architecture-os-guide.md` (the HTML and PDF are rebuilt after merging). See [`CONTRIBUTING.md`](CONTRIBUTING.md) for the details.

## License

© 2026 Sam Posten, ProEnough LLC. Licensed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) (see [`LICENSE`](LICENSE)). You're free to read, print, share, and adapt it, including for classes and workshops, as long as you credit "Sam Posten, ProEnough LLC (proenough.com)" and share adapted versions under the same license.
