#![cfg_attr(target_os="none",no_std)]
#[repr(C)]
#[derive(Clone,Copy)]
pub struct Gate{pub op:u8,pub a:u8,pub b:u8,pub c:u8}
#[path="compiler.rs"] mod compiler;
#[cfg(target_os="none")]
#[panic_handler] fn panic(_: &core::panic::PanicInfo<'_>)->!{
    unsafe{core::arch::asm!("ud2",options(noreturn,nostack));}
}
