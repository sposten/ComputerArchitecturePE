// What do a function call, a system call and a context switch cost?
#include "bench.h"
#include <sys/wait.h>
#include <unistd.h>

__attribute__((noinline)) static int plain_call(int v) { __asm__ volatile(""); return v + 1; }

int main(void) {
    prefer_fast_cores();
    enum { N = 2000000, TRIPS = 100000 };
    double call = 1e18, sys = 1e18, trip = 1e18, t;
    int v = 0;
    for (int r = 0; r < 5; r++) {
        t = now_ns(); for (int i = 0; i < N; i++) v = plain_call(v);
        t = (now_ns() - t) / N; if (t < call) call = t;
        t = now_ns(); for (int i = 0; i < N; i++) v += getppid();
        t = (now_ns() - t) / N; if (t < sys) sys = t;
    }
    int ping[2], pong[2];
    char c = 'x';
    if (pipe(ping) || pipe(pong)) return 1;
    if (fork() == 0) {                                 // the child echoes every byte
        close(ping[1]);
        while (read(ping[0], &c, 1) == 1) if (write(pong[1], &c, 1) != 1) break;
        _exit(0);
    }
    for (int r = 0; r < 3; r++) {
        t = now_ns();
        for (int i = 0; i < TRIPS; i++) if (write(ping[1], &c, 1) != 1 || read(pong[0], &c, 1) != 1) return 1;
        t = (now_ns() - t) / TRIPS; if (t < trip) trip = t;
    }
    close(ping[1]);
    wait(NULL);
    printf("function call        %8.1f ns\nsystem call          %8.1f ns\npipe round trip      %8.1f ns  (two processes, four system calls)\n", call, sys, trip);
    return v == 42;
}
