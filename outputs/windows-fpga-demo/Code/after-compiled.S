sum_sensor_packet:
    80000000: li  a6, 0x0
    80000004: li  a5, 0x0
    80000008: li  a2, 0xff
    8000000c: li  a3, 0xc
    80000010: mv  a4, a6
    80000014: add a6, a0, a6
    80000018: lbu a7, 0x0(a6)
    8000001c: li  a1, -0x1
    80000020: beq a7, a2, 0x80000088 <sum_sensor_packet+0x88>
    80000024: lbu t0, 0x1(a6)
    80000028: beq t0, a2, 0x80000088 <sum_sensor_packet+0x88>
    8000002c: lbu t1, 0x2(a6)
    80000030: beq t1, a2, 0x80000088 <sum_sensor_packet+0x88>
    80000034: lbu a6, 0x3(a6)
    80000038: beq a6, a2, 0x80000088 <sum_sensor_packet+0x88>
    8000003c: slli    a1, a7, 0x38
    80000040: srai    a1, a1, 0x3f
    80000044: and a1, a1, a7
    80000048: add a1, a5, a1
    8000004c: slli    a5, t0, 0x38
    80000050: srai    a5, a5, 0x3f
    80000054: and a5, a5, t0
    80000058: slli    a7, t1, 0x38
    8000005c: srai    a7, a7, 0x3f
    80000060: and a7, a7, t1
    80000064: add a5, a5, a7
    80000068: add a1, a1, a5
    8000006c: slli    a5, a6, 0x38
    80000070: srai    a5, a5, 0x3f
    80000074: and a5, a5, a6
    80000078: addw    a5, a1, a5
    8000007c: addi    a6, a4, 0x4
    80000080: mv  a1, a5
    80000084: bltu    a4, a3, 0x80000010 <sum_sensor_packet+0x10>
    80000088: mv  a0, a1
    8000008c: ret
