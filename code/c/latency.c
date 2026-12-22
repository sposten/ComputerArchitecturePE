// How long does one load take, as the data grows? Chase pointers in random order,
// so each load must finish before the next can start and nothing can be predicted.
#include "bench.h"
#define LINE 128                       // Apple silicon line size; use 64 on most PCs

int main(void) {
    prefer_fast_cores();
    printf("%10s %10s\n", "KiB", "ns/load");
    for (size_t kib = 16; kib <= 256 * 1024; kib *= 2) {
        size_t n = kib * 1024 / LINE;
        char *mem = aligned_alloc(16384, kib * 1024);
        uint32_t *order = malloc(n * sizeof *order), seed = 42;
        for (size_t i = 0; i < n; i++) order[i] = i;
        for (size_t i = n - 1; i > 0; i--) {          // shuffle
            size_t j = next_random(&seed) % (i + 1);
            uint32_t t = order[i]; order[i] = order[j]; order[j] = t;
        }
        for (size_t i = 0; i < n; i++)                // link them into one big loop
            *(void **)(mem + (size_t)order[i] * LINE) = mem + (size_t)order[(i + 1) % n] * LINE;
        void **p = (void **)mem;
        for (size_t i = 0; i < n; i++) p = *p;        // warm up
        size_t loads = 4000000;
        double best = 1e18;
        for (int r = 0; r < 5; r++) {
            double t = now_ns();
            for (size_t i = 0; i < loads; i++) p = *p;
            t = now_ns() - t;
            if (t < best) best = t;
        }
        printf("%10zu %10.2f%s\n", kib, best / loads, p ? "" : "!");
        free(mem); free(order);
    }
}
