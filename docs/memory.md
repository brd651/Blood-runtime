# brt_memory 2.0.0

Keep a record and its bytes at stable addresses while an operation owns them. Move the handles between queues, hold them through cancellation, and recover them when the operation finishes. The [library](../packages/memory/) uses Blood's standard library only. The [example](../examples/memory/main.blood) pairs a boxed record with a pooled buffer.

**One rule governs reuse.** The adapter must observe the original operation's terminal result before it finishes a request. A cancellation request, a timeout or a matching key alone cannot establish that the operating system has stopped accessing the data.

## Run it

Use Linux x86-64, the Blood version pinned in [workspace.blood](../workspace.blood), Clang 21 and Python 3.10+. Run the commands from the workspace root with `blood` on the path. Set `BLOOD_CC` to the Clang executable if needed. The external test uses a native Blood thread, pipes and an anonymous file.

~~~sh
blood build memory_demo.main --release -o memory_demo
./memory_demo
blood test brt_memory memory_native --engine native
python3 tests/memory_rejections.py
blood build memory_native.main --release -o memory_native_check
./memory_native_check
~~~

The demo reports five payload bytes, one live buffer after asking to cancel, and zero after release. The native check exits silently on success. In the full blood-runtime-ext tree, `make memory` runs these checks with one and four scheduler threads and builds the native check in both development and release modes.

## Add it to a project

Copy `packages/memory` into the project and include it and the app in `workspace.blood`. The [example manifest](../examples/memory/package.blood) uses the following dependency relative to `examples/memory`.

~~~blood
Dep { name: "brt_memory", source: .Path { path: "../../packages/memory" }, caps: [] }
~~~

The application can use the library without granting FFI access. Keep any foreign interface in the adapter that submits and reaps the operation.

## Pick an owner

| Type | Use | How to finish |
| --- | --- | --- |
| `PinnedBox<T>` | Put one value into a private `std.Box<T>` with `PinnedBox.new(move value)`. Borrow it with `view()` or a one-element slice with `view_of()`. | `PinnedBox.release(move box)` drops the value in its allocation. |
| `PinnedBuffer` | Get initialized bytes using `PinnedBuffer.new(size)` or `pool.acquire()`. Both return an option. Use `len()`, `view_of()`, checked `write(offset, src)` and the synchronous `with_mut` callback. | `PinnedBuffer.release(move buf)` frees standalone storage or clears the pooled bytes and returns the slot. |
| `BufferPool` | Preallocate with `BufferPool.new(slots, size, budget)`. `live()` counts checked-out buffers. `share()` creates another owner for a worker. | Call `BufferPool.release(move pool)` once per reference. A checked-out buffer holds its own reference. |
| `PendingRequest<T>` | `PendingRequest.start(move resource)` returns a request and one linear `CompletionKey`. The resource can itself own multiple linear handles. | Give the matching pair to `finish` or `finish_matched` after terminal completion. Then release or reuse the recovered resource. |

Sizes range from 1 through 2,147,483,647 bytes. Pools accept 1 through 1,048,576 slots and check the total payload against the byte budget before allocation. The budget excludes metadata and allocator overhead. Invalid sizes return `None`. Allocation still depends on available memory. Exhaustion returns `None` immediately. A write past the end returns `false` and leaves the contents intact.

## Completion and cancellation

1. Initialize the record and buffer before publishing their addresses. Keep any file or socket needed by the operation open. On a definite submission refusal, keep or release the original owners.
2. For an accepted operation, move the owners into a request. Have the submitting adapter retain the key. `request_cancel()` records intent and `cancel_requested()` reads it. The adapter separately requests cancellation from the backend.
3. Wait for the original operation to finish. If the result is uncertain, retain the request and key and continue draining. A successful late write can win the cancellation race.
4. Use `request.matches(key)` to correlate out-of-order results. `PendingRequest.finish(move request, move key)` returns `Ok(resource)` or `Err((request, key))` so a mistaken pairing loses neither owner. `finish_matched` returns the resource directly and traps on a mismatched key.

The [native consumer](../tests/memory_native/check.blood) runs a Blood worker
thread that waits on a pipe before writing the original buffer to an anonymous
file. The submitting thread retains the sealed request and completion key until
the worker joins. Tests verify completed writes, cancellation before the write,
and a write that completes after cancellation was requested. They verify the
file contents, pool exhaustion while the request is pending, and address
stability after completion. A separate check moves 1,024 paired allocations
through a growing vector. The address probe uses the standard memset ABI with
a zero byte count. The harness uses Blood code and existing Linux ABI functions
without C sources or additional libraries. [Compiler checks](../tests/memory_rejections.py)
exercise private fields, invalid borrows, forgotten owners, forged keys and
repeated use.

The worker implements asynchronous submission with a dedicated thread and a
gate. The cancellation test exercises the adapter's cooperative cancellation
decision. It does not qualify POSIX AIO or kernel cancellation behavior.


## Guarantee and limits

The handle can move while its private allocation stays in place. The library exposes no way to take the boxed value, resize the bytes or reopen a pending resource without its key. This is a library contract tested on these Blood builds. It covers the outer allocation. It does not freeze nested handles, make arbitrary stack variables immovable, lock physical pages or extend the lifetime of foreign pointers automatically. `PendingRequest<T>` holds `T` by value, so wrap address-sensitive data first.

Blood's `std.Pinned` controls thread affinity. For `std.sys.Uring.push_send`, continue transferring the `Bytes` allocation directly to the ring and reclaim it at terminal completion. The package provides no zero-copy conversion of a pooled buffer into that API. The threaded test is a single-operation consumer example. Production adapters must also handle submission errors, partial progress, shutdown and retries.
