# Async I/O failure handling

The queue owns its copied payloads. A submitted request retains its allocation until its original completion is collected. Cancellation only requests cancellation. Keep the descriptor open until completion.

Setup acquires metadata and mappings transactionally. Failures release acquired mappings and descriptors while preserving the errno from the failing operation. A failed submission is withdrawn only if the kernel has not advanced the submission head. An interrupted submission is retried.

Closing drains outstanding requests. If draining fails unexpectedly, completed buffers and queue metadata are reclaimed. Pending buffers are retained until process exit because the kernel may still reference them. The original drain error is returned. A blocking operation can cause close to wait indefinitely.

The private tests in [uring.blood](../packages/asyncio/uring.blood) exercise allocation failure, each mapping failure stage using local file mappings, shared mapping cleanup, submission outcome classification, and rollback of writes and cancellation attempts on a synthetic queue with an invalid ring descriptor. A separate test injects an unexpected completion during close. The tests check `/proc/self/maps` for named memory files during the run and verify that no mappings remain after failure or close. The [external fault tests](../packages/asyncio/fault_tests.blood) check the zero-depth case. These tests do not require permission to create an io_uring. Actual ring operation still requires kernel permission.

## Draining without consuming the queue

`drain_until` leaves the owner intact on an elapsed deadline or error. The [strict drain check](drain-demo.md) covers a stalled read, a successful retry, mixed completions and cancellation. Private tests also inject a malformed completion and check that the shared completion head only advances after the queue accounts for the record. See [the drain contract](asyncio.md#deadline-aware-draining).
