/* Relocatable ELF consolidation before PE link. Preserve data/code relocations
 * and root the exported service ABI; remove unreachable Rust core sections. */
SECTIONS {
  .text : { *(.text .text.* .ltext .ltext.*) }
  .rodata : { *(.rodata .rodata.* .srodata .srodata.* .lrodata .lrodata.*) }
  .data : { *(.data .data.* .sdata .sdata.* .ldata .ldata.*) }
  .bss : { *(.bss .bss.* .sbss .sbss.* .lbss .lbss.*) *(COMMON) }
  /DISCARD/ : { *(.comment .note.GNU-stack .eh_frame .eh_frame.* .gcc_except_table* .debug* .rustc*) }
}
