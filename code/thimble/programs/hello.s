# Print a string on Thimble's serial port, then power off.
.equ UART, 0x10000000
.equ FINISHER, 0x00100000

start:
    la   a0, message
    li   a1, UART
loop:
    lbu  t0, 0(a0)          # next character
    beqz t0, done           # a zero byte ends the string
    sb   t0, 0(a1)          # storing to the UART address prints it
    addi a0, a0, 1
    j    loop
done:
    li   t1, FINISHER
    li   t2, 0x5555
    sw   t2, 0(t1)          # power off
message:
    .asciz "Hello from Thimble!\n"
