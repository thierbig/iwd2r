# IEex on iwd2r: inventory

What IWD2EE's script extender (IEex) needs from the engine, measured from IWD2EE's Lua and from a run of that Lua against the prototype host in `ieex/` (built with the IWD2EE support, CMake option `IWD2R_IWD2EE`, off by default). The IWD2EE Lua itself is in `mod/iwd2ee/` under the team's grant (docs/THIRD_PARTY.md). The tools below read a local copy (`~/.local/share/iwd2r/refs/IWD2EE`) and write only counts, names and addresses.

| File | Contents | Made by |
|---|---|---|
| [native-api.tsv](native-api.tsv) | Every function the Lua calls that Lua does not define: provider, call sites in the boot-reachable files and in all files | `tools/ieex/inventory.py` |
| [addresses.tsv](addresses.tsv) | Every exe address the Lua names, by kind (hook, patch, call, data, table, ...), with the exe function that contains it, the offset into it, our port status, Bart's lane, the subsystem and the seam it needs | `tools/ieex/inventory.py` |
| [externs.tsv](externs.tsv) | The `IEex_Extern_*` Lua callbacks and the hooks that call them | `tools/ieex/inventory.py` |
| [struct-offsets.tsv](struct-offsets.tsv) | Every `IEex_Read*/Write*(base + 0xOFF)`, attributed to a class by its base variable | `tools/ieex/inventory.py` |
| [struct-offsets-check.tsv](struct-offsets-check.tsv) | Those offsets against our Win32 layout and IEexHelper's `engine_structs.h` | `tools/ieex/offset_check.py` |
| [boot-measured.tsv](boot-measured.tsv) | What the prototype's run of the boot hit: every exe-image write run, every native/call/global the host lacks | `tools/ieex/boot_report.py` |
| [summary.json](summary.json) | The counts quoted here | `tools/ieex/inventory.py` |

Regenerate:

```
python3 -I tools/ieex/inventory.py [--iwd2ee DIR] [--helper DIR]
python3 -I tools/ieex/offset_check.py PDB_X86 --helper-json FILE
build/ieex-gcc/ieex/iwd2r_ieex_boot --override DIR/iwd2ee/ieex_override --exe IWD2.EXE --game GAME/ --out boot.jsonl
python3 -I tools/ieex/boot_report.py boot.jsonl
```

## 1. How IEex boots on the original exe

