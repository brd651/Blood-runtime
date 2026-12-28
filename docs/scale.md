# Reactor scale check

The [scale example](../examples/scale/main.blood) registers local eventfds with the Blood epoll wrapper. Its default mode silently checks 16 descriptors over two rounds. The stress mode attempts 1,024 descriptors over eight rounds. If descriptor allocation fails, it uses the descriptors already opened, requiring at least eight for stress mode. Descriptor exhaustion can therefore reduce the tested scale. Inspect the reported count.

~~~sh
mkdir -p .work
blood build --release scale_demo.main -o .work/scale_demo
.work/scale_demo
.work/scale_demo --stress
~~~

The stress command prints JSON containing `registered`, `rounds`, `signals`, `delivered`, `errors`, `elapsed_ns`, `round_p95_ns` and `valid`. It checks one notification per descriptor per round, rearms one-shot registrations, checks idle polls, removes registrations and checks that reused slots invalidate old registrations. It closes all wake handles and the poller on exit. Failure returns a nonzero exit status.

Round latency covers polling, registration lookup, draining and rearming after signals have been issued. The histogram percentile is an approximate upper bound. Registration lookup scans the local registration list, so timings include that cost. This check uses a single event-loop owner and local eventfds. It makes no claims about network throughput or cross-thread wake latency.
