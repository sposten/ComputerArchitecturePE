# Bobbin: a tiny preemptive kernel for Thimble.
# The loader passes a0 = number of programs, a1 = time slice in ticks (0 = no timer).
# Program n lives at 0x80010000 + n * 0x10000 and may touch only its own 64 KiB.

.equ UART,      0x10000000
.equ FINISHER,  0x00100000
.equ MTIMECMP,  0x02004000
.equ MTIME,     0x0200BFF8
.equ USER_BASE, 0x80010000
.equ USER_SIZE, 0x00010000

# Process control block (PCB), 256 bytes each: word 0 = saved pc, word n = saved xn, then:
.equ STATE, 128             # 1 = ready, 0 = finished
.equ LOW,   132             # first address this process may touch
.equ HIGH,  136             # one past the last
.equ PID,   140

boot:
    la   sp, kstack_top
    la   t0, nproc
    sw   a0, 0(t0)
    sw   a1, 4(t0)              # the time slice, stored right after nproc
    la   t0, trap
    csrw mtvec, t0              # every trap lands at 'trap'
    la   t1, pcbs
    li   t2, USER_BASE
    li   t3, USER_SIZE
    li   t4, 0
make_pcb:                       # one PCB per program
    sw   t2, 0(t1)              # start at the first instruction
    sw   t2, LOW(t1)
    add  t5, t2, t3
    sw   t5, HIGH(t1)
    sw   t5, 8(t1)              # x2 = sp = top of its own memory
    sw   t4, PID(t1)
    li   t6, 1
    sw   t6, STATE(t1)
    mv   t2, t5
    addi t1, t1, 256
    addi t4, t4, 1
    blt  t4, a0, make_pcb
    li   t0, 0x80
    csrw mie, t0                # allow timer interrupts
    li   t0, 0x0F00             # PMP: entry 0 = no access, entry 1 = read+write+execute
    csrw pmpcfg0, t0
    la   s0, pcbs
    j    run                    # start program 0

# ---- every interrupt, exception and system call arrives here ----
trap:
    csrrw t6, mscratch, t6      # t6 = this process's PCB; its own t6 is parked in mscratch
    sw   x1, 4(t6)
    sw   x2, 8(t6)
    sw   x3, 12(t6)
    sw   x4, 16(t6)
    sw   x5, 20(t6)
    sw   x6, 24(t6)
    sw   x7, 28(t6)
    sw   x8, 32(t6)
    sw   x9, 36(t6)
    sw   x10, 40(t6)
    sw   x11, 44(t6)
    sw   x12, 48(t6)
    sw   x13, 52(t6)
    sw   x14, 56(t6)
    sw   x15, 60(t6)
    sw   x16, 64(t6)
    sw   x17, 68(t6)
    sw   x18, 72(t6)
    sw   x19, 76(t6)
    sw   x20, 80(t6)
    sw   x21, 84(t6)
    sw   x22, 88(t6)
    sw   x23, 92(t6)
    sw   x24, 96(t6)
    sw   x25, 100(t6)
    sw   x26, 104(t6)
    sw   x27, 108(t6)
    sw   x28, 112(t6)
    sw   x29, 116(t6)
    sw   x30, 120(t6)
    csrr t0, mscratch
    sw   t0, 124(t6)
    csrr t0, mepc
    sw   t0, 0(t6)
    mv   s0, t6                 # s0 = current PCB from here on
    la   sp, kstack_top
    csrr s1, mcause
    bltz s1, schedule           # top bit set: the timer went off
    li   t0, 8
    bne  s1, t0, kill           # not a system call either: the program did something bad

# ---- system calls: number in a7, arguments in a0 and a1, result in a0 ----
    lw   t0, 0(s0)
    addi t0, t0, 4              # resume after the ecall, not at it
    sw   t0, 0(s0)
    li   t0, 1
    beq  a7, t0, sys_write
    li   t0, 2
    beq  a7, t0, sys_exit
    li   t0, 3
    beq  a7, t0, schedule       # yield: just pick someone else
    li   t0, 4
    beq  a7, t0, sys_getpid
    li   a0, -1                 # unknown call
    j    sys_return

sys_getpid:
    lw   a0, PID(s0)
    j    sys_return

sys_write:                      # write(buffer, length)
    lw   t0, LOW(s0)            # never trust a pointer from user mode
    lw   t1, HIGH(s0)
    bltu a0, t0, bad_pointer
    bgeu a0, t1, bad_pointer
    sub  t1, t1, a0             # bytes left before the end of its memory
    bgtu a1, t1, bad_pointer
    mv   s2, a1
    call print
    mv   a0, s2                 # return the number of bytes written
    j    sys_return
bad_pointer:
    li   a0, -1
sys_return:
    sw   a0, 40(s0)             # the caller will find this in a0
    j    resume                 # same process keeps its time slice

sys_exit:
    sw   x0, STATE(s0)
    la   a0, msg_exit
    j    report
