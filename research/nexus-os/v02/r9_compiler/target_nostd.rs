#![no_std]
#[path="target_admit.rs"]mod target_admit;
#[panic_handler]fn panic(_:&core::panic::PanicInfo)->!{loop{}}
