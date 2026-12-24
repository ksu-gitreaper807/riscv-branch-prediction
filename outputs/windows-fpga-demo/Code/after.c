int sum_sensor_packet(const unsigned char packet[16])
{
    int sum = 0;

    for (unsigned i = 0; i < 16; i += 4) {
        unsigned x = packet[i];
        if (x == 255u) return -1;
        if (x >= 128u) sum += x;

        x = packet[i + 1];
        if (x == 255u) return -1;
        if (x >= 128u) sum += x;

        x = packet[i + 2];
        if (x == 255u) return -1;
        if (x >= 128u) sum += x;

        x = packet[i + 3];
        if (x == 255u) return -1;
        if (x >= 128u) sum += x;
    }

    return sum;
}
