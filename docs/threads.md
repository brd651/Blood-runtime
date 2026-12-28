# Dedicated threads

Import packages/threads as brt_threads. run(args, prefix, stack_bytes, entry) creates one OS thread for each copyable portable argument. Supply a named entry function and the std.sys.Threads service. Each thread receives a name consisting of the prefix, a hyphen and its index. Linux limits names to 15 bytes, so use a short prefix. stack_bytes is optional. The platform validates options.

The result contains values in input order, an optional startup error and the number of rejected arguments. A maximum of 256 arguments is accepted. Zero arguments succeeds. On a partial startup failure, run joins every thread already started and returns their results. Jobs must be able to finish independently of the creation of their siblings. For jobs that wait for other threads, use an application-owned gate that is released on every startup failure before joining. The group API does not provide such a gate.

The entry function should handle its own errors and return an application result. Thread.join can propagate a trap from the entry function. Jobs should avoid indefinite waits and use cooperative cancellation when needed.

Run blood test --engine native from packages/threads with Blood 0.0.24 or 0.0.25. Tests exercise ordered results, empty input, invalid stack settings and a denied thread provider. Blood 0.0.22 lacks the dedicated Threads service.
