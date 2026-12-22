"""A set-associative cache model: tags only, true LRU, write-back, write-allocate."""


class Cache:
    def __init__(self, size=1024, line=16, ways=2):
        self.line, self.ways = line, ways
        self.sets = [[] for _ in range(size // (line * ways))]   # each set: [tag, dirty], newest last
        self.hits = self.misses = self.writebacks = 0

    def split(self, addr):
        block = addr // self.line
        return block // len(self.sets), block % len(self.sets), addr % self.line   # tag, index, offset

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

    @property
    def miss_rate(self):
        return self.misses / max(1, self.hits + self.misses)
