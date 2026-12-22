CFLAGS = -std=c17 -O2 -Wall -Wextra -Wno-unused-parameter -Wno-unused-function -pthread
ifeq ($(shell uname),Linux)
CFLAGS += -D_GNU_SOURCE
endif
NAMES = latency stride matrix false_sharing page_faults race ordering switch_cost branches queue
all: $(addprefix bin/,$(NAMES))
bin/%: %.c bench.h
	@mkdir -p bin
	$(CC) $(CFLAGS) $< -o $@
run: all
	@for n in $(NAMES); do echo "== $$n"; ./bin/$$n; done
clean:
	rm -rf bin
