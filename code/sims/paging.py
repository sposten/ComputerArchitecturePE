"""Page tables and page replacement, small enough to follow by hand."""

# ---- Sv32: RISC-V's two-level page table (32-bit addresses, 4 KiB pages) ----
def split(va):
    return va >> 22, va >> 12 & 0x3FF, va & 0xFFF         # VPN[1], VPN[0], offset

def walk(memory, root, va):
    """memory maps physical address -> 32-bit entry. Returns the physical address."""
    vpn1, vpn0, offset = split(va)
    pte = memory.get(root + 4 * vpn1, 0)
    print(f"  level 1: entry {vpn1:#x} at {root + 4 * vpn1:#x} holds {pte:#010x}")
    if not pte & 1: return "page fault"
    table = (pte >> 10) << 12
    pte = memory.get(table + 4 * vpn0, 0)
    print(f"  level 0: entry {vpn0:#x} at {table + 4 * vpn0:#x} holds {pte:#010x}")
    if not pte & 1: return "page fault"
    return hex((pte >> 10) << 12 | offset)

V, R, W, X, U = 1, 2, 4, 8, 16
entry = lambda pa, flags: (pa >> 12) << 10 | flags

# ---- replacement policies: how many page faults for this list of page numbers? ----
def faults(pages, frames, policy):
    memory, count, used, hand = [], 0, {}, 0
    for t, p in enumerate(pages):
        if p not in memory:
            count += 1
            if len(memory) < frames:
                memory.append(p)
                used[p] = 1
                continue
            if policy == "FIFO":
                victim = memory[0]
            elif policy == "LRU":
                victim = min(memory, key=lambda q: max(i for i in range(t) if pages[i] == q))
            elif policy == "OPT":                          # needs to see the future
                rest = pages[t:]
                victim = max(memory, key=lambda q: rest.index(q) if q in rest else 10**9)
            elif policy == "CLOCK":
                while used[memory[hand]]:                  # second chance: clear the bit, move on
                    used[memory[hand]] = 0
                    hand = (hand + 1) % frames
                memory[hand], used[p] = p, 1
                hand = (hand + 1) % frames
                continue
            memory.remove(victim)
            memory.append(p)
        used[p] = 1
    return count

if __name__ == "__main__":
    va = 0x00403A10
    print(f"virtual {va:#010x} -> VPN[1]={split(va)[0]:#x} VPN[0]={split(va)[1]:#x} offset={split(va)[2]:#x}")
    mem = {0x81000000 + 4 * 1: entry(0x81001000, V),
           0x81001000 + 4 * 3: entry(0x80042000, V | R | W | U)}
    print("physical", walk(mem, 0x81000000, va))
    print("virtual 0x00800000"); print(walk(mem, 0x81000000, 0x00800000))
    trace = [1, 2, 3, 1, 4, 1, 2, 5, 1, 2, 3, 4]
    print("trace", *trace)
    for policy in ("FIFO", "CLOCK", "LRU", "OPT"):
        print(f"  {policy:5}", *(f"{f} frames: {faults(trace, f, policy):2}" for f in (3, 4)), sep="  ")
    belady = [1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5]
    print("FIFO on", *belady, "->", {f: faults(belady, f, "FIFO") for f in (3, 4)})
    loop = [1, 2, 3, 4] * 5
    print("LRU looping over 4 pages ->", {f: faults(loop, f, "LRU") for f in (3, 4)})
