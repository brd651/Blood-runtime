# Buffers and queues

The `brt_buffers` package provides a thread-safe bounded FIFO of numeric handles, a reusable fixed-size byte pool and checked ring layout arithmetic. Each handle has a byte charge supplied by the caller. The queue owns the handle value, while the caller manages the external resource it identifies.

## Queue

Create with `Queue.new(items, bytes)`. Both limits must be positive and the item limit may be at most 1,048,576. Share a reference using `Queue.share` and consume each reference with `Queue.release`.

- `try_push(Entry { value, bytes })` returns a `PushResult` and refuses work when full. Use `push_collect` for lossy policies.
- `push_collect(entry, policy)` returns the result and a vector of displaced entries. With `DropNewest`, the vector contains the rejected entry. With `DropOldest`, it contains every evicted entry in FIFO order. An entry larger than the entire byte limit is always rejected. For a refusal or closed queue, the caller retains the incoming entry.
- `pop()` returns the next entry or `None`. `close()` prevents new pushes and allows existing entries to drain. `stats()` returns current item and byte counts plus cumulative accepted, refused and dropped counts.
- `push_until(entry, deadline, token)` and `pop_until(deadline, token)` use the caller's monotonic clock and cancellation token. The deadline is an absolute nanosecond timestamp in that clock's domain. These methods use cooperative sleeps of up to one millisecond between attempts. Closing is observed on the next attempt. Failed push attempts contribute to the refusal counter, including retries.

The byte charge is bookkeeping. The caller must charge the actual resource size and must release any displaced or rejected resource. Closing or releasing a queue does not release external resources. Drain it before releasing the final reference.

## Buffer pool

`BufferPool.new(slots, size, budget)` allocates fixed-size blocks after checking that their combined payload fits the budget. The budget excludes allocator and metadata overhead. `acquire()` returns a generation-checked `Lease` or `None` when exhausted. Each checkout clears the block.

`write(lease, offset, data)` checks bounds and ownership. `read_bytes(lease, offset, count)` returns an owned copy. `return_slot(lease)` invalidates the lease and returns the block for reuse. Leases carry a process-local pool ID and generation. Cross-pool, stale and duplicate returns are rejected. Share and release pool references with `BufferPool.share` and `BufferPool.release`.

Leases are copyable identifiers. The caller must arrange for all readers to finish before returning a slot. A lease does not keep the pool alive. Keep a pool reference until all leases are returned. Reading and writing use the pool mutex and copy bytes, so no raw buffer pointer can escape.

For an operation that must keep the allocation alive after submission, use the [owned buffer pool in `brt_memory`](memory.md). Its checked-out buffer retains its pool until the owner explicitly releases it.

## Layout

`slot_offset(sequence, slots, stride, header)` returns a checked offset using modulo indexing. `ring_bytes(slots, stride, header)` checks multiplication and addition for overflow. Both reject zero slots or stride. These helpers do not synchronize device memory or implement interprocess ownership.

## Verification

Native tests cover wrap, byte limits, lossy displacement, stale and cross-pool leases, zeroing, bounds and concurrent producer/consumer shutdown. The tests were run using Blood 0.0.22, 0.0.24 and 0.0.25 on Linux x86-64. Test the caller's ownership protocol and measure throughput for high-rate workloads. Device memory and interprocess ordering require separate qualification.

The sustained overload test pushes 12,000 variable-size entries into a 17-item, 61-byte queue. It tracks observed item and byte high-water marks, checks both limits after every push, and accounts for all delivered and displaced entries using both counts and the sum of entry IDs. The test passed independently on 0.0.24 and 0.0.25.

The `examples/pipeline` application exercises a finite burst of eight entries into a four-entry queue, then a slow consumer drains it. Each accepted payload is returned to the pool only after the consumer finishes reading. Dropped payloads are returned immediately. Four rounds produce deterministic JSON with 32 inputs, 16 writes and 16 drops. The example uses scoped tasks when the task width is at least two and a serial path otherwise. It exits nonzero if validation fails. The burst and drain phases deliberately make the counts reproducible.
