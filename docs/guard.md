# Linux child guard

`brt_guard` is an optional native Linux x86-64 adapter. Grant its FFI permission explicitly when importing it. Provide `brt_guard.Linux` at the application boundary.

A child can call `arm_parent_death(expected_parent_pid)` with the parent PID recorded before launch. It requests SIGTERM on parent death, then checks the current parent to detect the registration race. A false return means the child should exit immediately. A syscall error propagates. The signal can be blocked or ignored by the child. Linux ties this notification to the creating parent thread and clears the setting on certain credential changes and in forked children. The caller must arrange a suitable signal disposition.

`new_session()` calls setsid in the calling process. Use it only in the child before work starts. It creates a new session and process group on success. A process group leader cannot create a new session. The API does not send group signals, since a stale numeric group ID could identify unrelated processes. Use the standard owned child handle and its group option for cleanup.

`parent_pid()` returns the current parent PID. It can change after reparenting.

The unit test covers a mismatched parent. The supervisor example and tests/test_supervisor.py verify actual SIGTERM delivery to an isolated disposable child when its parent exits. The harness waits for registration, checks the exit signal and reaps the child.
