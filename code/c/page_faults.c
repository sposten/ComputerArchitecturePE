// Memory you ask for isn't really there until you touch it.
#include "bench.h"
#include <sys/mman.h>
#include <sys/resource.h>
#include <unistd.h>

static long faults(void) {
    struct rusage u;
    getrusage(RUSAGE_SELF, &u);
    return u.ru_minflt + u.ru_majflt;
}
int main(void) {
    size_t page = getpagesize(), pages = 16384, size = page * pages;
    printf("page size %zu bytes, mapping %zu MiB\n", page, size >> 20);
    long f0 = faults();
    double t = now_ns();
    char *m = mmap(NULL, size, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANON, -1, 0);
    if (m == MAP_FAILED) { perror("mmap"); return 1; }
    printf("mmap         %8.3f ms  %6ld faults\n", (now_ns() - t) / 1e6, faults() - f0);
    for (int pass = 1; pass <= 2; pass++) {
        f0 = faults();
        t = now_ns();
        for (size_t i = 0; i < size; i += page) m[i] = 1;
        t = now_ns() - t;
        printf("touch, pass %d%8.3f ms  %6ld faults  %6.1f ns per page\n", pass, t / 1e6, faults() - f0, t / pages);
    }
}
