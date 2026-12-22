// Two threads, two separate counters. The only change is how far apart they sit in memory.
#include "bench.h"
#define LOOPS 100000000L
static _Alignas(256) char arena[1024];

static void *bump(void *p) {
    prefer_fast_cores();
    volatile long *counter = p;
    for (long i = 0; i < LOOPS; i++) (*counter)++;
    return NULL;
}
int main(void) {
    printf("%14s %10s\n", "bytes apart", "ms");
    for (int gap = 8; gap <= 256; gap *= 2) {
        double best = 1e18;
        for (int r = 0; r < 5; r++) {
            pthread_t a, b;
            double t = now_ns();
            pthread_create(&a, NULL, bump, arena);
            pthread_create(&b, NULL, bump, arena + gap);
            pthread_join(a, NULL); pthread_join(b, NULL);
            t = now_ns() - t; if (t < best) best = t;
        }
        printf("%14d %10.0f\n", gap, best / 1e6);
    }
}
