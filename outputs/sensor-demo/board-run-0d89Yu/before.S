/* Sum high readings in a 16-byte sensor packet. 255 means fault. */
.option norvc
.section .text.init, "ax"
.globl _start, region_begin, region_end
_start:
    li   s1, 1            /* run twice: first call and immediate repeat */
prepare:
    la   t0, packet
    li   t1, 0            /* sum */
    li   t3, 128          /* threshold */
    li   t5, 255          /* disconnected sensor */
    li   t6, 16

region_begin:
loop:
    lbu  t2, 0(t0)
    beq  t2, t5, bad_packet
    bltu t2, t3, next_reading  /* skip the add for a low reading */
    add  t1, t1, t2
next_reading:
    addi t0, t0, 1
    addi t6, t6, -1
    bnez t6, loop
region_end:
    li   t3, 1451
    bne  t1, t3, fail
    beqz s1, passed
    li   s1, 0
    j    prepare
passed:
    li   a0, 1
    j    finish
bad_packet:
    li   t1, -1
    j    region_end
fail:
    li   a0, 3
finish:
    la   t4, tohost
    sd   a0, 0(t4)
wait:
    j    wait

.section .data, "aw"
packet: .byte 128,141,0,156,169,12,35,48,180,67,199,224,83,254,101,127
.section .tohost, "aw", @progbits
.balign 64
.globl tohost, fromhost
tohost: .dword 0
.balign 64
fromhost: .dword 0
