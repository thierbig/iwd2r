# IEex patch sites: triage

Phase P0 of the IWD2EE plan. [site-triage.tsv](site-triage.tsv) has one row for each place where IWD2EE's IEex Lua (`mod/iwd2ee/ieex_override/`, RedChimera/IWD2EE at 60de546) changes `iwd2.exe`'s code. Each row gives a verdict on what iwd2r has to do there, and the phase in which it does it.

Regenerate (reads the original checkout, so line numbers are the originals'; the files in `mod/iwd2ee` are identical, see its MANIFEST):

```
python3 -I tools/ieex/site_triage.py
```

## What counts as a site

- **hook**: an `IEex_Hook*` call. Generated code is jumped to from that address and usually calls a Lua `IEex_Extern_*` function or an IEexHelper export.
- **patch**: `IEex_WriteAssembly` at an exe address, which overwrites instructions (NOPs, changed jumps, a jump into IEexHelper).
- **poke**: `IEex_WriteByte/Word/Dword` into the code section, which changes a constant inside an instruction (feat and skill table sizes, the level cap, assertion strings).

Addresses are taken where the Lua names them: as a literal (373 sites), through a local that holds a literal (8), or as each element of an `ipairs({...})` loop around the hook call (47). The hook library's own internals in `IEex_Common_State.lua` are not sites. `IEex_Trace.lua` (11,262 debug hooks, not loaded by default) is left out. So are the hooks IEexHelper installs from its C++ (render, thread, raw input, window procedure); those appear in the spike's inventory as helper addresses, not here.

The spike's `docs/ieex/addresses.tsv` (branch `claude-ieex`) lists 342 hook and patch addresses, and all 342 are in this table. This table adds the 26 pokes, 55 sites whose address arrives through a variable, and the repeat sites at the same address. 428 rows cover 426 distinct addresses in 226 exe functions.

## Columns

`address`, `kind`, `lua_site` (file:line at 60de546), `address_from`, `what` (the Lua's own comment for the site; where there is none, the comment of the enclosing `-- Title --` banner (`section:`), or one read off the code; with `[calls ...]` listing the externs and IEexHelper exports named inside the hook), `exe_function` (Ghidra export start, name and offset), `iwd2r_function` and `iwd2r_marker` (the `// 0xADDR` marker of that function's start in `src/`), `ported`, `lane`, `verdict`, `phase`, `inferred`, `why`.

`lane` is `bart` when the containing function belongs to a class on the Bart's-lane list in the agent rules (by class prefix of our name, the exe name or the source file), or lies in the MP screen range 0x640000-0x652E50. Otherwise it is `open`.

Verdicts:

- **NEEDED**: IWD2EE depends on the behaviour. For P1 to P4 this means a seam or a behaviour change in iwd2r's own code. For P5 the behaviour is wanted, but it is rebuilt as a native iwd2r feature, not as a seam at this address.
- **NOT-NEEDED**: workarounds for the exe or its platform: DirectDraw/cnc-ddraw/WineD3D, the uncapped-frame-rate thread rework, `GetAsyncKeyState`/cursor wrappers, assertion and crash reporting, debug and developer aids, races between the exe's two threads.
- **IWD2R-FEATURE**: iwd2r already does this natively, so the site needs no work: widescreen and resolution (`Resolution`/`Height`/`Scale`/`World Scale`, the centred 800x600 UI, the world view laid out above the bottom panels), load times, scrolling.

`inferred=yes` marks a verdict that rests on judgement and not on what the Lua's comment says. The rules, with the reason for each line range, are the `RULES` table in `tools/ieex/site_triage.py`.

## Counts

By verdict:

| Verdict | Sites | Bart's lane | Open | Inferred |
|---|---|---|---|---|
| NEEDED | 213 | 164 | 49 | 16 |
| NOT-NEEDED | 142 | 84 | 58 | 12 |
| IWD2R-FEATURE | 73 | 31 | 42 | 55 |
| **All** | **428** | **279** | **149** | **83** |

NEEDED by phase:

| Phase | Sites | Bart's lane | Exe functions (of them Bart's) | What |
|---|---|---|---|---|
| P1 | 1 | 1 | 1 (1) | the default case of `CGameEffect::DecodeEffect` (0x48C882), where opcodes 500-502 enter |
| P2 | 8 | 1 | 7 (1) | runtime bootstrap: async state, sync tick, startup stages 0-2, the console running Lua |
| P3 | 83 | 79 | 39 (36) | Creature and Opcode patch files, creature feat and skill tables (`IEex_Core_State.lua`), feats applying spells, OnRemove on unequip, persistent SPECIAL_1/TEAM scripts |
| P4 | 51 | 33 | 40 (26) | actions, trigger, projectiles, races, chargen and level-up feats, spontaneous casting, stores, the optional rules modules (`EX_*`) |
| P5 | 70 | 50 | 44 (32) | quickloot, container highlight, fog of war, key bindings, tooltips, record descriptions, dialog QoL |

