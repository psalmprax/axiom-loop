//! Build host cdylib or standalone no_std guest parser for objective NEXUS-Q.
#![cfg_attr(target_os="none",no_std)]
#[cfg(target_os="none")]
#[panic_handler]
fn panic(_: &core::panic::PanicInfo<'_>)->! {unsafe{core::arch::asm!("ud2",options(noreturn,nostack))}}
#[repr(C)]
#[derive(Clone,Copy,Debug,PartialEq,Eq)]
pub struct Gate{pub op:u8,pub a:u8,pub b:u8,pub c:u8}
#[path="compiler.rs"] mod compiler;
#[path="discover.rs"] mod discover;
