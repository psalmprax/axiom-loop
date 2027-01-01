CC ?= gcc
LD ?= ld
BUILD ?= build
CFLAGS := -std=c17 -O2 -Wall -Wextra -Werror -ffreestanding -fshort-wchar -fno-stack-protector -fno-asynchronous-unwind-tables -fno-unwind-tables -fno-ident -mno-red-zone -fpie -fno-builtin
.PHONY: all clean
all: $(BUILD)/BOOTX64.EFI
$(BUILD)/boot.o: boot.c
	mkdir -p $(BUILD)
	$(CC) $(CFLAGS) -c $< -o $@
$(BUILD)/BOOTX64.EFI: $(BUILD)/boot.o
	$(LD) -mi386pep --subsystem 10 --image-base 0x400000 --enable-reloc-section --no-insert-timestamp -e efi_main -o $@ $<
clean:
	rm -f $(BUILD)/boot.o $(BUILD)/BOOTX64.EFI
