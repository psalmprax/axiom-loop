#![cfg_attr(target_os="none", no_std)]
#[path="qec.rs"]mod qec;
#[path="qeccircuit.rs"]mod qeccircuit;
#[cfg(target_os="none")]
#[panic_handler]fn panic(_: &core::panic::PanicInfo<'_>)->!{unsafe{core::arch::asm!("ud2",options(noreturn,nostack));}}
