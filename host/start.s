# Linux x86-64 initial stack. Blood decodes process arguments and status.
.global _start
.type _start,@function
.text
_start:
 xor %ebp,%ebp
 mov %rsp,%rdi
 and $-16,%rsp
 call bf_entry
 movzbl %al,%edi
 mov $231,%eax
 syscall
 .global bf_local_fatal
bf_local_fatal:
 ud2
.section .note.GNU-stack,"",@progbits
