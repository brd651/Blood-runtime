# Lifecycle checks

The [lifecycle example](../examples/lifecycle/main.blood) creates and closes a poller, eventfd, timerfd and Unix datagram pair. It tests duplicate registration rollback, invalid descriptors, capacity exhaustion, stale registration rejection, slot reuse, paused and resumed readiness, and drained wake counters. It compares the process descriptor count before and after using procfs.

The default mode runs two cycles silently. `--stress` runs 1,000 cycles and attempts descriptor exhaustion with at most 4,096 eventfds. Run with a low child-only descriptor limit to exercise EMFILE. The example checks that Wake, Timer, Poller and datagram_pair report OS error 24 while exhausted, then releases one descriptor and creates, signals, drains and closes a new Wake. A high limit may prevent the bounded attempt from reaching EMFILE. In that case the program returns a failure with `exhausted`, `recovered` and `valid` all false.

~~~sh
mkdir -p .work
blood build --release lifecycle_demo.main -o .work/lifecycle_demo
.work/lifecycle_demo
(ulimit -n 64; .work/lifecycle_demo --stress)
~~~

Stress output is one JSON object containing `rounds`, `completed`, `errors`, `fd_before`, `fd_after`, `exhausted`, `recovered`, and `valid`. Success requires all cycles to complete and the descriptor counts to match. Stress mode and release qualification also require `exhausted` and `recovered` to be true. A failure returns a nonzero status. The test uses one owner and local descriptors.
