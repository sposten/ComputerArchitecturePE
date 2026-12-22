# A selfish program: prints a dot, burns time, and never yields.
    li   s0, 6
again:
    la   a0, dot
    li   a1, 1
    li   a7, 1                  # write
    ecall
    li   t0, 400
burn:
    addi t0, t0, -1
    bnez t0, burn
    addi s0, s0, -1
    bnez s0, again
    li   a7, 2                  # exit
    ecall
dot: .asciz "."
