# Recovery after network failures

The [recovery example](../examples/recovery/main.blood) reuses one
[reactor](reactor.md) and one single-slot [executor](executor.md) for 32
rounds. Run `recovery_demo --stress` for the full check. It uses IPv4 loopback
and ephemeral ports. The default invocation checks only the timer and cleanup.

1. Bind a TCP socket and keep it idle. Connecting to that port must fail with
   `ECONNREFUSED`. Close the rejected client and schedule a retry after 1 ms.
2. Start listening and connect a new client. Cancel a pending operation with
   the reactor wake descriptor. Let another read time out.
3. Send three bytes and half-close the client. An eight-byte read must report
   end of stream with exactly three matching bytes.
4. Close that connection. Reconnect and verify a complete 4 KiB frame in both
   directions. Reap the retry task so its slot can be reused.

The strict result counts 32 timer wakes and 262,144 bytes of complete frames.
The program checks its descriptor count before opening and after closing the
reactor. It exits unsuccessfully on a missed deadline, data mismatch, leaked
descriptor or outstanding task. A real service must decide whether an
interrupted application request can be retried safely.

The supervisor uses standard saturating arithmetic for deadlines. Circuit epochs and retained resource leases govern safe retries.
