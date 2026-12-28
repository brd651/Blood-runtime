#include <stdint.h>
uint64_t probe_word(const uint64_t *p) { return (uint64_t)(uintptr_t)p; }
uint64_t probe_byte(const uint8_t *p) { return (uint64_t)(uintptr_t)p; }
