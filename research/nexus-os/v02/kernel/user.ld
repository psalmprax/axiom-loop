ENTRY(user_entry)
SECTIONS {
 . = 0x0000004000000000;
 .text : { KEEP(*(.entry)) *(.text*) *(.rodata*) }
 /DISCARD/ : { *(.comment*) *(.note*) *(.eh_frame*) *(.data*) *(.bss*) }
}
