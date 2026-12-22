// A bounded buffer: producers wait when it is full, consumers wait when it is empty.
#include "bench.h"
#define SLOTS 4
#define ITEMS 100000
static int buf[SLOTS], count, head;
static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t not_full = PTHREAD_COND_INITIALIZER, not_empty = PTHREAD_COND_INITIALIZER;

static void put(int v) {
    pthread_mutex_lock(&lock);
    while (count == SLOTS) pthread_cond_wait(&not_full, &lock);   // while, never if
    buf[(head + count++) % SLOTS] = v;
    pthread_cond_signal(&not_empty);
    pthread_mutex_unlock(&lock);
}
static int take(void) {
    pthread_mutex_lock(&lock);
    while (count == 0) pthread_cond_wait(&not_empty, &lock);
    int v = buf[head];
    head = (head + 1) % SLOTS;
    count--;
    pthread_cond_signal(&not_full);
    pthread_mutex_unlock(&lock);
    return v;
}
static void *producer(void *_) { for (int i = 1; i <= ITEMS; i++) put(i); return NULL; }
static void *consumer(void *out) { for (int i = 0; i < ITEMS; i++) *(long *)out += take(); return NULL; }

int main(void) {
    pthread_t p[2], c[2];
    long sums[2] = {0};
    for (int i = 0; i < 2; i++) { pthread_create(&p[i], NULL, producer, NULL); pthread_create(&c[i], NULL, consumer, &sums[i]); }
    for (int i = 0; i < 2; i++) { pthread_join(p[i], NULL); pthread_join(c[i], NULL); }
    printf("consumed %ld, expected %ld\n", sums[0] + sums[1], 2L * ITEMS * (ITEMS + 1) / 2);
}
