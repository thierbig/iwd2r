# Win32 and Linux x86-64 member offsets

Every member of the game classes (the classes and structs `src/*.h` defines), with its offset in the Win32 build and in the Linux x86-64 build. The Win32 build is the one laid against the original `IWD2.exe`, so its offsets are the exe's.

| File | Contents |
|---|---|
| [win32-vs-linux64.tsv](win32-vs-linux64.tsv) | One row per member whose offset differs: class, member (inherited members are prefixed with their base, `CGameObject::m_pArea`), Win32 offset, Linux64 offset, delta |
| [win32-vs-linux64-classes.json](win32-vs-linux64-classes.json) | Per class: the two sizes, the member count, how many members move, and members present on one side only |

Snapshot of 2026-12-16 (`first` b3e842d2d): 1,174 classes compared, 84 with the same layout on both targets, 41,624 members that move in 1,065 classes. Pointers grow from 4 to 8 bytes, so everything after one shifts; `CGameSprite` is 0x93E8 bytes on Win32 and 0xD2D0 on Linux. 47 classes have members on the Win32 side only: 218 fields of MFC base classes (`CPtrList`/`CObList` nodes and the like) that `compat/` replaces with its own.

## What it serves

- **64-bit cleanup.** Engine code that does pointer arithmetic with a Win32 offset reads the wrong field on 64-bit targets. A literal that matches a Win32 offset in this table is a suspect; [docs/64bit-cast-sites.md](../64bit-cast-sites.md) lists the truncating casts found so far.
- **Script extenders (IEex) later.** IWD2EE's IEex Lua reads and writes struct fields by their Win32 offset (`actor + 0x56C0`). A native IEex layer on Linux translates each such offset to the member's Linux offset with this table.
- **Debugging across targets.** Reading a Linux core dump or a memory watch against offsets learned from the exe.

## Regenerating

The table goes stale whenever a layout changes. Rebuild it from the two builds:

```
uv run --with pyelftools python3 -I tools/offset_table.py \
    /mnt/c/Users/<you>/iwd2r-build/build/windows-msvc-x86/RelWithDebInfo/iwd2r.pdb \
    build/linux-gcc/iwd2r
```

Win32 offsets are the ones MSVC stored in the PDB, read with the MSF/TPI reader from [sad0/ie-pdb2linux](https://github.com/sad0/ie-pdb2linux) (MIT, vendored in `third_party/ie_pdb2linux`). Linux offsets come from the binary's DWARF. The upstream tool also models Linux layouts from a PDB alone; that model assumes both targets compile the same source, which `compat/` does not, so this table reads the real Linux binary instead.
