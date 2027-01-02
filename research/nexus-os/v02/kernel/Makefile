CC ?= gcc
LD ?= ld
OBJCOPY ?= objcopy
PYTHON ?= python3
RUSTC ?= rustc
BUILD ?= build
ROOT := $(abspath ../../../..)
CFLAGS := -std=c17 -O2 -Wall -Wextra -Werror -Wno-misleading-indentation -ffreestanding -fshort-wchar -fno-stack-protector -fno-asynchronous-unwind-tables -fno-unwind-tables -fno-ident -mno-red-zone -fpie -fno-builtin
.PHONY: all clean
all: $(BUILD)/BOOTX64.EFI
$(BUILD)/user.o: user.c abi.h
	mkdir -p $(BUILD)
	$(CC) $(CFLAGS) -fno-pie -mcmodel=large -fno-tree-loop-distribute-patterns -fno-jump-tables -c $< -o $@
$(BUILD)/sparse.a: ../rust/sparse.rs
	mkdir -p $(BUILD)
	$(RUSTC) --edition=2021 --target x86_64-unknown-none --crate-type staticlib -C opt-level=s -C panic=abort -C code-model=large -C relocation-model=static -C no-redzone=yes -C overflow-checks=yes $< -o $@
# Kernel policy/service crate is linked separately; user ELF bytes stay unchanged.
$(BUILD)/services.a: ../rust/services.rs ../rust/compiler.rs ../r9_compiler/target_admit.rs ../rust/discover.rs ../rust/classical.rs ../rust/parameterized.rs ../rust/control.rs ../rust/geometry_guest.rs ../rust/filesystem.rs ../rust/filesystem2.rs ../rust/filesystem3.rs ../rust/qec.rs ../rust/qecmodel.rs ../rust/qeccircuit.rs ../rust/dynamic_quantum.rs ../rust/algorithms.rs $(wildcard ../r12_algorithms/*/algorithm.rs) $(wildcard ../r13_algorithms/*/algorithm.rs) ../rust/math_discovery.rs ../rust/math_polynomial.rs ../rust/math_recurrence.rs ../rust/math_conic.rs
	mkdir -p $(BUILD)
	$(RUSTC) --edition=2021 --target x86_64-unknown-none --crate-type staticlib --cfg 'feature="compiler"' --cfg 'feature="classical"' --cfg 'feature="geometry"' --cfg 'feature="discovery"' --cfg 'feature="filesystem"' --cfg 'feature="kernel_service"' --cfg 'feature="qec"' --cfg 'feature="algorithms"' --cfg 'feature="math_discovery"' -C opt-level=s -C panic=abort -C code-model=large -C relocation-model=static -C no-redzone=yes -C overflow-checks=yes $< -o $@
$(BUILD)/services.o: $(BUILD)/services.a services.ld ../tools/elf_got.py
	$(LD) -r --gc-sections -T services.ld -u nx_user_offset -u nx_job_transition -u nx_job_equivalent -u nx_source_hash -u nx_compile_nq -u nx_target_admit -u nx_eval_classical -u nx_eval_parameterized -u nx_eval_control -u nx_geo_guest -u nx_discover_compile -u nx_discover_field_plan -u nxfs_mount -u nxfs_format -u nxfs_create -u nxfs_write -u nxfs_read -u nxfs_list -u nxfs_rename -u nxfs_delete -u nxfs_user_create_data -u nxfs_user_copy -u nxfs_user_copy_if -u nxfs_user_stat -u nxfs_user_export -u nxfs2_mount -u nxfs2_format -u nxfs2_mkdir -u nxfs2_create_data -u nxfs2_read -u nxfs2_write -u nxfs2_write_if -u nxfs2_rename -u nxfs2_delete -u nxfs2_stat -u nxfs2_list -u nx_qec_exact -u nx_qec_exact_dense -u nx_qec_exact_span -u nx_qecmodel_eval -u nx_qeccircuit_eval -u nx_eval_dynamic_quantum -u nx_eval_algorithm -u nx_math_discover -u nx_math_replay -u nxfs3_mount -u nxfs3_format -u nxfs3_mkdir -u nxfs3_delete -u nxfs3_rename -u nxfs3_stat -u nxfs3_list -u nxfs3_usage -u nxfs3_create_data -u nxfs3_write_data -u nxfs3_read_chunk -u nxfs3_stage_begin -u nxfs3_stage_write -u nxfs3_stage_commit -u nxfs3_stage_abort $< -o $(BUILD)/services-raw.o
	$(PYTHON) ../tools/elf_got.py generate $(BUILD)/services-raw.o $(BUILD)/services-got.json $(BUILD)/services-got.S
	$(CC) -c $(BUILD)/services-got.S -o $(BUILD)/services-got.o
	$(LD) -r -T services.ld $(BUILD)/services-raw.o $(BUILD)/services-got.o -o $(BUILD)/services-withgot.o
	$(PYTHON) ../tools/elf_got.py resolve $(BUILD)/services-withgot.o $(BUILD)/services-got.json $@
	$(OBJCOPY) --remove-section=.comment $@
