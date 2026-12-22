"""A first-fit memory allocator over a pretend 1024-byte heap, with coalescing."""

class Heap:
    HEADER = 16                                            # bytes of bookkeeping per block
    def __init__(self, size=1024):
        self.blocks = [[0, size, True]]                    # [start, size, free], sorted by start

    def malloc(self, n):
        need = (n + self.HEADER + 15) // 16 * 16           # header, rounded up to 16
        for i, (start, size, free) in enumerate(self.blocks):
            if free and size >= need:
                self.blocks[i] = [start, need, False]
                if size > need:
                    self.blocks.insert(i + 1, [start + need, size - need, True])   # split
                return start + self.HEADER
        return None                                        # out of memory

    def free(self, pointer):
        i = next((i for i, b in enumerate(self.blocks)
                  if b[0] + self.HEADER == pointer and not b[2]), None)
        if i is None:
            raise ValueError("invalid pointer or double free")
        self.blocks[i][2] = True
        for j in (i, i - 1):                               # merge with next, then previous
            if 0 <= j < len(self.blocks) - 1 and self.blocks[j][2] and self.blocks[j + 1][2]:
                self.blocks[j][1] += self.blocks.pop(j + 1)[1]

    def picture(self):
        return "".join(("." if free else "#") * (size // 16) for _, size, free in self.blocks)

if __name__ == "__main__":
    h = Heap()
    p = [h.malloc(100) for _ in range(8)]
    print("8 blocks of 100 bytes  ", h.picture())
    for q in p[::2]: h.free(q)
    print("free every other one   ", h.picture())
    free = sum(size for _, size, f in h.blocks if f)
    print(f"free bytes: {free}, malloc(200) -> {h.malloc(200)}")
    for q in p[1::2]: h.free(q)
    print("free the rest          ", h.picture(), " malloc(200) ->", h.malloc(200))
