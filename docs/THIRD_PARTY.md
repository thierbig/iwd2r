# Third-party code

The GPU presenter's upscaling filters are ports of two MIT-licensed shaders. Only the parts the fragment passes need were ported; the SDKs are not vendored.

| Our files | Ported from | Copyright |
|---|---|---|
| `platform/shaders/fsr_easu.frag`, `platform/shaders/fsr_rcas.frag` | AMD FidelityFX Super Resolution 1.0, `ffx_fsr1.h` (v1.20210629) and the approximations it uses from `ffx_a.h`, [GPUOpen-Effects/FidelityFX-FSR](https://github.com/GPUOpen-Effects/FidelityFX-FSR) | Copyright (c) 2021 Advanced Micro Devices, Inc. All rights reserved. |
| `platform/shaders/nis.frag`, `platform/present_nis.cpp` | NVIDIA Image Scaling SDK v1.0.3, `NIS_Scaler.h` (NVScaler) and `NIS_Config.h` (`NVScalerUpdateConfig`, `coef_scale`, `coef_usm`), [NVIDIAGameWorks/NVIDIAImageScaling](https://github.com/NVIDIAGameWorks/NVIDIAImageScaling) | Copyright (c) 2022 NVIDIA CORPORATION & AFFILIATES. All rights reserved. |

Both are distributed under the MIT License:

```
The MIT License (MIT)

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in
all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
THE SOFTWARE.
```

Changes from the originals:

- FSR: EASU's four `textureGather` reads are twelve `texelFetch` reads clamped to the presenter region's frame rectangle. RCAS reads EASU's output clamped to the region's pixels. Its two limiter divisions are kept off zero and a select stands in for the hardware `max` that the original relies on to drop the NaN they make where a ring channel is all 0 or all 1, so the lobe is the original's. The one arithmetic difference: the resolve uses an exact reciprocal instead of `APrxMedRcpF1` (which is 0.3% low at lobe 0), so that sharpness 0 leaves EASU's pixels unchanged. The optional denoise and alpha paths are left out.
- NIS: the compute shader's groupshared luma tile and edge map are computed per output pixel in a fragment shader, with the same arithmetic. Only the SDR, 32-bit, non-viewport, non-NV12 path is ported. The coefficient tables are pushed as a uniform block instead of read from textures.

## Scalable text

`Program Options/Text Renderer=scalable` (platform/text_*.cpp) rasterizes TrueType faces with stb_truetype and embeds four SIL Open Font License faces in the executable.

| Our files | From | Licence |
|---|---|---|
| `third_party/stb/stb_truetype.h` | stb_truetype v1.26, [nothings/stb](https://github.com/nothings/stb) at commit 6e9f34d5429cf16790ec43c9bac3f1ee4ad1f760 (SHA-256 ecd30b05e0dd4fea3a13c26810dd9e1992dc379049482c393d5a19e6b5090aab), unmodified | Public domain (Unlicense), or MIT, at the user's choice; the text is at the end of the file |
| `third_party/stb/stb_image.h` | stb_image v2.34, [nothings/stb](https://github.com/nothings/stb), last changed in commit 1da9ade1e66195252114f5da497f244704a6c58d (SHA-256 dfc2aadda6295f67f677587773f25e5bf8c8ad427ed0db7c518525c91e72e020), unmodified; reads the pictures of our start screen | Public domain (Unlicense), or MIT, at the user's choice; the text is at the end of the file |
| `third_party/fonts/CrimsonPro-Bold.ttf` | Crimson Pro Bold, [Fonthausen/CrimsonPro](https://github.com/Fonthausen/CrimsonPro) `fonts/ttf/` at commit 475ca6a0469ba2bd9c2a3bbf038957099392c04d, unmodified | SIL OFL 1.1, `third_party/fonts/OFL-CrimsonPro.txt`; Copyright 2018 The Crimson Pro Project Authors |
| `third_party/fonts/Marcellus-Regular.ttf` | Marcellus, [google/fonts](https://github.com/google/fonts) `ofl/marcellus/`, unmodified | SIL OFL 1.1, `third_party/fonts/OFL-Marcellus.txt`; Copyright (c) 2012, Brian J. Bonislawsky DBA Astigmatic (AOETI), Reserved Font Name "Marcellus" |
| `third_party/fonts/MarcellusSC-Regular.ttf` | Marcellus SC, [google/fonts](https://github.com/google/fonts) `ofl/marcellussc/`, unmodified | SIL OFL 1.1, `third_party/fonts/OFL-MarcellusSC.txt`; Copyright (c) 2012, Brian J. Bonislawsky DBA Astigmatic (AOETI), Reserved Font Name "Marcellus" |
| `third_party/fonts/UncialAntiqua-Regular.ttf` | Uncial Antiqua, [google/fonts](https://github.com/google/fonts) `ofl/uncialantiqua/`, unmodified | SIL OFL 1.1, `third_party/fonts/OFL-UncialAntiqua.txt`; Copyright (c) 2011 by Brian J. Bonislawsky DBA Astigmatic (AOETI), Reserved Font Name "Uncial Antiqua" |

The fonts are embedded unmodified under their original names (the OFL allows bundling them with software; the licence files travel with them in the source tree). SHA-256: CrimsonPro-Bold.ttf d8fc7d47b2b8681e7513e365764808b986999e1a78928cc58d04f237d8b8f798, Marcellus-Regular.ttf 1cf0cd10b17d35e852729962cc1ffaffed94514895972458345e2df34abb2f81, MarcellusSC-Regular.ttf 03044ab65228b0554c9a5c1e63df29d4e58a71857e212801aaf768dfd106bdf0, UncialAntiqua-Regular.ttf 33a5128b59d1c95d4f3788164f4ab3a1196f0a982263cb2cd278c47418366766.

## Movies

`Program Options/HD Pack` (platform/movie.cpp) decodes the HD pack's movies with pl_mpeg.

| Our files | From | Licence |
|---|---|---|
| `third_party/pl_mpeg/pl_mpeg.h` | pl_mpeg, [phoboslab/pl_mpeg](https://github.com/phoboslab/pl_mpeg) at commit c871f2be022ece7ef4f64230b4fb8e1fb9eb6023 (SHA-256 3a8cb30c83c2a1147719c30fe0c8b93da2987aa43140077c575b39aaa75fc2c9), unmodified | MIT; Copyright (c) 2019 Dominic Szablewski; the notice is at the top of the file |

The original game's own movies (Bink 1, revision `i`) are decoded by our code (platform/bink_*.h, .cpp), written from descriptions of the format: MultimediaWiki's [Bink Container](https://wiki.multimedia.cx/index.php/Bink_Container), [Bink Video](https://wiki.multimedia.cx/index.php/Bink_Video) and [Bink Audio](https://wiki.multimedia.cx/index.php/Bink_Audio), and Konstantin Shishkov's [articles](https://codecs.multimedia.cx/category/game-video/bink/). No code is taken from another decoder. The format's constant tables (platform/bink_tables.h: code lengths, scan orders, coefficient weights) were read as numbers from the data of the game's own `binkw32.dll`, which iwd2r neither ships nor loads. Details those descriptions leave out were filled in from general knowledge of the format and confirmed by comparing our output with FFmpeg's.

## GOG's installer on a Mac

The Mac download has [innoextract](https://constexpr.org/innoextract/) 1.9 (Copyright Daniel Scharrer, zlib licence) as a program of its own, with Boost (Boost Software License) and liblzma (0BSD) linked into it. `tools/innoextract.sh` builds it from their releases, with three of innoextract's own later fixes; nothing of it is in the tree. Its licence and theirs lie in `licences/innoextract-LICENSE.txt` of the download.

## The launcher's window

The launcher (`launcher/`, built only with `-DIWD2R_LAUNCHER=ON`) draws its window with Dear ImGui. The game itself doesn't use it.

| Our files | From | Licence |
|---|---|---|
| `third_party/imgui/` | Dear ImGui, [ocornut/imgui](https://github.com/ocornut/imgui) release v1.93.1 (commit 1ddd7ee13d12cf2663ca175141e38398fab39711): the core files and the `sdl3` and `sdlrenderer3` backends, unmodified; the demo window and the other backends are left out | MIT; Copyright (c) 2014-2026 Omar Cornut; the text is in `third_party/imgui/LICENSE.txt` |

It uses the same typefaces as the scalable text above.

The game plays Ogg Vorbis sounds (`platform/vorbis.cpp`) with stb_vorbis. Installers of mods turn their Ogg sounds into WAV with a small program of their own, which only runs on Windows. Elsewhere the launcher does it (`launcher/core/oggdec.cpp`) with it too. It comes with miniaudio (`extras/stb_vorbis.c` of release 0.11.25, fetched by CMake), unmodified: public domain (Unlicense), or MIT, at the user's choice; Copyright (c) 2017 Sean Barrett.

It verifies the signature (Ed25519) of our releases with Monocypher. The game itself doesn't use it.

| Our files | From | Licence |
|---|---|---|
| `third_party/monocypher/` | Monocypher 4.0.2, [monocypher.org](https://monocypher.org/) (`monocypher-4.0.2.tar.gz`, SHA-512 bf275d4c53ff94af6cdc723a4e002e9f080f4d1436c86c76bb37870b34807f1d7b32331d8ff8a1aeb369e946f3769021e03e63efac25b82efc5abf54dc084714; the same files as tag 4.0.2 of [LoupVaillant/Monocypher](https://github.com/LoupVaillant/Monocypher)): `monocypher` and the optional `monocypher-ed25519`, unmodified | BSD-2-Clause or CC0-1.0; Copyright (c) 2017-2023 Loup Vaillant, (c) 2017-2019 Michael Savage, (c) 2017-2023 Fabio Scotoni; the text is in `third_party/monocypher/LICENCE.md` |

## Recovered engine code from the WSO fork

Engine functions recovered by the parallel effort at [WillScarlettOhara/iwd2-re](https://github.com/WillScarlettOhara/iwd2-re) (the WSO fork) are imported behind the evidence gate, per function or as whole files where we lack the file; [docs/wso/README.md](wso/README.md) describes the project and the import rules. Each import commit marks the functions it brings with the trailer:

```
Imported-From: WillScarlettOhara/iwd2-re@<40-char sha> (MIT per author, 2026-10-17)
```

| Our files | Ported from | Copyright |
|---|---|---|
| Functions carrying the `Imported-From` trailer | [WillScarlettOhara/iwd2-re](https://github.com/WillScarlettOhara/iwd2-re), recovered engine functions | Copyright the fork's author (WillScarlettOhara). MIT, as granted to thierbig on 2026-10-17; the link to his LICENSE goes here when it is published. |

The additions are MIT, under the standard MIT text quoted at the top of this file. Nothing from the fork's IWD2EE branch — game-data overrides, compiled binaries — is vendored; the renderer artifacts are fetched by pinned hash outside the repository (docs/wso/README.md).

## Recovered engine code and layout fixes from the Deoroot fork

[Deoroot/iwd2-re](https://github.com/Deoroot/iwd2-re) is a fork of the same base. Its work is read through a read-only remote and taken only after the exe confirms the body or the layout ([maintaining.md](maintaining.md)). Each import commit carries the trailer:

```
Imported-From: Deoroot/iwd2-re@<40-char sha>
```

What came in:

- **Recovered functions (2026-12-17).** 53 commits bring projectile `Fire`/`AIUpdate`/`OnArrival` bodies, `CResBIO`, `CVisualEffect::Render`, `CResBinary::Release`, animation and door ports, `CMessage` ctors and marshal paths, and folded accessors. Each one has an emu case or an evidence page.
- **Layout fixes.** These come from Deoroot's 2026-11-22 commits. Eight commits (2026-12-17) bring pack(2) and the sizeof pins for CVisibilityMap, CInfinity, CMessageSpriteUpdate (its phantom `field_38..4E` are dropped), CMessageSetPath, CMessageContainerItems, CMessageChangeStat and CMessage103, plus the container name at +0x86C. CNetwork and CNetworkWindow were already pack(2) here (2026-12-04, our own exe check). Three more commits (2026-12-18) import the per-member static_asserts we lacked, for CNetworkWindow, CNetwork and CGameContainer. Our PDB offsets equal Deoroot's for every member they pin, so there are no layout disagreements.

`git log --grep='Imported-From: Deoroot/iwd2-re@'` lists 64 commits: 61 before 2026-12-18 and the 3 assert imports. They cite 20 distinct Deoroot commits (18 before 2026-12-18).

Permission: Deoroot approved the import on [thierbig/iwd2r#315](https://github.com/thierbig/iwd2r/issues/315) (comment 7841150113, 2026-12-18): "Yes, please import the layout fixes with the Imported-From trailer."

| Our files | Ported from | Copyright |
|---|---|---|
| Functions and layout pins carrying the `Imported-From: Deoroot/iwd2-re@` trailer | [Deoroot/iwd2-re](https://github.com/Deoroot/iwd2-re) | Copyright the fork's author (Deoroot). The fork is under the base's Sustainable Use License 1.0. Its `LICENSE.md` is byte-identical to the base repository's, and this repository is under the same license. |

## Differential Frida tracing

The differential-tracing toolchain (docs/frida-tracing.md) is adopted from the same fork, at commit e8dd16a750966af53f24daaf49dcb4fb13594c13, under the same MIT grant.

| Our files | Ported from | Copyright |
|---|---|---|
| `tools/frida/hooks.py` | `scripts/frida_hooks.py` (the readers, argument expressions, prelude and render functions) | Copyright the fork's author (WillScarlettOhara). MIT, as granted to thierbig on 2026-10-17 |
| `tools/frida/orig.py` | `scripts/frida_orig.py` (Trace/verdict shape, hook wiring) with the exception guard from his `scripts/frida_crash_guard.py` | as above |
| `tools/frida/trace_diff.py` | `scripts/frida_trace_diff.py` (CLI and comparison machinery) | as above |
| `tools/frida/probe.py` | `scripts/frida_probe.py` (the two-runtime shape), rewritten for our sandbox pipeline | as above |
| `docs/frida-tracing.md` | his `docs/frida-trace-comparison.md` and `docs/frida-differential-tracing.md` (the method and the gotchas), rewritten for our paths | as above |

Dropped on purpose: the fork's in-target load driver (cursor calibration, movie skip, the click driver — the house pipeline drives scenarios), and his PROCESS-EXITED verdict (tools/frida/orig.py explains why). Our additions: `rva` hook sites for our rebuild-moving build, the sandbox staging in probe.py, the in-memory compare wrappers.

## Structural parity gates

The structural-parity gate itself — tools/parity/run.py (the changed-functions table, verdicts and exports plumbing), tools/parity/setup.sh, requirements.txt and tools/ghidra/ExportCallGraph.java — is ours. Its checks are adopted from the same fork, at commit e8dd16a750966af53f24daaf49dcb4fb13594c13, under the same MIT grant; each file's docstring names its deviations (the fork's Ghidra-bridge and VM dependencies are rehosted on this repo's exports and oracle exe).

| Our files | Ported from | Copyright |
|---|---|---|
| `tools/parity/asm_verify.py` | `scripts/reagent_asm_verify.py` (the body/callee diffing) | Copyright the fork's author (WillScarlettOhara). MIT, as granted to thierbig on 2026-10-17 |
| `tools/parity/address_markers.py` | `scripts/lint_address_markers.py` (the marker checks; the TSV export reader is ours) | as above |
| `tools/parity/re_lint.py` | `scripts/re_lint.py` (rules and CLI; the per-function entry is ours) | as above |
| `tools/parity/lint_extend_cells.py` | `scripts/lint_extend_cells.py` | as above |
| `tools/parity/lint_infinite_loop.py` | `scripts/lint_infinite_loop.py` | as above |
| `tools/parity/lint_pragma_pack_balance.py` | `scripts/lint_pragma_pack_balance.py` | as above |
| `tools/parity/lint_stuck_loop_index.py` | `scripts/lint_stuck_loop_index.py` | as above |
| `tools/parity/lint_twin_symmetry.py` | `scripts/lint_twin_symmetry.py` | as above |
| `tools/parity/lint_uninit_member.py` | `scripts/lint_uninit_member.py` | as above |
| `tools/parity/vtable_audit.py` | `scripts/vtable_audit.py` (the vtable location and slot-diff audit) | as above |
| `tools/parity/ctor_vtable_check.py` | `scripts/ctor_vtable_check.py` | as above |
| `tools/parity/struct_layout_audit.py` | `scripts/struct_layout_audit.py` (the `/* 0xNNN */` layout audit) | as above |
| `tools/parity/parity_offsets.py` | `scripts/parity_offsets.py` (the thiscall member audit; his `scripts/sym.py`/`scripts/src_find.py` dependencies rehosted on direct capstone disassembly and marker scans) | as above |

## ie-pdb2linux

`third_party/ie_pdb2linux/` (`msf.py`, `tpi.py`, `model.py`) is the PDB reader of [sad0/ie-pdb2linux](https://github.com/sad0/ie-pdb2linux), vendored unchanged at `4e5c05cda5c9`. `tools/offset_table.py` uses it to read the Win32 member offsets for [docs/offsets](offsets/README.md). Copyright (c) 2026 sad0, MIT License; the full text is in `third_party/ie_pdb2linux/LICENSE`.

## IWD2EE and IEex

iwd2r is adding support for [Icewind Dale II: Enhanced Edition](https://github.com/RedChimera/IWD2EE) (IWD2EE) and its script extender, IEex. Neither repository carries a licence file. Their use in iwd2r rests on a grant: on 2026-12-17 Bubb (GitHub Bubb13), speaking for the whole IWD2EE project, gave iwd2r the right to use all files and assets of the IWD2EE project and its subprojects, IEexHelper included, on the condition that iwd2r sends its users to IWD2EE's own page ([RedChimera/IWD2EE](https://github.com/RedChimera/IWD2EE)) to download IWD2EE. iwd2r does not distribute IWD2EE itself; players install it from there. The maintainer keeps the record of the grant.

| Our files | From | Rights |
|---|---|---|
| `mod/iwd2ee/ieex_override/*.lua` (46 files; `mod/iwd2ee/MANIFEST.tsv` pins each original's SHA-256) | [RedChimera/IWD2EE](https://github.com/RedChimera/IWD2EE) `iwd2ee/ieex_override/` at commit `60de54611b249d3bcca3f6522ef9db5e7ec27339`, the final release. The IEex core and patch files are Bubb's; the rules Lua called by the new opcodes is OlvynChuru's (per-file authors in the manifest) | The IWD2EE project, under the grant above. Imported unmodified; from then on edited as iwd2r source |
| IEexHelper: nothing copied yet. Its struct layouts (`IEexHelper/engine_structs.h`) are read by `tools/ieex_layout_check.py` and cited in `docs/offsets/` | [RedChimera/IEexHelper](https://github.com/RedChimera/IEexHelper) at `9842a98b5d3f8580bddb1e6b2714cd37e35ea2e6`, by Bubb | An IWD2EE subproject, covered by the same grant. Credit Bubb13 in the file and the commit that brings any of it in |
| IEexLoader: nothing copied | [Bubb13/IEexLoader](https://github.com/Bubb13/IEexLoader) at `82b391c3eccfdbb783ab88a4ae194b8e4d896961`, the IWD2 loader | An IEex subproject, covered by the same grant as far as the work is Bubb's; iwd2r does not inject, so it needs none of it |

**Ownership confirmed.** The 1 Pixel Productions art and animations, the translations, and the WeiDU functions by kjeron and CamDawg: ownership confirmed by Bubb for the team, 2026-12-17, so the grant covers them. The portrait and menu art are the team's as well and fall under the same grant to use everything (confirmed to the owner, 2026-12-18). None of them is in iwd2r yet; the import so far is Lua only.

**Distribution.** iwd2r never hosts or bundles IWD2EE. The launcher ([launcher/README.md](../launcher/README.md)) downloads it from RedChimera's own release, shows that it comes from there and credits the team, and links to [their page](https://github.com/RedChimera/IWD2EE); players can also install it by hand from that page. The 46 Lua files above are the source iwd2r's IWD2EE build runs, kept in the repository under the grant.

**Used, not in the tree:** [WeiDU](https://github.com/WeiDUorg/weidu) 251 (GPL), IWD2EE's installer. The launcher downloads it from its own releases, names it on screen and runs it as a separate program; iwd2r doesn't ship it.

**Not covered, never redistributed:** altered vanilla game files, that is every IWD2EE resource (ITM, SPL, BCS, BAM, 2DA, CRE, ...) that carries the original game's data under one of the game's own resource names. The player's own copy of the game supplies them; any IWD2EE change to them is applied on the player's machine.

Ownership of the "Custom DLL Fixes & Changes v1.5.0 by MindChild" material, which three of the imported Lua modules carry (`EX_FAVCL.LUA`, `EX_LVADJ.LUA`, `EX_SKLPT.LUA`; their attribution lines are kept as they are): confirmed by Bubb for the team, 2026-12-18, so the grant covers it.

**Credits.** IWD2EE's readme credits the project as follows. Chris Dix (@semiticgoddess) started the IWD2EE project, brought the team together, did the first half of its components and most of the writing, including NPC dialogue. @OlvynChuru created the second half of the components, all the new items and almost all the new spells and feats, the encounter and AI changes, and the Lua functions that are called by the new opcodes. @Bubb created most of the base functions and the new opcodes, and quality-of-life features including quickloot, faster loading times and built-in widescreen. @mrfearless created the IEex loader. @kjeron created WeiDU functions used by the installer; @CamDawg revised WeiDU files to run faster; @mleduque fixed an installer command for Linux. The readme also thanks the over 300 playtesters. `mod/iwd2ee/README.md` gives the Lua's authors file by file.

## IEex runtime (IWD2R_IWD2EE, off by default)

The IEex runtime (`ieex/`, [docs/iwd2ee.md](iwd2ee.md), [docs/ieex/inventory.md](ieex/inventory.md)) embeds LuaJIT to run IWD2EE's rules, written by Bubb and OlvynChuru, on the interface of Bubb's IEex. It is built only with `-DIWD2R_IWD2EE=ON` (the `linux-gcc-iwd2ee` and `windows-msvc-x64-iwd2ee` presets), together with the vendored LuaJIT below; a default build compiles neither, and its game does not link it.

| Our files | From | Licence |
|---|---|---|
| `third_party/luajit/` (`src/`, `dynasm/`, `COPYRIGHT`, `README`, `.relver`) | LuaJIT 2.1 by Mike Pall, [LuaJIT/LuaJIT](https://github.com/LuaJIT/LuaJIT.git) branch `v2.1`, commit `b82d612fe6d4d9901e63cb9fb9d7ddd201b03180` (2026-11-28; reports itself as LuaJIT 2.1.1795877850), exported with `git archive`, unmodified; `doc/`, `etc/`, the top-level Makefile and the console build scripts (`src/*build.bat` other than `msvcbuild.bat`) left out, `CMakeLists.txt`, `msvc.cmake` and `.clang-format` ours | MIT, `third_party/luajit/COPYRIGHT`; Copyright (C) 2005-2026 Mike Pall. The same file carries the notices of the Lua 5.1/5.2 code it includes (Copyright (C) 1994-2012 Lua.org, PUC-Rio, MIT) and of the bundled dlmalloc (public domain) |
| `ieex/bridge.cpp` | A reimplementation of the bridge semantics (`IEex_Helper_*Bridge*`) of Bubb13's IEexHelper, [RedChimera/IEexHelper](https://github.com/RedChimera/IEexHelper); no code copied, the behaviour and the Lua-facing names follow it. `ieex/runtime.cpp` lists IEexHelper's exported function names. | Reuse granted by the author (Bubb13), with credit |

LuaJIT is used rather than PUC Lua because IWD2EE ships LuaJIT 2.0.5 (`lua51.dll`): its scripts are Lua 5.1 with LuaJIT's `bit` library, and LuaJIT 2.1's `math.random` gives 2.0.5's sequence for the same seed (`ieex/test_ieex.cpp` pins three seeds). `third_party/luajit/CMakeLists.txt` builds it with LuaJIT's own Makefile and `-ffp-contract=off`, which keeps that true on FMA targets such as arm64; with MSVC, `msvc.cmake` takes the steps of its `msvcbuild.bat`.

The game reads the Lua of `mod/iwd2ee/` (above), plus the three files IWD2EE's installer writes into the player's own `override` folder. The separate test program reads it from a folder the user names (`iwd2r_ieex_boot --override`, `IWD2R_IWD2EE_OVERRIDE` for the test).