$(BUILD)/user.elf: $(BUILD)/user.o $(BUILD)/sparse.a user.ld
	$(LD) -nostdlib --gc-sections -T user.ld -o $@ $(BUILD)/user.o $(BUILD)/sparse.a
$(BUILD)/user.bin: $(BUILD)/user.elf
	$(OBJCOPY) -O binary $< $@
$(BUILD)/font.bin: font.b64
	mkdir -p $(BUILD)
	$(PYTHON) -c 'import gzip,base64,pathlib;pathlib.Path("$@").write_bytes(gzip.decompress(base64.b64decode(pathlib.Path("$<").read_bytes())))'
$(BUILD)/generated_programs.h: ../tools/programs.py ../examples/entangle.nq ../examples/stream_10m.nq ../examples/phase.nq
	mkdir -p $(BUILD)
	PYTHONPATH="$(ROOT)" $(PYTHON) ../tools/programs.py $@
$(BUILD)/wallpaper.bin: wallpaper.b64
	mkdir -p $(BUILD)
	$(PYTHON) -c 'import gzip,base64,pathlib,hashlib;p=gzip.decompress(base64.b64decode(pathlib.Path("$<").read_bytes()));assert len(p)==512*288*3 and hashlib.sha256(p).hexdigest()=="ca05bbfc4dba49e8855957b0dee7cde42e7e19e62d92162c70b80774ef37578b";pathlib.Path("$@").write_bytes(p)'
$(BUILD)/assets.S: $(BUILD)/user.bin $(BUILD)/font.bin $(BUILD)/wallpaper.bin
	printf '.section .rodata\n.globl nx_user_blob_start,nx_user_blob_end,nx_font_start,nx_font_end,nx_wallpaper_start,nx_wallpaper_end\nnx_user_blob_start:\n.incbin "%s"\nnx_user_blob_end:\n.balign 16\nnx_font_start:\n.incbin "%s"\nnx_font_end:\n.balign 16\nnx_wallpaper_start:\n.incbin "%s"\nnx_wallpaper_end:\n.section .note.GNU-stack,"",@progbits\n' '$(abspath $(BUILD)/user.bin)' '$(abspath $(BUILD)/font.bin)' '$(abspath $(BUILD)/wallpaper.bin)' > $@
$(BUILD)/assets.o: $(BUILD)/assets.S
	$(CC) -c $< -o $@
$(BUILD)/arch.o: arch.S
	mkdir -p $(BUILD)
	$(CC) -c $< -o $@
