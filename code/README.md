# Code for the guide

- `thimble/`: a small RISC-V computer in Python (`cpu.py`), its assembler (`asm.py`), cache and pipeline models (`cache.py`, `timing.py`), the Bobbin kernel (`bobbin.s`), user programs and tests. Needs only Python 3.9+.
- `sims/`: gates, scheduling, paging, journaling and heap simulations. Run each file directly.
- `c/`: measurements on a real machine. `make && make run`. `python3 bestof.py 12` repeats them and keeps the best times. `results_m5max.txt` holds the figures quoted in the guide. Tested on macOS 27 (Apple M5 Max); not tested on Linux for this edition.
