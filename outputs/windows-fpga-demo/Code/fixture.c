extern int sum_sensor_packet(const unsigned char packet[16]);

static const unsigned char packet[16] = {
    128, 141, 0, 156, 169, 12, 35, 48,
    180, 67, 199, 224, 83, 254, 101, 127
};

int demo_main(void)
{
    int first = sum_sensor_packet(packet);
    int second = sum_sensor_packet(packet);
    return first != 1451 || second != 1451;
}
