"""Boot Bobbin with some programs:  python run_bobbin.py 300 spinner primes rogue"""
import sys
from pathlib import Path

from asm import assemble
from cpu import RAM_BASE, Thimble

HERE = Path(__file__).resolve().parent


def boot(names, time_slice=300):
    m = Thimble()
    kernel, symbols = assemble((HERE / "bobbin.s").read_text())
    m.load_image(kernel)
    for i, name in enumerate(names):
        base = RAM_BASE + (i + 1) * 0x10000
        image, _ = assemble((HERE / "programs" / f"{name}.s").read_text(), base)
        m.load_image(image, base)
    m.x[10], m.x[11] = len(names), time_slice       # a0 and a1, as the kernel expects
    m.symbols = symbols
    return m


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit("usage: python run_bobbin.py TIME_SLICE PROGRAM...   (0 = no timer), e.g. 300 spinner primes rogue")
    machine = boot(sys.argv[2:], int(sys.argv[1]))
    print(machine.run())
    print(f"({machine.mtime} ticks)")