1. **Loader.** IWD2EE ships `IWD2EE.exe`, a loader that starts `IWD2.exe` suspended and injects `IEex.dll` (`ieex_main_folder/`).
2. **DLL.** `IEex.dll` loads `lua51.dll` (LuaJIT 2.0.5), makes a Lua state (the *sync* state, `_g_lua`) and registers six functions only: `IEex_Init`, `IEex_AddressList`, `IEex_WriteByte`, `IEex_ExposeToLua`, `IEex_Call`, `print`. It then runs `override/M__IEex.lua`.
3. **Lua bootstraps itself.** IEex's Lua contains an x86 assembler (`IEex_WriteAssembly`, `IEex_Common_State.lua`). With `IEex_WriteByte` and the loader's label list (`IEex_AddressList`: `_malloc`, `_free`, `__ftol2_sse`, the Lua C API, `LoadLibraryA`/`GetProcAddress`) it assembles the rest of its native API into VirtualAlloc'd pages and exposes it: `IEex_ReadDword`, `IEex_ReadString`, `IEex_ReadLString`, `IEex_WriteString`, `IEex_WriteLString`, `IEex_RunWithStack`, `IEex_ReadUserdata`, `IEex_ToLightUserdata`, `IEex_GetCurrentThread`, `IEex_GetMilliseconds`, the cursor wrappers and the stack dumpers.
4. **IEexHelper.** `IEex_DllCall("IEexHelper", "InitHelperDLL")` and `ExposeFunctions` load Bubb13's C++ helper, which registers 62 more Lua functions (the *bridges*: shared tables between the two Lua states, locks, timers, key handling, `IEex_Helper_Memset`, ...) and exports 50 C functions the generated assembly calls (`IEex_Helper_GetAsyncKeyStateWrapper`, `IEex_Helper_LockGlobalDirect`, ...). `IEex_Helper_Addresses.lua` hands it 221 exe addresses; IEexHelper also hooks the exe from C++ (`RenderHooks.cpp`, `thread_hooks.cpp`, `raw_input.cpp`, `window_proc.cpp`).
5. **State files.** `IEex_IWD2_State.lua` loads, in order: TRA, WEIDU, INI, Bridge, IWD2_Common_State, Core, Debug, Action, Creature, Opcode, Key, Gui, Render, Resource, Projectile, StartupFixes, Dev, FakeInputRoutine, UncapFPS, then the modules `IEex_INI` enables (IWD2EE enables only `EX_SKLPT`).
6. **Patch files.** `IEex_IWD2_Patch.lua` runs Core, Trigger, Action, Creature, Opcode, Gui, Render, Key, Projectile, Sound, LoadTimes, UncapFPS, MiscFixes and Debug patches. Each hook writes a jump at an exe address into generated code that saves registers, calls an `IEex_Extern_*` Lua function through the Lua C API (`IEex_GenLuaCall`), restores and jumps back. Then `IEex_Helper_InitAddresses`, and `print("IEex startup completed successfully!")`.
7. **Async state.** Two of the Core hooks run later, when the game starts its threads: at exe 0x7901FE (`CChitin::InitInstance`, before its `CreateThreadWrapper` call 0x7E9429 starts the game thread) the sync state's `IEex_Extern_CreateAsyncState` writes its labels to shared memory; at 0x7928E0 (`MainAIThread`, the game thread's entry) a second Lua state (`_g_lua_async`, made with `_luaL_newstate`) runs `override/IEex_Async.lua`, which reloads Common_State and IWD2_State, indexes resources (Stage 1: the key table, scrolls; Stage 2: the master spell lists, the panels) and releases the sync thread. From then on the hooks call into whichever state owns the thread.

The boot reaches 43 of IWD2EE's 47 Lua files, 59,858 of 82,411 lines. `IEex_Trace.lua` (a debug tracer with 11,262 hook sites) is not loaded by default and is left out of every count below.

**What IWD2EE adds** over IEex's own core: the IWD2-specific state and patch files above (the `IEex_IWD2_*`, Creature/Opcode/Gui/Key files are IWD2EE's), about 300 Lua opcode functions (`ME*`/`EX*`, invoked by opcode 500), the ini (`IEex_INI.lua`), and its game data: in the mod's `itm/spl/eff` folders, 1,300 files use opcode 500, 72 use 502 and 1 uses 501, naming 211 distinct Lua functions (`EXDAMAGE` 650 times, `MESPLSAV` 363, ...).

## 2. The native API

[native-api.tsv](native-api.tsv) lists 148 names; in the boot-reachable files they are called from 5,761 sites.

| Provider | Functions | Boot call sites | Notes |
|---|---|---|---|
| IEex.dll | 6 | 482 | `IEex_WriteByte` 284, `IEex_Call` 127, `print` 52, `IEex_ExposeToLua` 17 |
| IEex-assembled | 15 | 4,803 | `IEex_ReadDword` 3,979, `IEex_ReadLString` 710, `IEex_WriteLString` 61, `IEex_ReadString` 22, `IEex_WriteString` 15 |
| IEexHelper (Lua) | 62 | 403 | bridges: `GetBridge` 78, `GetBridgeNL` 61, `SetBridgeNL` 54, `SetBridge` 51, `SynchronizedBridgeOperation` 42 |
| IEexHelper exports (called from hook assembly) | 50 | 70 | `GetAsyncKeyStateWrapper` 16, `PostItemSlotRenderHook` 4, `UnlockGlobalDirect` 4 |
| Lua standard library | 13 | | `ipairs`, `tonumber`, `pairs`, `tostring`, `dofile`, `loadstring`, `unpack`, `math.pow`, `bit.*`, `io.open`, `os.execute` |
| Unresolved | 2 | 3 | `IEex_GetSpellState`, `IEex_DemandResData`: called but defined nowhere in IWD2EE (dead paths) |

