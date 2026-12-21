/* Sum high readings in a 16-byte sensor packet. 255 means fault. */
.option norvc
.section .text.init, "ax"
.globl _start, region_begin, region_end
_start:
    li   s1, 1            /* run twice: first call and immediate repeat */
prepare:
    la   t0, packet
    li   t1, 0            /* sum */
    li   t5, 255          /* disconnected sensor */

region_begin:
    /* Assemble one copy per byte of the fixed-size packet. */
    .irp offset,0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15
        lbu  t2, \offset(t0)
        beq  t2, t5, bad_packet
        srli t4, t2, 7         /* byte >= 128 gives 1 */
        neg  t4, t4            /* expand to all ones or zero */
        and  t4, t4, t2        /* keep this reading or contribute zero */
        add  t1, t1, t4
    .endr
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
