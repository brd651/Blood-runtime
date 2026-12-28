# Process supervision

The `brt_process` package uses Blood's process and signal services. Import it as a local dependency and grant the caller's normal process and clock services.

- `spawn(cmd, options)` returns a linear `std.sys.IoChild`. Use the standard child's pipe read/write methods and consume it with `wait`, `close_exit`, `abort`, or `stop`. Set `own_group` when descendants should be included in abort cleanup. Set explicit stream and stdin modes in `SpawnOptions`.
- `stop(move child, grace_ns)` checks for exit, sends SIGTERM to the direct child, waits while draining captured output and aborts on timeout. An abort report has unknown status because the standard abort API does not return the final wait status. The report distinguishes escalation. Descendants receive the abort for grouped children. Graceful SIGTERM targets the direct child.
- `run(cmd, policy)` returns the last output and attempt count. A retry requires `safe_to_repeat` and a positive attempt budget. The exponential delay saturates at the configured ceiling. Spawn and timeout errors propagate immediately. Set `cmd.timeout_ns` for an individual attempt. Captured output is held in memory by the standard process service.
- `watch(signals)` returns the standard signal watcher. Use the standard Signals service to wait, poll and close the watcher. Open before starting threads on Linux so they inherit the signal mask. Close on the opening thread and handle errors. See Blood's Signals documentation for deferred mask restoration across threads.
- `success` and `next_delay` are pure helpers.

Tests exercise real local child processes, failed exit status, retry permission, graceful termination and forced escalation. The external consumer was tested with Blood 0.0.24 and 0.0.25 on Linux x86-64. This package relies on the standard process implementation for pipe and resource cleanup. The [Linux guard adapter](guard.md) adds optional parent-death signaling. Signal watchers affect process signal handling and should be coordinated by the application.

The supervisor integration smoke launches a separate executable in signal mode. It opens a USR1 watcher, sends USR1 to its own PID, waits for delivery and closes the watcher. Successful close is checked. The smoke does not independently inspect the restored signal mask.
