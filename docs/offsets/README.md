# Win32 and Linux x86-64 member offsets

Every member of the game classes (the classes and structs `src/*.h` defines), with its offset in the Win32 build and in the Linux x86-64 build. The Win32 build is the one laid against the original `IWD2.exe`, so its offsets are the exe's.

| File | Contents |
|---|---|
| [win32-vs-linux64.tsv](win32-vs-linux64.tsv) | One row per member whose offset differs: class, member (inherited members are prefixed with their base, `CGameObject::m_pArea`), Win32 offset, Linux64 offset, delta |
| [win32-vs-linux64-classes.json](win32-vs-linux64-classes.json) | Per class: the two sizes, the member count, how many members move, and members present on one side only |

Snapshot of 2026-12-17 (`first` 4c46abdf7 plus the claude-layout pack(2) fixes): 1,175 classes compared, 82 with the same layout on both targets, 41,644 members that move in 1,068 classes. Pointers grow from 4 to 8 bytes, so everything after one shifts; `CGameSprite` is 0x9D16 bytes on Win32 and 0xD6BA on Linux. 49 classes have members on one side only, mostly fields of MFC base classes (`CPtrList`/`CObList` nodes and the like) that `compat/` replaces with its own.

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

The tool compares our Win32 layouts with `engine_structs.h` from IEexHelper (Bubb13, RedChimera/IEexHelper @ `9842a98b5d3f`, used with the author's permission). That header describes 536 engine structs with `#pragma pack(1)` and explicit `_0xNNNN` padding, so its member offsets are the original exe's, worked out independently of this project. clang computes its layouts for `i386-pc-windows-msvc`; our side is read straight from the Win32 PDB (every member, with its size), not from the table above, which only lists members that move between targets.

Structs are paired by name, then through the tool's `ALIASES` table where the two sides spell them differently (`CPtrList_CGameEffect` is our `CTypedPtrList<CPtrList,CGameEffect *>`, `CResBAM` our `CResCell`, `CResourceManager` our `CDimm`, ...); each alias was found by containment (both parents hold the struct at the same offset) and is cited in the table. The comparison then runs two ways:

- **by name**: members whose names match, as the first run did. [`ieexhelper-vs-ours.tsv`](ieexhelper-vs-ours.tsv) lists every OFFSET and SIZE disagreement, [`ieexhelper-vs-ours-first.tsv`](ieexhelper-vs-ours-first.tsv) the first divergent member per class with our header comment's offset.
- **by boundary**, names aside: both sides are flattened to their leaf members (bases and nested structs expanded, arrays and `std::` containers kept whole), and every member START on one side must be a start on the other too, or fall where the other side says nothing (IEexHelper's `_0x`/`paddingN` filler). A start strictly inside the other side's scalar (`SPAN`, `RSPAN`) or in our alignment padding (`GAP`) is a drift candidate. Typing differences are not: a start at an array element boundary, inside a union or `std::` container, or a nested struct exactly as wide as the other side's scalar (an `RGBQUAD` against a `DWORD`). [`ieexhelper-boundaries.tsv`](ieexhelper-boundaries.tsv) lists every candidate with both members, their spans, and our header comment for the member (the third witness); [`ieexhelper-pairs.tsv`](ieexhelper-pairs.tsv) lists every IEexHelper struct with its pair or the reason it has none, the members compared and matched, and its first candidate.

First run (2026-12-16): of 177 classes both sides define, 31 have members at different offsets, 275 members in all. [`ieexhelper-vs-ours-first.tsv`](ieexhelper-vs-ours-first.tsv) lists the first divergent member of each class, with the offset our own header comment gives. In 25 of the 31 that comment agrees with IEexHelper: the author read the right offset off the exe, but the compiled struct drifts (a missing pack, a field one size too big, padding the exe does not have). Spot-checked against the exe: the `CGameArea` constructor stores `m_iPicked` at `+0x246` (0x469E88), where IEexHelper and our comment put it; our build puts it at `+0x248`.

Second run (2026-12-17, `first` 4c46abdf7, boundary method): 306 of the 412 IEexHelper structs paired (216 by name, 90 through `ALIASES`), 106 left unpaired with the reason in `ieexhelper-pairs.tsv` (vtable structs, IEexHelper helper templates, VC6 STL and MFC internals that `compat/` replaces, derived UI/effect/projectile classes whose pairing needs the vtable their constructor stores). By name 1,728 members matched (the PDB read adds the members the Linux table omits), 145 at different offsets in 29 classes. By boundary 12,976 IEexHelper member starts compared, 12,278 matched, 1,369 candidates in 43 classes.

After the pack(2) fixes on claude-layout (same day; 32 commits, each pinned with exe-evidenced asserts): the same 306 pairs, 1,728 name-matched members with 125 at different offsets in 24 classes; by boundary 13,018 starts compared, 12,437 matched, 1,118 candidates in 35 classes. What is left sits in classes other workers own (CGameArea, CBaldurChitin, the CProjectile family, CUIControl*, CUIPanel, CGameStatic, CGameDoor, CGameContainer, CSearchBitmap, CVidMode, CCacheStatus, CGameAnimationType*, CScreenSpellbook), in compat containers (MFC maps, VC6 STL), or in IEexHelper itself (below).

Every row is a candidate, not a verdict: fix a layout only after an exe access (a constructor store, a marshal read) confirms the offset, and pin it with a `static_assert(offsetof(...))` on 32-bit builds. Size-only differences within 4-byte tail rounding are filtered out, since `pack(1)` sizes are not rounded the way the exe's allocations are.

Adjudicated rows:

- `CGameEffect` / `CGameEffectDamage` / `CGameEffectTimeStop` `m_secondaryType` (IEexHelper 0x4C, ours 0xCC): not drift. The exe reads and writes the field at object `+0xCC` (`0x48C310` ctor stores `in_ECX[0x33] = 1`, `0x4A3030` clears it, `0x4AED1A` and `0x4B5EA2` read `[this+0xCC]`), which is our compiled offset; IEexHelper's `CGameEffectBase` is itself 0xCC bytes and its `CGameEffect` embeds the effect-file block differently, leaving its `m_secondaryType` member at `0x4C` (0x80 shy). Pinned with 32-bit `offsetof` asserts in `src/CGameEffect.h`.
- `CGameDialogSprite` size (IEexHelper 0x5E, ours 0x62): not drift. The exe's dialog sprite spans 0x62: `CScreenWorld::CScreenWorld` puts `m_internalLoadedDialog` at `+0xEB0` (`0x685678`) and the next member `field_F12` at `+0xF12` (`0x68F6AF` stores its CPoint), while the sprite ctor clears `field_56` at `+0x56` (`0x6856BE`). IEexHelper's struct is 4 bytes shy (its tail ends at 0x5E, omitting the final `m_nMusicThreadPriority` at `+0x5E..+0x62`). Pinned with 32-bit `offsetof` asserts in `src/CGameDialog.h`.
- `CGameAnimation` size (IEexHelper 0x8, exe 0x0A): IEexHelper is 2 bytes shy. The exe's `CGameAnimation` is vptr at +0, `m_animation` at +4, `m_nSequence` at +8 = 0x0A bytes: `CScreenInventory::CScreenInventory` 0x623ECD stores the vtable at `+0x106` (key array at `+0x120`, 0x623EE9), `CScreenCreateChar::CScreenCreateChar` 0x605DD3 stores it at `+0x196` (`m_pVirtualKeys` at `+0x1A0`, 0x605DEA), and `CGameChunk`'s ctor puts it at `+0x7E` with `m_bMoving` at `+0x88` (evidence 70F4F0). Pinned in `src/CGameAnimation.h`.
- `CScreenCreateChar::m_animation` (IEexHelper 0x19A, exe 0x196): the exe ctor 0x605DD3 stores the CGameAnimation vtable at `0x196(%esi)` (`movl $0x84F1B8,0x196(%esi)`), so the member starts at +0x196 and the key array at +0x1A0; IEexHelper's layout puts it four bytes later. Pinned in `src/CScreenCreateChar.h`.

- `CProgressBar::m_nRemoteActionProgress` (IEexHelper 0x23, exe 0x24): IEexHelper is one byte early, and its size 0x6B is short of the exe's 0x6C. `CProgressBar::Initialize` addresses the array as `[eax-0x18]` with `eax = this+0x3C` (0x78BB8C), i.e. it starts at +0x24.
- `CVisibilityMap` size (IEexHelper 0x58, exe 0x5C): `CInfinity` follows the map in `CGameArea`, and the map's `m_pDynamicHeight` sits at +0x58 (ctor 0x5517DD); the exe object is 0x5C. Pinned in `src/CVisibility.h`.
- `st_tiledef` (IEexHelper 0x10 with `pTileSet` at +0xC, exe 0xC with it at +0x8): `CVRamPool` allocates `count*12` (`lea eax,[eax+eax*2]; shl eax,2`, 0x5CBEDC) and `InvalidateAll` reads `pTileSet` at `+8` (0x5CC01F). Ours (`TileDefinition`) matches the exe; IEexHelper's struct has an extra field.
- `CAbilityId::m_targetType` (IEexHelper splits +0xE/+0xF into two bytes `m_targetType`/`m_targetCount`): the exe treats +0xE as one WORD everywhere checked: the ctor stores `word [esi+0xE]` (0x504663), `operator=` copies a word (0x4B92A2/0x4B92A6), and `0x585E00` stores a word at `CButtonData+0x28` (= ability +0xE, 0x585EB1). Ours (`short`) matches the exe.
- `CInfGame::m_gameSave` (IEexHelper 0x43E2, exe 0x422C): already pinned in `src/CInfGame.h` (0x59CE7D, `GetGameSave` 0x453050); `m_cOptions` follows at 0x43EA.
- `UI_Control_st` +0xC/+0xD (IEexHelper byte `nType` + byte `nFlags`, ours WORD `nType`) and `UI_Control_Label_st`, `mosHeader_st`, `bifFileEntry_st`, `bifTilesetEntry_st`, `GUID`/`UnknownConnectionStruct`: naming or field-splitting only, with the same bytes on both sides. The exe tests bit 0 of the byte at +0xD (`test byte [edi+0xD],1`, 0x4D24B0), which our `nType & 0x100` reads.

```
python3 -I tools/ieex_layout_check.py <IEexHelper checkout> \
    /mnt/c/Users/<you>/iwd2r-build/build/windows-msvc-x86/RelWithDebInfo/iwd2r.pdb [docs/offsets]
```
