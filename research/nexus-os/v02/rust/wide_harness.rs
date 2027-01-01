#![cfg_attr(target_os="none",no_std)]
#[path="wide_compute.rs"]mod wide_compute;
#[cfg(target_os="none")]
#[panic_handler]fn panic(_: &core::panic::PanicInfo<'_>)->!{unsafe{core::arch::asm!("ud2",options(noreturn,nostack));}}
