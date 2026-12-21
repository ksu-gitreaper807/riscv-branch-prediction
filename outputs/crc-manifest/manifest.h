#include <stdint.h>
#include <stddef.h>
struct file_entry { const char *name; const uint8_t *bytes; size_t length; uint32_t expected; };
static const uint8_t empty[] = {0};
static const uint8_t check_digits[] = {49, 50, 51, 52, 53, 54, 55, 56, 57};
static const uint8_t settings[] = {115, 97, 109, 112, 108, 101, 95, 114, 97, 116, 101, 61, 52, 56, 48, 48, 48, 10, 99, 104, 97, 110, 110, 101, 108, 115, 61, 50, 10};
static const uint8_t audio_block[] = {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69, 70, 71, 72, 73, 74, 75, 76, 77, 78, 79, 208, 81, 82, 83, 84, 85, 86, 87, 88, 89, 90, 91, 92, 93, 94, 95, 96, 97, 98, 99, 100, 101, 102, 103, 104, 105, 106, 107, 108, 109, 110, 111, 112, 113, 114, 115, 116, 117, 118, 119, 120, 121, 122, 123, 124, 125, 126, 127};
static const struct file_entry manifest[] = {
    {"empty", empty, 0, 0x00000000u},
    {"check_digits", check_digits, 9, 0xcbf43926u},
    {"settings", settings, 29, 0x5371ff56u},
    {"audio_block", audio_block, 128, 0x24650d57u},
};
enum { FILE_COUNT = sizeof manifest / sizeof manifest[0] };
static const uint32_t reference_crc[] = {0x00000000u, 0xcbf43926u, 0x5371ff56u, 0xfd610bc5u};