Everything IEex reads or writes goes through `IEex_ReadDword` (returns a signed 32-bit value; `IEex_ReadByte/Word` are Lua masks over it) and `IEex_WriteByte` (`IEex_WriteDword` is four of them). Strings go through `IEex_Read/WriteString/LString`. So the whole memory interface is two primitives on 32-bit addresses.

The Lua dialect is LuaJIT 2.0's Lua 5.1: `bit.*` with signed 32-bit results, `\z` in strings, `unpack`, `loadstring`, `math.pow`, `xpcall` with arguments; no `ffi`, no `jit`, no `goto`. One quirk matters: `tonumber("0x76", 16)` is 118 in LuaJIT (strtoul) and `nil` in PUC Lua, and IEex's assembler depends on it. The runtime is therefore LuaJIT 2.1 itself: its `math.random` repeats 2.0.5's sequence for the same seed (IWD2EE seeds it with `os.time()`), pinned for three seeds by `ieex/test_ieex.cpp`; that holds on FMA targets (arm64) only because LuaJIT is built with `-ffp-contract=off`.

## 3. Exe addresses

[addresses.tsv](addresses.tsv) has 831 addresses. By kind:

| Kind | Count | What it needs from iwd2r |
|---|---|---|
| hook | 244 | a callback point in our function at that instruction (or a replaced function) |
| patch | 98 | a behaviour change in our source (NOPs, changed constants, changed jumps) |
| helper | 199 | addresses IEexHelper receives; its C++ detours become C++ seams |
| table | 80 | constructor / vtable addresses used as type tags or call targets |
| call | 58 | `IEex_Call` targets: an exe function → our function binding |
| data / data-read / data-write | 98 | exe globals → our globals (`g_pBaldurChitin` 0x8CF6DC, `g_pChitin` 0x8CF6D8, the IAT slots for `GetPrivateProfile*`, ...) |
| asm-target / asm-imm | 54 | addresses inside generated code (callees, immediates) |

**Hooks and patches (342 sites).** 295 are mid-function (not at a function entry), so on iwd2r each one is a named callback point inside a ported function rather than a detour. By the port status of the containing function: 325 ported, 14 not ported, 1 stub, 2 library. 218 are in Bart's lane. By seam: 229 callback points, 72 behaviour changes in our source, 28 table entries, 11 global bindings.

| Subsystem | Sites | Ported | Not ported | Bart's lane | Callback / behaviour change |
|---|---|---|---|---|---|
| CInfGame | 45 | 45 | 0 | 45 | 29 / 16 |
| CGameSprite | 36 | 36 | 0 | 36 | 30 / 6 |
| CChitin | 30 | 30 | 0 | 0 | 25 / 5 |
| CScreenWorld | 21 | 21 | 0 | 21 | 15 / 6 |
| CGameArea | 12 | 12 | 0 | 0 | 7 / 5 |
| CUIControlButtonWorldContainerSlot | 12 | 12 | 0 | 12 | 12 / 0 |
| CScreenMultiPlayer | 11 | 0 | 11 | 11 | 11 / 0 |
| CScreenSinglePlayer | 10 | 10 | 0 | 10 | 9 / 1 |
| CScreenKeymaps | 9 | 9 | 0 | 9 | 0 / 9 |
| CBaldurChitin | 8 | 8 | 0 | 0 | 6 / 2 |
| CScreenConnection | 8 | 8 | 0 | 8 | 7 / 1 |
| CCacheStatus, CGameContainer, CScreenCharacter, CScreenWorldMap | 7 each | 7 | 0 | 14 | |
| CBaldurMessage, CUIPanel, CScreenOptions | 6 each | 6 | 0 | 6 | |
| CDerivedStats, CGameAIBase, CVidInf, (no symbol) | 5 each | | 1 stub, 5 unnamed | 5 | |
| 45 smaller subsystems (under 5 sites each) | 74 | | | | |

