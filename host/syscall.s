# One Linux x86-64 system call boundary for every Blood signature.
.section .text.bf_syscall6,"ax",@progbits
.globl bf_syscall6, bf_syscall_write, bf_syscall_time
.globl bf_action_a, bf_action_b, bf_action_both
.type bf_syscall6,@function
bf_action_a:
bf_action_b:
bf_action_both:
bf_syscall_write:
bf_syscall_time:
bf_syscall6:
 mov %rdi,%rax
 mov %rsi,%rdi
 mov %rdx,%rsi
 mov %rcx,%rdx
 mov %r8,%r10
 mov %r9,%r8
 mov 8(%rsp),%r9
 syscall
 ret
.section .note.GNU-stack,"",@progbits
