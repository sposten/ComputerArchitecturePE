// Four threads each add 1 to a shared counter a million times. Three ways.
#include "bench.h"
#include <stdatomic.h>
#define THREADS 4
#define EACH 1000000
static volatile long plain;            // volatile keeps the loop; it does NOT make it safe
static long locked;
static atomic_long atomic;
static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;

static void *f_plain(void *_)  { for (int i = 0; i < EACH; i++) plain++; return NULL; }
static void *f_locked(void *_) {
    for (int i = 0; i < EACH; i++) {
        pthread_mutex_lock(&lock);
        locked++;
        pthread_mutex_unlock(&lock);
    }
    return NULL;
}
static void *f_atomic(void *_) { for (int i = 0; i < EACH; i++) atomic_fetch_add(&atomic, 1); return NULL; }

static double run(void *(*f)(void *)) {
    pthread_t t[THREADS];
    double start = now_ns();
    for (int i = 0; i < THREADS; i++) pthread_create(&t[i], NULL, f, NULL);
    for (int i = 0; i < THREADS; i++) pthread_join(t[i], NULL);
    return (now_ns() - start) / 1e6;
}
int main(void) {
    double ms = run(f_plain);
    printf("expected   %8d\nplain      %8ld  %6.1f ms\n", THREADS * EACH, plain, ms);
    ms = run(f_locked); printf("mutex      %8ld  %6.1f ms\n", locked, ms);
    ms = run(f_atomic); printf("atomic     %8ld  %6.1f ms\n", (long)atomic, ms);
}
