// Touch the same number of bytes-with-gaps: how does cost per touch change with the gap?
#include "bench.h"
#define SIZE (256u << 20)              // 256 MiB, far bigger than any cache here

int main(void) {
    prefer_fast_cores();
    char *a = malloc(SIZE);
    memset(a, 1, SIZE);
    printf("%8s %10s\n", "stride", "ns/touch");
    for (size_t stride = 4; stride <= 4096; stride *= 2) {
        double best = 1e18;
        size_t touches = SIZE / stride;
        for (int r = 0; r < 5; r++) {
            double t = now_ns();
            for (size_t i = 0; i < SIZE; i += stride)
                (*(volatile int *)(a + i))++;         // volatile: do every one, no SIMD
            t = now_ns() - t;
            if (t < best) best = t;
        }
        printf("%8zu %10.2f\n", stride, best / touches);
    }
}
