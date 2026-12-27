sum_sensor_packet:
    80000000: li  a1, 0x0
    80000004: li  a2, 0x10
    80000008: li  a3, 0xff
    8000000c: lbu a4, 0x0(a0)
    80000010: beq a4, a3, 0x80000038 <sum_sensor_packet+0x38>
    80000014: slli    a5, a4, 0x38
    80000018: srai    a5, a5, 0x3f
    8000001c: and a4, a5, a4
    80000020: addw    a1, a1, a4
    80000024: addi    a2, a2, -0x1
    80000028: addi    a0, a0, 0x1
    8000002c: bnez    a2, 0x8000000c <sum_sensor_packet+0xc>
    80000030: mv  a0, a1
    80000034: ret
    80000038: li  a0, -0x1
    8000003c: ret
