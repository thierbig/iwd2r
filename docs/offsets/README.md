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

## Cross-check against IEexHelper

[`ieexhelper-vs-ours.tsv`](ieexhelper-vs-ours.tsv) compares our Win32 layouts with `engine_structs.h` from IEexHelper (Bubb13, RedChimera/IEexHelper @ `9842a98b5d3f`, used with the author's permission). That header describes 536 engine structs with `#pragma pack(1)` and explicit `_0xNNNN` padding, so its member offsets are the original exe's, worked out independently of this project. clang computes its layouts for `i386-pc-windows-msvc`; the tool then compares them member by member with the PDB offsets above.

First run (2026-12-16): of 177 classes both sides define, 31 have members at different offsets, 275 members in all. [`ieexhelper-vs-ours-first.tsv`](ieexhelper-vs-ours-first.tsv) lists the first divergent member of each class, with the offset our own header comment gives. In 25 of the 31 that comment agrees with IEexHelper: the author read the right offset off the exe, but the compiled struct drifts (a missing pack, a field one size too big, padding the exe does not have). Spot-checked against the exe: the `CGameArea` constructor stores `m_iPicked` at `+0x246` (0x469E88), where IEexHelper and our comment put it; our build puts it at `+0x248`.

Every row is a candidate, not a verdict: fix a layout only after an exe access (a constructor store, a marshal read) confirms the offset, and pin it with a `static_assert(offsetof(...))` on 32-bit builds. Size-only differences within 4-byte tail rounding are filtered out, since `pack(1)` sizes are not rounded the way the exe's allocations are.

Adjudicated rows:

- `CGameEffect` / `CGameEffectDamage` / `CGameEffectTimeStop` `m_secondaryType` (IEexHelper 0x4C, ours 0xCC): not drift. The exe reads and writes the field at object `+0xCC` (`0x48C310` ctor stores `in_ECX[0x33] = 1`, `0x4A3030` clears it, `0x4AED1A` and `0x4B5EA2` read `[this+0xCC]`), which is our compiled offset; IEexHelper's `CGameEffectBase` is itself 0xCC bytes and its `CGameEffect` embeds the effect-file block differently, leaving its `m_secondaryType` member at `0x4C` (0x80 shy). Pinned with 32-bit `offsetof` asserts in `src/CGameEffect.h`.
- `CGameDialogSprite` size (IEexHelper 0x5E, ours 0x62): not drift. The exe's dialog sprite spans 0x62: `CScreenWorld::CScreenWorld` puts `m_internalLoadedDialog` at `+0xEB0` (`0x685678`) and the next member `field_F12` at `+0xF12` (`0x68F6AF` stores its CPoint), while the sprite ctor clears `field_56` at `+0x56` (`0x6856BE`). IEexHelper's struct is 4 bytes shy (its tail ends at 0x5E, omitting the final `m_nMusicThreadPriority` at `+0x5E..+0x62`). Pinned with 32-bit `offsetof` asserts in `src/CGameDialog.h`.
- `CGameAnimation` size (IEexHelper 0x8, exe 0x0A): IEexHelper is 2 bytes shy. The exe's `CGameAnimation` is vptr at +0, `m_animation` at +4, `m_nSequence` at +8 = 0x0A bytes: `CScreenInventory::CScreenInventory` 0x623ECD stores the vtable at `+0x106` (key array at `+0x120`, 0x623EE9), `CScreenCreateChar::CScreenCreateChar` 0x605DD3 stores it at `+0x196` (`m_pVirtualKeys` at `+0x1A0`, 0x605DEA), and `CGameChunk`'s ctor puts it at `+0x7E` with `m_bMoving` at `+0x88` (evidence 70F4F0). Pinned in `src/CGameAnimation.h`.
- `CScreenCreateChar::m_animation` (IEexHelper 0x19A, exe 0x196): the exe ctor 0x605DD3 stores the CGameAnimation vtable at `0x196(%esi)` (`movl $0x84F1B8,0x196(%esi)`), so the member starts at +0x196 and the key array at +0x1A0; IEexHelper's layout puts it four bytes later. Pinned in `src/CScreenCreateChar.h`.

```
python3 -I tools/ieex_layout_check.py <IEexHelper checkout> [docs/offsets]
```