The unported sites are all in `IEex_UncapFPS_Patch.lua` (the multiplayer screen 0x649990/0x64C600 and four unnamed functions: 0x431560, 0x43D8D0, 0x651950, 0x651E30, 0x78C90B) plus `CDerivedStats::~CDerivedStats` (0x5D6650, a stub, hooked by `IEex_Creature_Patch.lua`) and two in the C runtime (`_sscanf` 0x7E7B99, 0x7F0C70).

**IEex_Call targets (58).** 49 are ported functions (`CResItem::Demand` 0x4015B0, `CInfinity::SetViewPosition` 0x5D11F0, `CGameSprite::ProcessEffectList` 0x72DE60, `CUIPanel`/`CUIManager` methods, `CGameSprite::GetName`, ...), 5 are MFC library functions (`CPtrList::AddTail` 0x7FBE4E, `CPtrList::RemoveTail`, `CString` construct/destruct/assign) and 4 are unported or stubs. The MFC ones matter: on iwd2r those types are `compat/`'s, with their own layout.

**Externs.** 97 `IEex_Extern_*` callbacks are defined; 91 are called from hook code.

## 4. New effect opcodes

`IEex_Opcode_Patch.lua` adds three opcodes with `IEex_WriteOpcode` (`IEex_Common_State.lua`): it builds a vtable for a new `CGameEffect` subclass (0x18C-byte objects, the size `CGameEffect::DecodeEffect` allocates) and patches the default case of the decode switch at **0x48C882** (`CGameEffect::DecodeEffect`; unmatched opcodes fall through to 0x492C44) to construct it through 0x48C310.

| Opcode | Name | Does |
|---|---|---|
| 500 | `IEex_InvokeLua` | calls the Lua function named by the effect's resref, `(effectData, creatureData)`, in the async state |
| 501 | `IEex_ModifyData` | writes a value at an offset of the target |
| 502 | `IEex_ScreenEffects` | registers a Lua screen-effects filter for the target |

On iwd2r this is one seam in `CGameEffect::DecodeEffect`'s default case (Bart's lane: reported, not changed here) plus three `CGameEffect` subclasses whose `ApplyEffect` calls into the host. An IWD2EE save holds effects with these opcodes, which is why our engine stops on one: without the seam the decode has no class for 500.

## 5. Struct offsets

The Lua's 7,287 memory accesses with a constant offset (`IEex_ReadDword(base + 0xOFF)`) form 1,243 (base, offset) pairs; 6,627 of the accesses (91%) are attributed to a class by the base variable's name ([struct-offsets.tsv](struct-offsets.tsv), `BASE_CLASS` in `inventory.py`; `eData` is the effect as an EFF v2 record, `CGameEffect - 4`). CGameEffect (3,530) and CGameSprite (2,302) dominate; 476 accesses read resource file records (ITM/SPL/2DA bytes, layout-independent).

