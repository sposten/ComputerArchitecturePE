# Print the primes below 60 as two digits. RV32I has no divide, so subtract.
    li   s0, 2                  # candidate
next:
    li   s1, 2                  # trial divisor
trial:
    beq  s1, s0, prime          # nothing divided it
    mv   t0, s0
reduce:                         # t0 = s0 mod s1, by repeated subtraction
    sub  t0, t0, s1
    bgt  t0, x0, reduce
    beqz t0, advance            # divides exactly: not prime
    addi s1, s1, 1
    j    trial
prime:
    li   t1, 48                 # '0'
    mv   t2, s0
    li   t3, 10
tens:
    blt  t2, t3, ones
    addi t2, t2, -10
    addi t1, t1, 1
    j    tens
ones:
    la   a0, text
    sb   t1, 0(a0)
    addi t2, t2, 48
    sb   t2, 1(a0)
    li   a1, 3
    li   a7, 1                  # write
    ecall
advance:
    addi s0, s0, 1
    li   t0, 60
    blt  s0, t0, next
    li   a7, 2                  # exit
    ecall
text: .asciz "00 "
