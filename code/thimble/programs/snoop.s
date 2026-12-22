# Try to turn off interrupts from user mode, then try to print by storing to the UART.
    li   t0, 0
    csrw mstatus, t0            # privileged: should trap
    li   a7, 2
    ecall