$(BUILD)/services_identity.h: Makefile ../rust/compiler.rs ../rust/services.rs ../rust/dynamic_quantum.rs ../rust/algorithms.rs $(wildcard ../r12_algorithms/*/algorithm.rs) $(wildcard ../r13_algorithms/*/algorithm.rs) ../rust/math_discovery.rs ../rust/math_polynomial.rs ../rust/math_recurrence.rs ../rust/math_conic.rs services_runtime.c services_r10.c services_r11.c services_r12.c services_r14.c science_discovery_runtime.c bridge_runtime.c job_queue_runtime.c job_queue.h job_persist_runtime.c job_persist.h $(BUILD)/user.bin
	$(PYTHON) -c 'import hashlib,pathlib;h=hashlib.sha256();[(h.update(len(b).to_bytes(8,"little")),h.update(b)) for b in (pathlib.Path(p).read_bytes() for p in ("../rust/compiler.rs","../rust/services.rs","../rust/dynamic_quantum.rs","../rust/algorithms.rs",*sorted(str(p) for p in pathlib.Path("../r12_algorithms").glob("*/algorithm.rs")),*sorted(str(p) for p in pathlib.Path("../r13_algorithms").glob("*/algorithm.rs")),"services_runtime.c","services_r10.c","services_r11.c","services_r12.c","services_r14.c","science_discovery_runtime.c","../rust/math_discovery.rs","../rust/math_polynomial.rs","../rust/math_recurrence.rs","../rust/math_conic.rs","bridge_runtime.c","job_queue_runtime.c","job_queue.h","job_persist_runtime.c","job_persist.h","$(BUILD)/user.bin"))];pathlib.Path("$@").write_text("static const uint8_t nx_opt_identity[32]={"+",".join(str(x) for x in h.digest())+"};\n")'
$(BUILD)/kernel.o: kernel.c display_gop.c display_mode.h display_live.c display_live_policy.h display_rpc.c net_mmio_policy.h memory.c storage.c ata_phase.h input.c desktop_fhd.c desktop_shell.c desktop_welcome.c desktop_network.c network_ui_runtime.c desktop_scientific.c science_discovery_runtime.c desktop_explorer.c desktop_tasks.c platform.h desktop.h journal.h abi.h services.h services_runtime.c services_r10.c job_queue.h job_queue_runtime.c job_persist_runtime.c job_persist.h task_runtime.c native_net_runtime.c native_net.h native_dhcp.h services_r11.c services_r12.c services_r14.c ../rust/algorithms.h ../rust/filesystem3.h ../rust/qeccircuit_abi.h ../rust/dynamic_quantum.h hardware.h host_bridge.h bridge_runtime.c ../../kernel/boot.c $(BUILD)/generated_programs.h $(BUILD)/services_identity.h
	$(CC) $(CFLAGS) -I$(BUILD) -c $< -o $@
$(BUILD)/native_net.o: native_net.c native_net.h native_dhcp.h
	$(CC) $(CFLAGS) -c $< -o $@
$(BUILD)/native_dhcp.o: native_dhcp.c native_dhcp.h
	$(CC) $(CFLAGS) -c $< -o $@
$(BUILD)/host_bridge.o: host_bridge.c host_bridge.h
	$(CC) $(CFLAGS) -c $< -o $@
$(BUILD)/hardware.o: hardware.c hardware.h
	$(CC) $(CFLAGS) -c $< -o $@
$(BUILD)/BOOTX64.EFI: $(BUILD)/kernel.o $(BUILD)/hardware.o $(BUILD)/host_bridge.o $(BUILD)/native_net.o $(BUILD)/native_dhcp.o $(BUILD)/arch.o $(BUILD)/assets.o $(BUILD)/services.o
	$(LD) -mi386pep --subsystem 10 --image-base 0x400000 --enable-reloc-section --no-insert-timestamp -e efi_main -o $@ $^
clean:
	rm -f $(BUILD)/user.o $(BUILD)/sparse.a $(BUILD)/services.a $(BUILD)/services.o $(BUILD)/user.elf $(BUILD)/user.bin $(BUILD)/kernel.o $(BUILD)/arch.o $(BUILD)/assets.o $(BUILD)/assets.S $(BUILD)/font.bin $(BUILD)/wallpaper.bin $(BUILD)/generated_programs.h $(BUILD)/BOOTX64.EFI
