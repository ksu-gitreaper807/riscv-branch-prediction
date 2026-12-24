    .section .text
    .globl _start
_start:
    call demo_main
    li a7, 93
    ecall