[struct-offsets-check.tsv](struct-offsets-check.tsv) checks each (class, offset) against our Win32 layout (the MSVC x86 build's PDB) and IEexHelper's `engine_structs.h` (Bubb13's exe layout, laid out by clang as `tools/ieex_layout_check.py` does):

| Status | Pairs | Access sites | Meaning |
|---|---|---|---|
| agree | 358 | 5,803 | both layouts start a member at the same place |
| ours-finer | 58 | 363 | IEexHelper has no name there, we do |
| file-format | 65 | 273 | a resource file record |
| beyond | 54 | 117 | past our sizeof: the base is a subclass (animation and projectile types) |
| differs / ours-array / ours-gap | 20 | 62 | the two layouts disagree, or IEexHelper names bytes inside one of our arrays |
| helper-only | 3 | 9 | |

The real disagreements are 2-byte alignment drifts that the exe settles in IEexHelper's favour, and that `docs/offsets/ieexhelper-vs-ours-first.tsv` already lists: `CProjectile` source/target ids at 0x72/0x76 (exe 0x529539 `mov [esi+0x72],ebx`, 0x52953c `mov [esi+0x76],ebx`; ours 0x74/0x78), `CInfinity::m_ptScrollDest` at 0x18E (exe 0x5cc59b; ours 0x190), `CGameArea::m_iPicked` at 0x246 and the cursor at 0x256/0x25A (exe 0x469e88, 0x46e472; ours 2 bytes later). Our header comments have the exe's numbers; the Win32 build does not, and no static_assert pins these members.

`docs/offsets/win32-vs-linux64.tsv` is a snapshot (2026-12-16, `first` b3e842d2d) older than the CGameSprite layout work: it has `m_equipment` at 0x4148, the exe and today's build 0x4AD8 (`[edi+eax*4+0x4ad8]` at 0x444afd). The prototype therefore does not read that file: `tools/ieex/gen_layout.py` takes the Win32 offsets from the PDB the same way `tools/offset_table.py` does, and the host offsets come from the compiler.

## 6. The prototype

This section describes the separate test program `iwd2r_ieex_boot`. The same runtime now runs inside the engine, without the exe image and without the patch files: [docs/iwd2ee.md](../iwd2ee.md).

`ieex/` (built with `-DIWD2R_IWD2EE=ON`) is a LuaJIT 2.1 host (`third_party/luajit`, the Lua 5.1 C API, LuaJIT's own `bit`; `tonumber(s, base)` is wrapped to keep a 32-bit `strtoul`, as on Win32) that implements IEex.dll's six functions, the assembled natives, IEexHelper's Lua API (bridges reimplemented) and the loader labels, over a virtual 32-bit address space:

- The original exe's image (read as data with `--exe`) at 0x400000. Writes to it are journaled as patches, never applied: they are the hook list.
- `IEex_Malloc` blocks, code pages and label slots at 0x10000000 and up.
- Views of live engine objects. A view address plus an exe offset is translated, byte by byte, to the member at that exe offset in this build: tables generated from the Win32 PDB (279 classes, 6,303 members at `first` 75f1a5c96) give the exe offset, `offsetof`/`decltype` give the host offset and type. Pointer members read as view addresses of their pointee and take view addresses on write; scalars are sign/zero-extended when sizes differ (`long`); heap arrays need an extent rule (`CDimmKeyTable::m_pEntries` counted by `m_nEntries`); a pointer to an unknown type is an empty view that reads zero. No host byte is read that the types do not prove is there.

`iwd2r_ieex_boot` runs IWD2EE's boot through both states with no game: the sync boot completes (`IEex startup completed successfully!`, 343 exe-image write runs, all of them in the inventory), the async state initializes and indexes the real CHITIN.KEY through a live `CDimm` (`ieex/engine_seam.cpp`), even with `--strict`. Where it stops is the next layer: `CDimm::GetResObject` (0x786DF0, 270 calls: resources need the real resource manager), `CBaldurChitin::m_pObjectGame` (no `CInfGame`), the screens and two engine statics (`CVidMode` 0x8BA31C/0x8BA320).

The runtime is LuaJIT 2.1 (owner's decision, 2026-12-18), as P2 plans; the prototype first ran on Lua 5.2.4 with a `bit` and `tonumber` of LuaJIT's semantics, both now gone except the 32-bit `tonumber(s, base)` wrapper. The swap changed no result: the same `--strict` boot regenerates [boot-measured.tsv](boot-measured.tsv) byte for byte.
