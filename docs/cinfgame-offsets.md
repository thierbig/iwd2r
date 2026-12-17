# CInfGame's 32-bit layout, measured (#246 B3)

**The question.** #246 B3 asked whether our `CInfGame` really puts `m_saveObjectList` where the
exe does. The issue's measurement said the exe has it at `+0x4A10` against our header's
`+0x4A4A` — a 0x3A gap that "predates the vptr shift and comes from `CCriticalSection`'s size
in `compat/`", so it was to be measured before anything else in that region was trusted.

**The answer.** The exe has it at **`+0x4A4A`**: the header comment is right and the `+0x4A10`
figure is not an offset of `CInfGame` at all. `CCriticalSection` contributes nothing — it is 32
bytes on both sides and both of its `CInfGame` instances sit where the exe has them. Our
compile *does* drift in that region, but by `-0x22`, and the whole 0x3A the issue was chasing
lives one class earlier, in `CInfButtonArray`. No code change: matching the exe means the global
2-byte packing described below, and nothing observable depends on it today (every access is by
member name).

## Ground truth: the exe's own ctor and dtor

`CInfGame::CInfGame` (0x59CC30) constructs every embedded class at a site the disassembly spells
out, and revisits `m_saveObjectList` again at 0x59D527 (the `CAIIdList::LoadList` call behind the
`SAVE_OBJECT_LIST_NAME` string at 0x8E74AC); `~CInfGame` (0x59ECB0) destroys it at 0x59F00E.

| site | store | member |
|---|---|---|
| 0x59CC5F | `leal 0x1b58(%esi),%edi`; `InitializeCriticalSection(+8)` at 0x59CC7E | `field_1B58` (CCriticalSection), 0x1B58..0x1B78 |
| 0x59CC84 | `leal 0x1b78(%esi),%ecx` | `m_worldTime` (CTimerWorld) |
| 0x59CC9C | `movl %eax,0x1b86(%esi)` | `field_1B86` (CString) |
| 0x59CCC0 | `leal 0x1bb2(%esi),%ecx` | `m_multiplayerSettings` |
| 0x59CCD3 | `leal 0x1c78(%esi),%ecx` | `m_cButtonArray` |
| 0x59CCE6 | `leal 0x3662(%esi),%ecx` | `m_cVRamPool` |
| 0x59CD17 | `leal 0x3672(%esi),%ecx` | `m_rgbMasterBitmap` (CVidBitmap) |
| 0x59CFD2 | `leal 0x4a04(%esi),%edi`; vtable 0x848218; `InitializeCriticalSection(+8)` at 0x59CFF2 | `m_disposableItemsCritSect`, 0x4A04..0x4A24 |
| 0x59CFFA | `leal 0x4a24(%esi),%ecx`, blockSize 10 | `m_lDisposableItems` (CPtrList) |
| 0x59D00D | `leal 0x4a4a(%esi),%ecx`, ctor 0x40A1D0 | **`m_saveObjectList`** (CAIIdList) |
| 0x59D020 | `leal 0x4a91(%esi),%ecx` | `m_cTravelScreenArea` (CResRef) |
| 0x59F00E | `leal 0x4a4a(%esi),%ecx`, dtor 0x40A3E0 | `~CAIIdList` |

Two consequences:

- The exe's `m_saveObjectList` is `+0x4A4A`, exactly the header's comment, and `CAIIdList` spans
  `0x4A4A..0x4A8A` (0x40) there — the same 0x40 our header has carried since the vptr landed
  (`d2cd8d51`). The turn of the issue's note — "moved from 0x4A0C to 0x4A10" — does not describe
  this object at any point.
- No `CInfGame` code anywhere references `+0x4A0C` or `+0x4A10`. The only two occurrences of
  those displacements in the whole binary are `CBaldurChitin::CBaldurChitin`'s stores at
  0x4229B3 (`movw %bp,0x4a0c(%esi)`) and 0x4229C0 (`movw %dx,0x4a10(%esi)`) — a different object
  with its own layout. That is the likeliest origin of the `+0x4A10` figure.

Other displacements in the region that the exe itself uses: 0x1B7E read as a dword
(`m_bGameLoaded`, e.g. 0x4F7331), 0x1B84 as a byte (`field_1B84`, 0x473DFF), 0x1B86 as a CString
(0x474DA0), 0x366E (`field_366E`, 0x59D5CD), 0x372C (`m_cObjectArray`, e.g. 0x404D60) and 0x37E2
(`m_gameAreas`, 0x406788). All match the header comments.

## What our headers compile to

Probe: 32-bit `offsetof()` over every `/* 0xNNN */` member of `CInfGame`.

