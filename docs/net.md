# Linux networking

Import `brt_net` and `brt_io` with FFI permission. Linux-specific operations require
`brt_net.Linux` and `std.Unsafe`. Provide `std.os.Libc` for standard socket operations and descriptor close.

`tcp(family)` and `udp(family)` create nonblocking, close-on-exec sockets.
`accept` returns a separately owned socket with the same flags. Close every
returned `brt_io.Handle` with `brt_io.close(move handle)`. Adopted handles
retain their original flags and can block if created elsewhere.

## Addresses

`Family.V4` and `Family.V6` select the socket family. Addresses use
`std.sys.SocketAddr`, the same type used by `brt_io.MessageBatch`.
Construct loopback addresses with `SocketAddr.localhost(port)` and
`SocketAddr.localhost_v6(port)`, or use `SocketAddr.v4` and
`SocketAddr.v6_scoped` for explicit IP addresses and IPv6 scope IDs.
Ports are in host order. Use `ipv6_only` before binding to control
IPv4-mapped IPv6 behavior. Linux defaults can vary.

`local_addr` and `peer_addr` return the kernel's addresses. Address
retrieval rejects nonzero IPv6 flowinfo with `Error.Protocol` because
SocketAddr does not represent it.

## Streams and datagrams

Call `bind` and `listen` on a TCP listener, then `accept` when it is readable.
For a client, `connect` returns true when connected and false when the
connection is pending. Wait for writability, then call `finish_connect`
to read SO_ERROR. A writable socket can represent a failed connection.
The caller supplies its own deadline and readiness mechanism, such as
`brt_reactor`.

`send` and `recv` operate on connected sockets. `send_to` and
`recv_from` carry an address for unconnected UDP. A successful operation
may transfer fewer bytes than requested. On a stream, a zero-byte receive
with a nonempty buffer means EOF. An empty UDP datagram also returns zero. A connected UDP send with no payload still emits a packet. A receive with a zero-length destination consumes the datagram and discards its payload.
Linux truncates UDP payloads larger than the receive buffer. Use
`brt_io.receive_metadata` or a message batch when truncation flags are
needed. Sends suppress SIGPIPE. Readiness
races return `Error.Os { code: 11 }` for EAGAIN. Other OS errors preserve
errno. Standard send and receive helpers may retry interrupted calls internally.
Accept returns interruptions to the caller so deadline-aware callers can
recheck their deadlines. `Error.Invalid`
indicates rejected arguments and `Error.Protocol`
indicates an unexpected address representation.

## Socket options

`reuse_address`, `reuse_port`, `no_delay`, `keepalive`, `send_buffer` and
`recv_buffer` apply Linux socket options. Linux may adjust buffer sizes.
Options can fail on an incompatible socket or restricted host. Set reuse
options before binding. `shutdown` closes the requested direction without
consuming the handle.

`join_multicast` and `leave_multicast` take a group address and an
interface. The port is ignored. For IPv4 the interface is a local IPv4
address in network octet order, and for IPv6 it is the Linux interface
index. Zero lets Linux select the interface. A nonzero IPv6 group scope must
match the supplied interface index. `multicast_interface` selects
the outgoing interface. `multicast_hops` and `multicast_loop` set the
outgoing hop limit and local loopback behavior. Routing, firewall rules and
interface configuration still determine delivery.
