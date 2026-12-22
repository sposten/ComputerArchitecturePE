// The same work on shuffled and on sorted data: only the branch pattern changes.
#include "bench.h"
#define N 65536
static int cmp(const void *a, const void *b) { return *(const int *)a - *(const int *)b; }

__attribute__((noinline)) static long count_big(const int *v) {
    long sum = 0;
    for (int i = 0; i < N; i++)
        if (v[i] >= 128) { sum += v[i]; __asm__ volatile(""); }   // the empty asm keeps this a real branch
    return sum;
}
int main(void) {
    prefer_fast_cores();
    static int v[N];
    uint32_t s = 7;
    for (int i = 0; i < N; i++) v[i] = next_random(&s) >> 8 & 255;
    for (int sorted = 0; sorted < 2; sorted++) {
        if (sorted) qsort(v, N, sizeof *v, cmp);
        double best = 1e18;
        long sum = 0;
        for (int r = 0; r < 200; r++) {
            double t = now_ns();
            sum = count_big(v);
            t = now_ns() - t; if (t < best) best = t;
        }
        printf("%-9s %5.2f ns per element  (sum %ld)\n", sorted ? "sorted" : "shuffled", best / N, sum);
    }
}
