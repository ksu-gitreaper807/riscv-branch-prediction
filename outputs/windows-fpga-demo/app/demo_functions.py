sensor_before_c = r"""int sum_sensor_packet(const unsigned char packet[16])
{
    int sum = 0;
    for (unsigned i = 0; i < 16; ++i) {
        unsigned x = packet[i];
        if (x == 255)
            return -1;
        if (x >= 128)
            sum += x;
    }
    return sum;
}"""
sensor_before_asm = r"""sum_sensor_packet:
    mv   t0, a0
    li   t1, 0
    li   t3, 128
    li   t5, 255
    li   t6, 16
.Lread:
    lbu  t2, 0(t0)
    beq  t2, t5, .Lfault
    bltu t2, t3, .Lnext
    add  t1, t1, t2
.Lnext:
    addi t0, t0, 1
    addi t6, t6, -1
    bnez t6, .Lread
    mv   a0, t1
    ret
.Lfault:
    li   a0, -1
    ret"""
sensor_after_c = r"""int sum_sensor_packet(const unsigned char packet[16])
{
    int sum = 0;
#define ADD_READING(i)                          \
    {                                           \
        unsigned x = packet[i];                 \
        if (x == 255) return -1;                \
        unsigned mask = 0u - (x >> 7);           \
        sum += x & mask;                        \
    }
    ADD_READING(0)  ADD_READING(1)
    ADD_READING(2)  ADD_READING(3)
    ADD_READING(4)  ADD_READING(5)
    ADD_READING(6)  ADD_READING(7)
    ADD_READING(8)  ADD_READING(9)
    ADD_READING(10) ADD_READING(11)
    ADD_READING(12) ADD_READING(13)
    ADD_READING(14) ADD_READING(15)
#undef ADD_READING
    return sum;
}"""
sensor_after_asm = r"""sum_sensor_packet:
    mv   t0, a0
    li   t1, 0
    li   t5, 255
    .irp i,0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15
        lbu  t2, \i(t0)
        beq  t2, t5, .Lfault
        srli t4, t2, 7
        neg  t4, t4
        and  t4, t4, t2
        add  t1, t1, t4
    .endr
    mv   a0, t1
    ret
.Lfault:
    li   a0, -1
    ret"""
line_before_c = r"""unsigned count_newlines(const unsigned char text[128])
{
    const unsigned char *p = text;
    const unsigned char *end = text + 128;
    unsigned count = 0;

    do {
        count += (*p == '\n');
        ++p;
    } while (p != end);

    return count;
}"""
line_before_asm = r"""count_newlines:
    mv   t0, a0
    li   t1, 128
    add  t1, t1, t0
    li   t2, 0
.Lscan:
    lbu  t3, 0(t0)
    xori t3, t3, 10
    seqz t3, t3
    add  t2, t2, t3
    addi t0, t0, 1
    bne  t0, t1, .Lscan
    mv   a0, t2
    ret"""
line_after_c = r"""unsigned count_newlines(const unsigned char text[128])
{
    const unsigned char *p = text;
    const unsigned char *end = text + 128;
    unsigned count = 0;

    for (;;) {
        count += (*p == '\n');
        ++p;
        if (p == end)
            return count;
    }
}"""
line_after_asm = r"""count_newlines:
    mv   t0, a0
    li   t1, 128
    add  t1, t1, t0
    li   t2, 0
.Lscan:
    lbu  t3, 0(t0)
    xori t3, t3, 10
    seqz t3, t3
    add  t2, t2, t3
    addi t0, t0, 1
    beq  t0, t1, .Ldone
    j    .Lscan
.Ldone:
    mv   a0, t2
    ret"""

FUNCTIONS = {
    ("sensor", "before"): (sensor_before_c, sensor_before_asm),
    ("sensor", "after"): (sensor_after_c, sensor_after_asm),
    ("line", "before"): (line_before_c, line_before_asm),
    ("line", "after"): (line_after_c, line_after_asm),
}
