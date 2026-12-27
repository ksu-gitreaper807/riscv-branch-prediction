extern int sum_sensor_packet(const unsigned char packet[16]);

static const unsigned char fixture[16] = {
    128, 141, 0, 156, 169, 12, 35, 48,
    180, 67, 199, 224, 83, 254, 101, 127
};

static int reference(const unsigned char packet[16])
{
    int total = 0;
    for (unsigned i = 0; i < 16; ++i) {
        unsigned value = packet[i];
        if (value == 255)
            return -1;
        if (value >= 128)
            total += value;
    }
    return total;
}

static int differs(const unsigned char packet[16])
{
    return sum_sensor_packet(packet) != reference(packet);
}

int demo_main(void)
{
    unsigned char packet[16];
    if (sum_sensor_packet(fixture) != 1451)
        return 1;

    for (unsigned value = 0; value < 256; ++value) {
        for (unsigned i = 0; i < 16; ++i)
            packet[i] = value;
        if (differs(packet))
            return 2;
    }

    for (unsigned position = 0; position < 16; ++position) {
        for (unsigned i = 0; i < 16; ++i)
            packet[i] = fixture[i];
        for (unsigned value = 0; value < 256; ++value) {
            packet[position] = value;
            if (differs(packet))
                return 3;
        }
    }

    unsigned rng = 0x9141b659u;
    for (unsigned test = 0; test < 4096; ++test) {
        for (unsigned i = 0; i < 16; ++i) {
            rng ^= rng << 13;
            rng ^= rng >> 17;
            rng ^= rng << 5;
            unsigned value = rng & 255u;
            packet[i] = (value == 255u && (test & 1u)) ? 254u : value;
        }
        if (differs(packet))
            return 4;
    }
    return 0;
}
