# R20 candidate — native graphical file operations

The existing Files desktop provided navigation, previews, editing and running
files, but creation, version copying and renaming required terminal commands.
R20 adds explicit **New**, **Copy** and **Rename** actions plus F4, F5 and F6
shortcuts while Files has keyboard focus.

These operations currently apply to the **Legacy/native flat volume** (the
ordinary default user filesystem with seven user entries and 960 bytes per
file). Hierarchical/streaming volumes keep their existing navigation/editor
and terminal operations; the new mutation buttons are disabled on them.

- **New** opens an editable path prompt, proposes a filename and creates a
  real empty file when Enter is pressed. The new file is automatically selected
  in Files. Enter or Edit opens the existing native single-line text editor.
- **Copy** takes a selected regular file and creates a separate version under
  a new path. Original data is preserved. The actual Rust compare-and-copy
  service checks captured generation and SHA-256, atomically refusing stale
  or conflicting source/destination data.
- **Rename** changes the selected file's name without changing its content.
  Immediately before the native atomic rename, the single controller event
  loop rechecks all captured file metadata; stale or changed source is refused.
- No implicit overwrite, recursive deletion, reserved optimizer path access,
  path traversal, cross-volume transfer or destructive keyboard shortcut.
  Escape cancels a dialog with no mutation. Invalid names, same-source targets,
  collisions, missing/stale sources and unavailable volumes report refusal
  instead of pretending success.
- A successful operation returns directly to Files with the resulting entry
  selected. Existing editing, run, navigation, preview and search actions
  remain unchanged.

This is a bounded native filesystem feature, not general Windows/POSIX
compatibility or VMware shared-folder integration.

## Verification

The native controller host test extends the existing editor-plan ASan/UBSan
probe with mutation-count assertions: create, compare-and-copy, rename,
collision, stale generation and SHA, busy editor, cancel, reserved/invalid
paths, unsupported volume and overflow. Actual Rust native EFI compilation
and the existing editor/plan regression remain required. The hosted base
QEMU test is extended with mouse-driven create, keyboard editing, version copy
and rename, collision/cancel refusal, cold reboot and raw filesystem oracle
verification of both original and version bytes. No local QEMU or VMware
execution is claimed; an exact hosted pass is required before promotion.
