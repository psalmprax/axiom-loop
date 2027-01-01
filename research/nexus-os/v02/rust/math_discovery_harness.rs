#![cfg_attr(target_os="none",no_std)]
#[cfg(target_os="none")]
#[panic_handler]
fn panic(_: &core::panic::PanicInfo<'_>)->! {unsafe{core::arch::asm!("ud2",options(noreturn,nostack))}}
#[path="math_discovery.rs"] mod math_discovery;