kill:
    sw   x0, STATE(s0)
    la   a0, msg_kill
report:                         # "[bobbin] pid N exited" or "... killed: cause C, address A"
    call puts
    lw   a0, PID(s0)
    call puthex
    li   t0, 8
    beq  s1, t0, end_line
    la   a0, msg_cause
    call puts
    mv   a0, s1
    call puthex
    la   a0, msg_addr
    call puts
    csrr a0, mtval
    call puthex
end_line:
    la   a0, newline
    call puts

# ---- round robin: take the next ready PCB after the current one ----
schedule:
    la   t0, nproc
    lw   t1, 0(t0)
    la   t2, pcbs
    slli t3, t1, 8
    add  t3, t2, t3             # t3 = end of the table
    mv   t4, t1                 # look at each PCB at most once
next_pcb:
    addi s0, s0, 256
    bltu s0, t3, no_wrap
    mv   s0, t2
no_wrap:
    lw   t5, STATE(s0)
    bnez t5, run
    addi t4, t4, -1
    bnez t4, next_pcb
    la   a0, msg_done           # nobody is left
    call puts
    li   t0, FINISHER
    li   t1, 0x5555
    sw   t1, 0(t0)

# ---- hand the machine to the process in s0 ----
run:
    lw   t0, LOW(s0)            # move the memory fence around this process
    srli t0, t0, 2
    csrw pmpaddr0, t0
    lw   t0, HIGH(s0)
    srli t0, t0, 2
    csrw pmpaddr1, t0
    la   t0, slice
    lw   t0, 0(t0)
    beqz t0, resume             # slice 0: cooperative mode, no alarm
    li   t1, MTIME
    lw   t2, 0(t1)
    add  t2, t2, t0
    li   t1, MTIMECMP
    sw   t2, 0(t1)              # wake me one slice from now
    sw   x0, 4(t1)
resume:
    csrw mscratch, s0
    lw   t0, 0(s0)
    csrw mepc, t0
    li   t0, 0x1800
    csrrc x0, mstatus, t0       # previous mode = user, so mret drops privilege
    mv   t6, s0
    lw   x1, 4(t6)
    lw   x2, 8(t6)
    lw   x3, 12(t6)
    lw   x4, 16(t6)
    lw   x5, 20(t6)
    lw   x6, 24(t6)
    lw   x7, 28(t6)
    lw   x8, 32(t6)
    lw   x9, 36(t6)
    lw   x10, 40(t6)
    lw   x11, 44(t6)
    lw   x12, 48(t6)
    lw   x13, 52(t6)
    lw   x14, 56(t6)
    lw   x15, 60(t6)
    lw   x16, 64(t6)
    lw   x17, 68(t6)
    lw   x18, 72(t6)
    lw   x19, 76(t6)
    lw   x20, 80(t6)
    lw   x21, 84(t6)
    lw   x22, 88(t6)
    lw   x23, 92(t6)
    lw   x24, 96(t6)
    lw   x25, 100(t6)
    lw   x26, 104(t6)
    lw   x27, 108(t6)
    lw   x28, 112(t6)
    lw   x29, 116(t6)
    lw   x30, 120(t6)
    lw   x31, 124(t6)           # t6 itself goes last
    mret

# ---- small helpers ----
puts:                           # print the zero-terminated string at a0
    li   t0, UART
puts_loop:
    lbu  t1, 0(a0)
    beqz t1, puts_end
    sb   t1, 0(t0)
    addi a0, a0, 1
    j    puts_loop
puts_end:
    ret
print:                          # print a1 bytes starting at a0
    li   t0, UART
    add  t2, a0, a1
print_loop:
    beq  a0, t2, puts_end
    lbu  t1, 0(a0)
    sb   t1, 0(t0)
    addi a0, a0, 1
    j    print_loop
puthex:                         # print a0 in hex without leading zeros
    li   t0, UART
    li   t1, 28
skip_zeros:
    srl  t2, a0, t1
    bnez t2, digit
    beqz t1, digit
    addi t1, t1, -4
    j    skip_zeros
digit:
    srl  t2, a0, t1
    andi t2, t2, 15
    addi t2, t2, 48             # '0'
    li   t3, 58
    blt  t2, t3, emit
    addi t2, t2, 39             # 'a' - '9' - 1
emit:
    sb   t2, 0(t0)
    addi t1, t1, -4
    bgez t1, digit
    ret

msg_exit:  .asciz "\n[bobbin] exited: pid "
msg_kill:  .asciz "\n[bobbin] killed: pid "
msg_cause: .asciz ", cause "
msg_addr:  .asciz ", address 0x"
msg_done:  .asciz "[bobbin] nothing left to run, powering off\n"
newline:   .asciz "\n"
.align 4
nproc:  .word 0
slice:  .word 0
.align 8
pcbs:   .space 2048             # room for 8 processes
.space 1024                     # the kernel's own stack
kstack_top:
