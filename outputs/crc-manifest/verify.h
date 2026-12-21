/* Identical verification and reporting code in both executables. */
struct audit_result {
    uint32_t crc;
    unsigned matches_manifest;
};

static volatile struct audit_result results[FILE_COUNT];

unsigned verify_manifest(void)
{
    unsigned failures = 0;
    for (size_t i = 0; i < FILE_COUNT; ++i) {
        const struct file_entry *file = &manifest[i];
        uint32_t actual = checksum(file->bytes, file->length);
        results[i].crc = actual;
        results[i].matches_manifest = actual == file->expected;
        failures += actual != file->expected;
    }
    return failures;
}

/* Dry-run oracle, excluded from the timed verification region. */
unsigned check_results(void)
{
    for (size_t i = 0; i < FILE_COUNT; ++i) {
        if (results[i].crc != reference_crc[i] ||
            results[i].matches_manifest != (reference_crc[i] == manifest[i].expected))
            return 0;
    }
    return 1;
}
