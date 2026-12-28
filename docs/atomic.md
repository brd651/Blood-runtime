# Native atomic queues and shared mailboxes

`brt_atomic` provides atomic u64 words, bounded queues and a shared-map mailbox.

## Queue

`Queue.new` accepts power-of-two capacities from 2 to 1,048,576. `try_push` and `try_pop` perform bounded work with acquire/release ordering and return immediately on full or empty. Exactly one producer and one consumer may operate concurrently. Each participant can hold its own `share()` reference and must release it. Join participants before releasing their final references.

`MultiQueue` accepts the same capacities and supports multiple producers and consumers using sequence numbers and compare-and-exchange. A thread suspended after reserving a slot can delay other participants. It does not guarantee lock-free progress under arbitrary suspension. A false or None result can also reflect an in-progress reservation. Retry according to the application's backpressure policy.

Both constructors allocate storage once, sized to the requested capacity. The single-producer queue uses one atomic value per slot. MultiQueue also stores one sequence number per slot. At maximum capacity these arrays occupy about 8 MiB and 16 MiB respectively, plus ownership metadata. Use the smallest capacity that fits your backpressure budget.

## Shared mailbox

`Mailbox.at(pin, offset)` validates a 16-byte region aligned to eight bytes. Initialize once before publishing the mapping. Exactly one producer and one consumer may use the same mailbox. Pass pins covering the same underlying shared file and offset on every call. Different virtual addresses are supported. The file must remain mapped and at least as large as the region until all participants finish. Never truncate it during use. Pins are checked against the region bounds on every operation. Release pins before closing their mappings.

The state word is 0 when empty and 1 when full. A producer writes the payload then publishes the state using release ordering. The consumer acquires the state, reads the payload and releases the empty state. Initialization and recovery require exclusive access. A crashed participant can leave the mailbox full.

## Atomic words

`Word` supports load, store, fetch-add, fetch-and, fetch-or and compare-exchange with explicit Blood memory orderings. Fetch operations return the previous value. Compare-exchange returns the observed value and success. Observe Blood's restrictions on load, store and failure orderings.

## Verification

Run the package's native tests at scheduler width four. Tests that need two or four workers return early when the scheduler is narrower. The tests exercise FIFO wrap, atomic operations, concurrent producer/consumer ID accounting and two separate mappings of the same file. Physical device memory and cross-process crash recovery require separate qualification.

## Scalable shared queue

`SharedQueue.at(pin, offset, capacity)` describes a bounded SPSC queue in
a shared mapping. Capacity must be a power of two from 2 to 1,048,576.
Reserve 24 + 8 × capacity bytes at an eight-byte-aligned offset. Call
`initialize` before publishing the region. Each operation validates the
pin's bounds and the stored capacity. Pins must cover the same file region
on all participants. Hold a pin for the duration of each call and release
it before closing the mapping.

One producer owns the tail and one consumer owns the head. Each try
operation performs bounded work. The acquire loads and release stores of
the shared mapping publish payloads and acknowledge reuse. A full queue
returns false from push and an empty queue returns None from pop. Never
initialize, resize, truncate or reuse the region while participants are
active. A process crash requires exclusive recovery.

Tests exercise three complete wraps at capacities 1,024 and 4,096 using
two distinct mappings, and 10,000 ordered messages between two workers
at capacity 1,024.

## Stress qualification

Run `atomic_demo --stress` with at least four scheduler workers. It checks
10,000 ordered SPSC values, 10,000 values from two concurrent MultiQueue
producers, and 10,000 shared-queue values. Each producer's sequence is
verified independently. The shared queue uses a temporary file and releases
its pins before closing the mapping. The stress run has a 15-second
monotonic deadline (saturating on overflow) and exits nonzero on failure. It emits one JSON object
with `suite`, `passed`, `spsc_items`, `mpmc_items`, `shared_items` and
`elapsed_ns` on success. The default demo remains silent.

The native tests exercise FIFO wrap and reuse at capacities 1,024 and 4,096, invalid capacity rejection, and per-ID uniqueness with an atomic bitset under
two-producer/two-consumer contention. Worker tests skip when scheduler
capacity is insufficient. Stress qualification requires four workers. Their loops share a stop flag and deadline.

The [large queue check](queue-stress.md) runs two producers and two consumers at capacity 1,024. Native tests also exercise both constructors at capacity 1,048,576 and advance queue counters across the unsigned 64-bit boundary. The process timeout covers contention inside a single compare-and-exchange loop.
