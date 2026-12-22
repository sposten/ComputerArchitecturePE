"""Why file systems keep a journal. A 'disk' is a list of blocks; a crash stops it after N writes.

Appending a block to a file needs three writes that belong together:
  bitmap  (this data block is taken), inode (the file now owns it), data (the contents)."""

FREE, FILE = {"used": [1]}, {"blocks": [1]}
NEW = {"bitmap": {"used": [1, 2]}, "inode": {"blocks": [1, 2]}, "data2": "new"}

def fresh():
    return {"bitmap": FREE, "inode": FILE, "data1": "old", "data2": "garbage", "journal": None, "commit": False}

class Crash(Exception): pass

def writer(disk, limit):
    left = [limit]
    def write(where, what):
        if left[0] == 0: raise Crash
        left[0] -= 1
        disk[where] = what
    return write

def plain_append(write, order):
    for name in order:
        write(name, NEW[name])

def journaled_append(write):
    write("journal", dict(NEW))          # 1. describe everything we are about to do
    write("commit", True)                # 2. one small write makes it official
    for name, value in NEW.items():      # 3. do it for real ("checkpoint")
        write(name, value)
    write("commit", False)               # 4. the journal entry is finished with

def recover(disk):
    if disk["commit"]:                   # promised but maybe unfinished: do it again
        disk.update(disk["journal"])
        disk["commit"] = False

def verdict(disk):
    owned, used = disk["inode"]["blocks"], disk["bitmap"]["used"]
    if 2 in owned and 2 not in used: return "DANGER: block 2 in use but marked free"
    if 2 in owned and disk["data2"] == "garbage": return "BAD: file contains garbage"
    if 2 in used and 2 not in owned: return "leak: block 2 lost"
    return "fine, new version" if 2 in owned else "fine, old version"

if __name__ == "__main__":
    for order in (["inode", "bitmap", "data2"], ["data2", "bitmap", "inode"]):
        print("No journal, order", " -> ".join(order))
        for n in range(4):
            disk = fresh()
            try: plain_append(writer(disk, n), order)
            except Crash: pass
            print(f"  crash after {n} writes: {verdict(disk)}")
    print("With a journal")
    for n in range(7):
        disk = fresh()
        try: journaled_append(writer(disk, n))
        except Crash: pass
        recover(disk)
        print(f"  crash after {n} writes, then recovery: {verdict(disk)}")