By kind: hook 268 (NEEDED 115, NOT-NEEDED 123, IWD2R-FEATURE 30), patch 134 (75 / 17 / 42), poke 26 (23 / 2 / 1).

By file:

| Lua file | NEEDED | NOT-NEEDED | IWD2R-FEATURE |
|---|---|---|---|
| `IEex_Core_State.lua` (feats, skills) | 54 | | |
| `IEex_Gui_Patch.lua` | 56 | 8 | 25 |
| `IEex_Creature_Patch.lua` | 25 | | |
| `IEex_Core_Patch.lua` | 21 | 6 | 1 |
| `IEex_Render_Patch.lua` | 17 | 6 | |
| `IEex_Projectile_Patch.lua` | 11 | | |
| `IEex_Opcode_Patch.lua` | 9 | | |
| `EX_XPCAP.lua`, `EX_FAVCL/LVADJ/SKLPT.LUA` | 9 | | |
| `IEex_Action_Patch.lua` | 6 | | |
| `IEex_Key_Patch.lua` | 3 | 20 | 9 |
| `IEex_Trigger_Patch.lua`, `IEex_MiscFixes_Patch.lua` | 2 | | |
| `IEex_UncapFPS_Patch.lua` | | 88 | 4 |
| `IEex_LoadTimes_Patch.lua` | | 1 | 21 |
| `IEex_Gui_State.lua` | | | 13 |
| Debug, Dev, Resource, Render_State, Sound | | 13 | |

Port status: 408 sites are in functions that iwd2r has ported. The other 20 are not:

- 14 are in `IEex_UncapFPS_Patch.lua`, all NOT-NEEDED (the MP screen and five unnamed functions).
- 2 are the projectile call sites 0x533F9E and 0x581025. They sit in `CProjectileFollowUp::Fire` 0x533F40 and `CProjectile851554::OnArrival` 0x580E10, two vtable overrides that iwd2r does not port yet and that the Ghidra export does not define (bounds read off the exe by hand). Both are NEEDED in P4, so those two functions have to be ported first.
- 4 others: `FUN_007f0c70` (the crash handler), the C runtime's `_sscanf`, `WinMain` 0x421BA9 (stage 2 startup; iwd2r's `WinMain` is platform code), and 0x6FEC1F6F, which is in GOG's `wined3d.dll` and not in the exe.

## Findings

1. **Bart's lane carries the work.** 164 of the 213 NEEDED sites, and 36 of the 39 exe functions behind P3, are in his lane. P3 in particular is almost entirely `CGameSprite`, `CDerivedStats`, `CGameEffect` and `CInfGame`. The seam form the plan asks for should be agreed with him before P3 starts.
2. **iwd2r has the hole that IEex patches in `CSearchBitmap::GetLOSCost`.** `IEex_Projectile_Patch.lua:162` (hook at 0x547A09) returns early when a projectile passes -1 as x or y, because the exe then indexes out of bounds: it computes `y * cx + x` (0x547A14-0x547A17) and compares it with `cx * cy` using a signed `jl` (0x547A22-0x547A24), so a negative index passes. iwd2r's `src/CSearchBitmap.cpp:101-107` checks only `nIndex < cx * cy`, so a negative coordinate gives a negative index into `m_pDynamicCost`. That is an out-of-bounds read, which rule 2 says iwd2r must not copy. It is not in Bart's lane. Reported here, not fixed (P0 does not touch `src/`).
3. **Inferred IWD2R-FEATURE verdicts need a check.** Widescreen is documented in the README (any `Resolution`, the centred UI, the world view above the bottom panels). Load times (21 sites) and scrolling or auto-scroll (17 sites, dialog auto-scroll included) are filed as IWD2R-FEATURE because the P0 brief lists them as native, but the README describes no native change to either. If iwd2r keeps the original's progress-bar redraws and its scrolling, those sites become NEEDED in P5 (13 of the 21 load-time sites are in Bart's lane: `CInfGame` and the `CGameSprite` constructor).
4. **The optional rules modules are code pokes.** `EX_XPCAP.lua` (level and XP cap) and the three modules from "Custom DLL Fixes & Changes" (no favoured class, no level adjustment, skill points saved) poke constants in `CRuleTables`, `CGameSprite` and `CScreenCharacter`. The WeiDU installer decides which run (`IEex_INI.lua`). In iwd2r each becomes a rules switch read from the install, not a seam.
5. **The two-thread workarounds are NOT-NEEDED only if iwd2r does not keep the exe's threading.** The spellbook popup-stack lock (4 sites) and the chargen animation-preview fix are marked NOT-NEEDED (inferred) because they exist only for IEex's uncapped frame rate and its second Lua thread. If iwd2r runs the async Lua state on a second thread as IEex does, look at them again in P2.