```
cl /nologo /EHsc /std:c++17 /W0 /Isrc /Icompat /I. probe.cpp   (MSVC x86, the rig's VS BuildTools)
g++ -m32 -std=c++20 -Wno-invalid-offsetof -Isrc -Icompat -I. probe.cpp   (Linux gate box)
```

Both compilers print the same numbers, member for member, so the table can be reproduced on
either host. The probe is a few lines of Python that read the header's `/* 0xNNN */` comments and
emit one `offsetof()` line per member; the runs behind this table were the rig's VS BuildTools
x86 compiler (`vcvars32`) and GCC 16 `-m32`.

| member | exe (header comment) | compiled | delta |
|---|---|---|---|
| `m_worldTime` | 0x1B78 | 0x1B78 | 0 |
| `m_bGameLoaded` | 0x1B7E | 0x1B80 | +2 |
| `m_multiplayerSettings` | 0x1BB2 | 0x1BB4 | +2 |
| `m_cButtonArray` | 0x1C78 | 0x1C80 | +8 |
| `m_cVRamPool` | 0x3662 | 0x3630 | -0x32 |
| `m_rgbMasterBitmap` | 0x3672 | 0x3640 | -0x32 |
| `m_cObjectArray` | 0x372C | 0x36F8 | -0x34 |
| `m_cRemoteObjectArray` | 0x375A | 0x3728 | -0x32 |
| `m_visibleArea` | 0x37E0 | 0x37B0 | -0x30 |
| `m_gameAreas` | 0x37E2 | 0x37B4 | -0x2E |
| `m_disposableItemsCritSect` | 0x4A04 | 0x49E0 | -0x24 |
| `m_lDisposableItems` | 0x4A24 | 0x4A00 | -0x24 |
| `m_currArmor` | 0x4A40 | 0x4A1C | -0x24 |
| **`m_saveObjectList`** | **0x4A4A** | **0x4A28** | **-0x22** |
| `m_cTravelScreenArea` | 0x4A91 | 0x4A6F | -0x22 |

Per-class sizes behind the drift, measured the same way and checked against the exe's ctor
stores:

| class | exe | ours | why |
|---|---|---|---|
| `CCriticalSection` | 0x20 | 0x20 | both instances (0x1B58, 0x4A04) land on the exe's bytes; `compat/mfc_sync.h` already pins 32 bytes |
| `CTimerWorld` | 0x06 | 0x08 | 4-byte alignment rounds the 4+1+1 tail; the exe's `m_bGameLoaded` at 0x1B7E is the proof it is 6 there |
| `CMultiplayerSettings` | 0xC6 | 0xCC | its own tail alignment, +6 |
| `CInfButtonArray` | 0x19EA | 0x19B0 | -0x3A, broken down below |
| `CVidBitmap` | 0xBA | 0xB8 | -2 |
| `CGameObjectArray` | 0x2E | 0x30 | +2 |
| `CGameRemoteObjectArray` | 0x86 | 0x88 | +2 |

The remainder is padding: every 4- or 8-aligned member (the `m_gameAreas` pointer array, the
`CGameSave`/`CGameOptions` tails, `m_ptAreaStart`, `m_entanglePalette`, the CAIIdList itself)
picks up 2 bytes where the exe's packing leaves none. That is the +0xC between `m_visibleArea`
and `m_disposableItemsCritSect` and the +2 that puts our `m_saveObjectList` at 0x4A28 rather
than 0x4A26.

## The 0x3A is `CInfButtonArray`, not `CCriticalSection`

The exe's own ctor for it (0x5879E0, entered from `CInfGame::CInfGame` at 0x59CCD3) settles the
whole span:

- 0x587A05/0x587A09: the settings array is constructed with `__ehvec_ctor(array, size=0x1E0,
  count=0xC, ctor=0x587960, dtor=0x587B80)`, so `CInfButtonSettings` is **0x1E0** there — the
  same as ours — and the array ends at `+0x1680`.
- 0x5895E8 onward: `m_buttonTypes` is written at `+0x16B0` (twelve dwords, `0x16B0..0x16DC`), so
  the exe has **0x30 bytes at `+0x1680..+0x16AF` that our header does not declare**. No member
  offset in that window appears anywhere in the exe's code, so nothing observable lives there.
- 0x587A4D: `m_stateStack` is the Node-allocator form at `+0x1986` and spans 0x2C
  (`+0x1986..0x19B2`); our `CList<INT, INT>` is 0x1C.

So ours is 0x30 (the undeclared member) + 0x10 (`CList` vs the deque) = 0x40 short, less 6 bytes
of alignment ours adds instead (2 before `m_stateStack`, 2 more before `field_19DC`, 2 at the
tail): net -0x3A. `sizeof(CInfButtonSettings)` itself is right.

