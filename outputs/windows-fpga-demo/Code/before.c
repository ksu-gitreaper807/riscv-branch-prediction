int sum_sensor_packet(const unsigned char packet[16])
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
}
