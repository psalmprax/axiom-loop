ENTRY(user_entry)
SECTIONS {
 . = 0x0000004000000000;
 .text : { KEEP(*(.entry)) *(.text*) *(.ltext*) }
 /* Rust panic metadata may contain link-time addresses. It is read-only
  * after static linking: keep it in the immutable user-image pages. */
 .rodata (READONLY) : { *(.rodata*) *(.lrodata*) *(.data.rel.ro*) *(.got*) }
 .data : { *(.data*) *(.ldata*) }
 .bss : { *(.bss*) *(.lbss*) *(COMMON) }
 ASSERT(SIZEOF(.data) == 0, "unexpected writable user image data")
 ASSERT(SIZEOF(.bss) == 0, "unexpected writable user image bss")
 ASSERT(. - 0x0000004000000000 <= 32768, "user image exceeds eight pages")
 /DISCARD/ : { *(.comment*) *(.note*) *(.eh_frame*) }
}
