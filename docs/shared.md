# Shared frame ring

`brt_shared.FrameRing` transports variable-length byte frames through a
shared writable mapping. It supports one producer and one consumer, including
participants in different Linux processes. Both pins must address the same
backing region at the same offset. The library cannot verify backing identity.
Never run multiple producers or consumers on the same ring.

Use `frame_bytes(capacity, maximum)` to calculate the required size. Capacity
must be a power of two from 2 to 65536, maximum must be from 1 to 4096 bytes,
and the total region may not exceed 64 MiB. The offset must be eight-byte
aligned. `frame_memfd` creates a sized Linux memfd and returns an owned
descriptor. It uses `/proc/self/fd` to obtain the Blood descriptor. Map the
descriptor and obtain live pins before constructing a ring with `at`.

Call `initialize` with exclusive access before publishing the region to
other participants. Do not reinitialize a live ring. The producer calls
`try_push` and the consumer calls `try_pop`. A full or empty result leaves
the ring unchanged. Empty frames are valid. Oversized frames are rejected.
Corrupt geometry, counters or frame lengths are reported without consuming
the frame. Recovery requires stopping both participants and reinitializing
under exclusive access.

The header contains aligned head, tail, magic, capacity and maximum words.
Each slot contains a length word and padded payload words. The producer writes
payload and length before publishing tail. The consumer observes tail before
reading the slot and publishes head after copying the payload. Operations use
the shared pin's aligned u64 loads and stores. Counter arithmetic wraps at
64 bits. Keep the mapping and pin alive for every operation. Close pins before
closing the mappings.

The demo maps one memfd twice. Default mode is silent. Stress mode verifies
10,000 variable-size frames, using separate workers when available and
interleaving operations with one worker. It reports the frame and byte
counts in JSON.