## Why the exe is smaller everywhere: it is packed to 2

`CTimerWorld` is 6 bytes in the exe and 8 here; the exe's `CAIIdList` starts at a 2-aligned
address (0x4A4A) where ours aligns it to 4; the exe's `field_19DC` follows one byte at `+0x19DB`
with a single pad byte where ours 4-aligns the same dword three bytes further on. Every one of
those is what `/Zp2` (2-byte struct packing) does, and none of them is what our headers do — the
tree applies `#pragma pack(push, 2)` only to the classes that were found to need it (`CChitin`,
`CMessage`, `CDerivedStats`, `CMoveList`, `CButtonData`, …), not globally. The exe was evidently
built with the packing on for everything.

## Verdict

No code. Matching the exe in this region would mean a `#pragma pack(2)` over `CInfGame` and the
six embedded classes above — moving every member after `+0x1B7E` and re-validating every raw
offset that touches the object (the marshalling casts in `CInfGame::Marshal`/`Unmarshal`, the
`CDimm`/`CVidCell` placement, `CGameAIBase` 0x2949's list walk). Every other access in the tree
goes through the member name, so the drift is invisible to behaviour today; the fix is only
worth doing if something needs a raw offset in the region, and it has to be done as one piece,
not class by class.

What *is* worth carrying forward:

- `m_saveObjectList` sits at `+0x4A4A` in the exe — cite 0x59D00D (ctor), 0x59D527 (its `LoadList`)
  and 0x59F00E (dtor) rather than the issue's `+0x4A10`.
- `compat`'s `CCriticalSection` is not a source of drift; it is 32 bytes, matching MFC and the
  exe at both sites.
- The 32-bit probe (two commands above) reproduces the whole table on either host, so any future
  claim about this object's offsets can be checked in a minute instead of re-derived from the
  comments.

## Fixed (2026-12-17, #246 layout B)

`CInfGame` and every embedded class that contributed size or padding drift now carry
`#pragma pack(push, 2)` and 32-bit `static_assert` pins:

- `CInfGame` — size `0x50DE`; the ctor 0x59CC30 and the accessors pin every boundary
  (`m_bGameLoaded +0x1B7E`, `m_cButtonArray +0x1C78`, `m_rgbMasterBitmap +0x3672`,
  `m_cObjectArray +0x372C`, `m_gameSave +0x422C`, `m_cOptions +0x43EA`, `m_saveObjectList +0x4A4A`).
- `CTimerWorld` `0x06`, `CMultiplayerSettings` `0xC6` (CPoint at `+0x92`), `CAIGroup` `0x22`
  (`m_memberList +0x06`), `CGameObjectArray` `0x2E`, `CGameRemoteObjectArray` `0x86`,
  `CGameSave` `0x1BE`, `CGameOptions` `0xDE` (`m_nNightmareMode +0xC2`), and `CVidBitmap` `0xBA`.
- `CInfButtonArray` `0x19EA`: the 0x30-byte block at `+0x1680..+0x16B0` (m_buttonTypes at
  `+0x16B0`, written at 0x5895E8), plus 0x10 bytes after our 0x1C-byte `CList` so the original
  0x2C deque footprint still ends at `field_19B2` (`+0x19B2`).
- `CVidBitmap`: the exe has a `CString` at `+0xB2` between `m_nBitCount` (`+0xB0`) and
  `m_bDoubleSize` (`+0xB6`): ctor 0x7B2A40 stores the empty CString pointer from 0x8C1758 at
  `+0xB2` and dtor 0x7B2DB0 destroys it. The field is declared as `field_B2`; no other exe access
  reads it.

`tools/ieex_layout_check.py`'s TSV is generated from an external IEexHelper checkout that was not
available for regeneration here. After this fix the 30 rows for `CInfGame` whose IEexHelper
offset matches the exe are cleared. Two TSV rows are IEexHelper discrepancies, not layout drift:
`m_gameSave` (TSV 0x43E2) is at `+0x422C` in the exe (GetGameSave 0x453050 returns `ecx+0x422C`;
ctor 0x59CE7D constructs it there and 0x59CEB6 starts `m_cOptions` at `+0x43EA`), and
`m_nDifficultyLevel` (TSV 0x4456) is at `+0x4BD8` in the exe (SaveOptions 0x5AA7DA reads
`+0x4BD8`; `+0x4456` is `m_cOptions + 0x43EA + 0x6C`, the option copy). The TSV regenerated
against IEexHelper will keep those two rows until the IEexHelper definition/parser mismatch is
settled.
