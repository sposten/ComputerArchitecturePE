// Memory ordering litmus tests. Two threads run at once, a million times each.
//   Store buffering:  T1: x=1; r1=y      T2: y=1; r2=x      can r1 == r2 == 0?
//   Message passing:  T1: data=1; flag=1 T2: r1=flag; r2=data   can r1 == 1, r2 == 0?
#include "bench.h"
#include <stdatomic.h>
#define ROUNDS 1000000
static _Alignas(256) atomic_int x;
static _Alignas(256) atomic_int y;
static _Alignas(256) atomic_int gate, done;
static int r1, r2, mode;

static void body(int who) {
    switch (mode * 2 + who) {
    case 0: atomic_store_explicit(&x, 1, memory_order_relaxed); r1 = atomic_load_explicit(&y, memory_order_relaxed); break;
    case 1: atomic_store_explicit(&y, 1, memory_order_relaxed); r2 = atomic_load_explicit(&x, memory_order_relaxed); break;
    case 2: atomic_store(&x, 1); r1 = atomic_load(&y); break;      // sequentially consistent
    case 3: atomic_store(&y, 1); r2 = atomic_load(&x); break;
    case 4: atomic_store_explicit(&x, 1, memory_order_relaxed); atomic_store_explicit(&y, 1, memory_order_relaxed); break;
    case 5: r1 = atomic_load_explicit(&y, memory_order_relaxed); r2 = atomic_load_explicit(&x, memory_order_relaxed); break;
    case 6: atomic_store_explicit(&x, 1, memory_order_relaxed); atomic_store_explicit(&y, 1, memory_order_release); break;
    case 7: r1 = atomic_load_explicit(&y, memory_order_acquire); r2 = atomic_load_explicit(&x, memory_order_relaxed); break;
    }
}
static void *helper(void *_) {
    prefer_fast_cores();
    for (int i = 1; i <= ROUNDS; i++) {
        while (atomic_load(&gate) != i) {}
        body(1);
        atomic_store(&done, i);
    }
    return NULL;
}
int main(void) {
    prefer_fast_cores();
    const char *name[] = {"store buffering, relaxed", "store buffering, seq_cst", "message passing, relaxed", "message passing, acq/rel"};
    for (mode = 0; mode < 4; mode++) {
        pthread_t t;
        long odd = 0;
        atomic_store(&gate, 0); atomic_store(&done, 0);
        pthread_create(&t, NULL, helper, NULL);
        for (int i = 1; i <= ROUNDS; i++) {
            atomic_store(&x, 0); atomic_store(&y, 0);
            atomic_store(&gate, i);
            for (volatile int d = 0; d < i % 40; d++) {}           // vary the timing
            body(0);
            while (atomic_load(&done) != i) {}
            odd += mode < 2 ? (r1 == 0 && r2 == 0) : (r1 == 1 && r2 == 0);
        }
        pthread_join(t, NULL);
        printf("%s: %7ld surprises in %d\n", name[mode], odd, ROUNDS);
    }
}
