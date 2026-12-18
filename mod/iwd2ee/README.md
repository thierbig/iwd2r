# IWD2EE's IEex Lua in iwd2r

This directory holds the Lua of [Icewind Dale II: Enhanced Edition](https://github.com/RedChimera/IWD2EE) (IWD2EE), the IEex script extender and the IWD2EE rules written on top of it. iwd2r is adding IWD2EE support with a hybrid design: the rules Lua runs on an IEex-compatible layer inside iwd2r, and the UI features are rebuilt natively (see `docs/ieex/site-triage.md` for which engine patch sites each needs).

It is data. Nothing here is compiled, and the CMake build does not read it.

## Source

- Repository: RedChimera/IWD2EE, commit `60de54611b249d3bcca3f6522ef9db5e7ec27339` (2026-08-19, "Merge pull request #165"). The IWD2EE team has said this is the final release; iwd2r targets it and nothing later.
- Path there: `iwd2ee/ieex_override/`. The files keep their names and that directory name here.
- Copied byte for byte from the commit's blobs. `MANIFEST.tsv` lists each file's SHA-256, size and source path at import, and the authors of its lines (`git blame -w` at that commit, as `handle:lines`). `.gitattributes` turns off line-ending conversion so the hashes stay valid.

**From the import commit on, these files are iwd2r source.** They may be edited like any other file in the repository. `MANIFEST.tsv` is not updated when they are: it records the originals, so `git diff <import commit> -- mod/iwd2ee` and a hash check against the manifest show every change made in iwd2r.

## Permission

IWD2EE carries no licence file. On 2026-12-17 Bubb (Bubb13), speaking for the whole IWD2EE project, wrote to the iwd2r maintainer on Discord:

> I hereby give you the right to use all files and assets from our iwd2ee project and its subprojects

The screenshot is kept by the maintainer. The grant, the ownership confirmations and the one exclusion (altered vanilla game files) are recorded in `docs/THIRD_PARTY.md`.

## What is here and what is not

43 of the 47 Lua files in `ieex_override/` at that commit, 2,234,385 bytes:

- the IEex core (`IEex_Common_*`, `IEex_Mac.lua`, `IEex_Core_*`, `IEex_Bridge.lua`, `IEex_Async.lua`, `M__IEex.lua`, ...);
- the IWD2EE state and patch files (`IEex_IWD2_*`, `IEex_Creature_*`, `IEex_Opcode_*`, `IEex_Projectile_*`, `IEex_Action_*`, `IEex_Gui_*`, `IEex_Key_*`, ...);
- the three files the WeiDU installer rewrites per install (`IEex_INI.lua`, `IEex_WEIDU.LUA`, `IEex_TRA.LUA`), as shipped, before any installer edits;
- `EX_XPCAP.lua`, the optional level-cap module.

Left out on purpose:

| File | Why |
|---|---|
| `EX_FAVCL.LUA`, `EX_LVADJ.LUA`, `EX_SKLPT.LUA` | Each begins `--Taken from "Custom DLL Fixes & Changes v1.5.0 by MindChild"`: MindChild is not among IWD2EE's credited authors, so the team's grant may not reach the byte patches in them. Left out until that is settled. They are also raw code pokes that a source port has to re-express anyway (`docs/ieex/site-triage.tsv` lists their addresses) |
| `IEex_Trace.lua` | A 3.17 MB generated debug tracer (11,262 hooks), loaded only from `IEex_Debug_Patch.lua:33`. Not part of what the game runs |

Nothing else of IWD2EE is copied: no binaries (`IEex.dll`, `IEexHelper*.dll`, `lua51.dll`, the loader), no game resources (the `.2DA`, `.BAM`, `.MOS`, `.BCS` files beside the Lua in `ieex_override/`, or anything else in the repository), no WeiDU scripts, no translations or art. The grant covers the team's art, translations and WeiDU work (ownership of the 1 Pixel Productions art, the translations and the WeiDU functions confirmed by Bubb for the team, 2026-12-17); they are outside this first step. Altered vanilla game files are never redistributed: the player's own copy supplies them.

## Credits

IWD2EE's readme (`iwd2ee/IWD2EE_ReadMe.txt`, "Credits") gives the Lua to two people:

- **Bubb** (GitHub Bubb13) "created most of the base functions and new opcodes that open new possibilities for modding", and the quality-of-life features (quickloot, faster loading times, built-in widescreen). That is the IEex core and the patch files.
- **OlvynChuru** created "the Lua functions that are called by the new opcodes": the rules in `IEex_IWD2_State.lua` and the other `*_State.lua` files, and the install-time tables.

The git history agrees: every one of these files was committed by Bubb13 or OlvynChuru and no one else. By lines at the import commit (`MANIFEST.tsv` has the per-file split):

| Author | Files with lines by them | Notable |
|---|---|---|
| Bubb13 | 40 | all 17 `*_Patch.lua`, `IEex_Mac.lua`, `IEex_Common_*`, `IEex_Core_State.lua` (996 of 1,050 lines), `IEex_Gui_State.lua` (4,290 of 5,751), `IEex_UncapFPS*`, `IEex_Bridge.lua`, `IEex_Async.lua` |
| OlvynChuru | 18 | `IEex_IWD2_State.lua` (33,915 of 34,911 lines), `IEex_Opcode_State.lua`, `IEex_Projectile_State.lua`, `IEex_Creature_State.lua`, `IEex_Key_State.lua` (1,544 of 2,192), `IEex_WEIDU.LUA`, `IEex_TRA.LUA`, `IEex_INI.lua`, `EX_XPCAP.lua` |

The IWD2EE project as a whole, as its readme credits it: Chris Dix (@semiticgoddess) started the project and did the first half of its components and most of the writing; OlvynChuru the second half of the components, the new items, spells and feats, and the encounter and AI changes; Bubb the base functions, new opcodes and quality-of-life features; mrfearless the IEex loader. `IEex_Common_Patch.lua:37` thanks mrfearless for the loader's address list, which the Lua reads (`IEex_AddressList`); no loader code is in these files.

## Open points

- `EX_XPCAP.lua` (11 lines, OlvynChuru) has no attribution line. Its three siblings say they come from MindChild's fixes; this one patches the level and XP caps the same way. Kept here as the team's file; if it turns out to be MindChild's too, remove it like the others.
