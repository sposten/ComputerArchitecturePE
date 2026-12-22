# A badly behaved program. First it asks the kernel to leak its memory,
# then it tries to overwrite the kernel directly.
    li   a0, 0x80000000         # the kernel's own code
    li   a1, 64
    li   a7, 1                  # write
    ecall
    li   t0, -1
    bne  a0, t0, attack         # -1 means the kernel refused
    la   a0, refused
    li   a1, 9
    li   a7, 1
    ecall
attack:
    li   t0, 0x80000000
    sw   x0, 0(t0)              # this store must never land
    li   a7, 2
    ecall
refused: .asciz "(denied) "
