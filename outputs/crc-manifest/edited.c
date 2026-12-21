#include "manifest.h"
#include "crc_table.h"

/* table[k] stores eight CRC steps starting with the low byte k. */
static uint32_t checksum(const uint8_t *bytes, size_t length)
{
    uint32_t crc = UINT32_MAX;
    for (size_t i = 0; i < length; ++i) {
        uint8_t index = (uint8_t)(crc ^ bytes[i]);
        crc = (crc >> 8) ^ table[index];
    }
    return ~crc;
}

#include "verify.h"
