# Linux x86-64 ABI boundaries only. Thread lifecycle and process setup live
# in host/*.blood. No C runtime, compiler startup objects, or archive inputs.
# Writable process storage is defined in data.ld.
.macro entry name
 .section .text.\name,"ax",@progbits
 .globl \name
 .type \name,@function
\name:
.endm

entry bf_self
 mov %fs:0,%rax
 ret
entry bf_sigreturn
 mov $15,%eax
 syscall
 ud2
entry bf_clone
 mov %rcx,%r10
 mov $56,%eax
 syscall
 test %rax,%rax
 je .Lchild
 ret
.Lchild:
 xor %ebp,%ebp
 call bf_worker
 jmp .Lthread_exit
entry bf_reap
 mov $11,%eax
 syscall
.Lthread_exit:
 xor %edi,%edi
 mov $60,%eax
 syscall
 ud2

.section .note.GNU-stack,"",@progbits
