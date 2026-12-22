// The same sum, walked along rows and down columns.
#include "bench.h"
#define N 8192
static int32_t m[N][N];                // 256 MiB

int main(void) {
    prefer_fast_cores();
    for (int r = 0; r < N; r++) for (int c = 0; c < N; c++) m[r][c] = r ^ c;
    double rows = 1e18, cols = 1e18;
    int64_t s1 = 0, s2 = 0;
    for (int run = 0; run < 5; run++) {
        double t = now_ns();
        s1 = 0;
        for (int r = 0; r < N; r++) for (int c = 0; c < N; c++) s1 += m[r][c];
        t = now_ns() - t; if (t < rows) rows = t;
        t = now_ns();
        s2 = 0;
        for (int c = 0; c < N; c++) for (int r = 0; r < N; r++) s2 += m[r][c];
        t = now_ns() - t; if (t < cols) cols = t;
    }
    printf("rows    %7.1f ms\ncolumns %7.1f ms  (%.0fx slower, same answer: %s)\n",
           rows / 1e6, cols / 1e6, cols / rows, s1 == s2 ? "yes" : "NO");
}
