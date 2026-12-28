# Native io_uring datagram I/O

The Linux x86-64 `brt_asyncio.Net` owns a strict io_uring instance, a registered socket reference and a provided-buffer group. The caller retains the original socket descriptor. Keep it open until the Net closes. This API requires a kernel supporting multishot receive and provided buffers. Setup or operations return the kernel error when unavailable.

Open a Net with a connected datagram socket, ring depth, buffer count and buffer size. Call `start()` to submit one multishot receive. `next(deadline)` returns copied datagrams and returns each selected buffer to the kernel. The absolute monotonic deadline can expire while the receive remains active. Check the packet's `more` field and `receiving()` to determine whether the request is still active. A terminal completion requires another start to receive again. Empty datagrams are valid. Oversized datagrams return a protocol error after recycling their selected buffer. ENOBUFS is reported as an OS error and can terminate the multishot request. Drain controls before starting again.

`Packet.buffer` is `Some(id)` when the kernel selected a buffer and `None` when an empty datagram arrived without one. On the tested Linux kernel an empty datagram terminated the multishot request without selecting a buffer. Check `receiving()` and drain controls before restarting.

Call `cancel()` to request cancellation. Continue calling `next` until `receiving()` is false and `controls()` is zero. A cancellation acknowledgement alone does not establish that the original request has finished. `close` requests cancellation and drains outstanding completions. If it cannot establish completion, it reports an error and retains buffer storage rather than freeing memory potentially referenced by the kernel.

`Queue.send` and `Queue.recv` submit ordinary socket operations with owned buffers. Collect the original completion through `Queue.poll`. The copied send buffer can be reused immediately. A receive returns its data in the completion. These operations require a ring backend and keep the socket descriptor live until completion.

## Example

~~~sh
mkdir -p .work
blood build --release ringnet_demo.main -o .work/ringnet_demo
.work/ringnet_demo
.work/ringnet_demo --stress
~~~

The default check uses a local Unix datagram pair. The stress mode requires io_uring access and fails if the kernel denies it. It checks an empty datagram and an oversized datagram, then checks eight datagrams with buffer recycling, cancels the request, and exercises one ordinary send and receive. The socket is registered in the multishot ring's fixed-file table.

Successful stress output is JSON with `suite` equal to `ringnet`, `passed`, `multishot_received` equal to 8, `recycled` equal to 8, `sends` and `receives` equal to 1, and `cancelled` and `fixed_socket` true. A failure exits nonzero. No external network is used.
