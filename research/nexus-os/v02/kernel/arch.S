.text
.globl nx_load_gdt
nx_load_gdt:
    lgdt (%rdi)
    pushq $0x08
    leaq 1f(%rip), %rax
    pushq %rax
    lretq
1:  movw $0x10,%ax
    movw %ax,%ds
    movw %ax,%es
    movw %ax,%ss
    xorw %ax,%ax
    movw %ax,%fs
    movw %ax,%gs
    movw $0x28,%ax
    ltr %ax
    ret
.globl nx_enter
nx_enter:
    cli
    pushq %rbp
    pushq %rbx
    pushq %r12
    pushq %r13
    pushq %r14
    pushq %r15
    movq %rsp,nx_return_rsp(%rip)
    pushq $0x1b
    pushq %rsi
    pushq $0x202
    pushq $0x23
    pushq %rdi
    iretq
.globl nx_syscall
nx_syscall:
    cli
    testb $3,8(%rsp)
    jz nx_dead
    jmp nx_return
.globl nx_pagefault
nx_pagefault:
    cli
    testb $3,16(%rsp)
    jz nx_dead
    movl $-14,%eax
    jmp nx_return
.globl nx_gp
nx_gp:
    cli
    testb $3,16(%rsp)
    jz nx_dead
    movl $-13,%eax
    jmp nx_return
.globl nx_ud
nx_ud:
    cli
    testb $3,8(%rsp)
    jz nx_dead
    movl $-6,%eax
nx_return:
    movq nx_return_rsp(%rip),%rsp
    popq %r15
    popq %r14
    popq %r13
    popq %r12
    popq %rbx
    popq %rbp
    ret
.globl nx_timer
nx_timer:
    pushq %rax
    incq nx_ticks(%rip)
    movb $0x20,%al
    outb %al,$0x20
    popq %rax
    iretq
.globl nx_dead
nx_dead:
    cli
1:  hlt
    jmp 1b
.section .note.GNU-stack,"",@progbits

/* Dedicated bounded algorithm stack: avoid relying on inherited firmware stack.
 * Only the single-threaded kernel service calls this; interrupt handlers use
 * the same stack for ring-0 timer ticks. No FPU/SSE use in the Rust none target. */
.section .bss
.balign 16
nx_algorithm_stack:
.skip 131072
nx_algorithm_stack_top:
.section .text
.globl nx_algorithm_stack_call
nx_algorithm_stack_call:
    push %r12
    mov %rsp,%r12
    lea nx_algorithm_stack_top(%rip),%rsp
    call nx_eval_algorithm
    mov %r12,%rsp
    pop %r12
    ret
.section .note.GNU-stack,"",@progbits

/* The math service shares the dedicated algorithm stack; kernel entry is
 * synchronous and nonrecursive. All five SysV arguments remain in registers. */
.section .text
.globl nx_math_stack_call
nx_math_stack_call:
    push %r12
    mov %rsp,%r12
    lea nx_algorithm_stack_top(%rip),%rsp
    call nx_math_discover
    mov %r12,%rsp
    pop %r12
    ret
.section .note.GNU-stack,"",@progbits
