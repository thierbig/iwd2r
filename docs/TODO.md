# What's left: pick one

The open work on iwd2r as a list anyone can pick from, people and coding agents alike. Each item says what it is, where to start, and how it is checked. Read [contributing.md](contributing.md) first: every change carries its proof against the original exe, and the gate (`tools/gates.sh --base first`) must pass.

**Claiming.** Comment "claiming" on the item's issue, or open an issue titled `Claim: T<number>` if it has none, before you start, so two people don't do the same work. Unclaim the same way if you stop. One item per contributor or agent at a time.

**Reserved lanes.** Some areas belong to a contributor while their issue is open; leave them alone unless that issue says otherwise:

- bartschneider: `CGameSprite*`, `CGameEffect*`, `IcewindCGameEffect*`, `CPersistantEffect*`, `CScreen*`, `CUIControl*`, `CInfButtonArray*`/`CButtonArray_*`, `CRuleTables`, `CDerivedStats`, `CInfGame`, `CAIObjectType`, `CItem`, `CStore`, `CTimerWorld`, the multiplayer screen (0x640000-0x652E50), the animation types ([#337](https://github.com/thierbig/iwd2r/issues/337)) and world objects and sound ([#338](https://github.com/thierbig/iwd2r/issues/338)).
- The maintainer's automated lane is working through the rest; check the latest landings on `main` before picking a class.

Status as of 2026-12-20: 87.4% of functions recovered, 22.4% verified against the original ([Recovery status](../README.md#recovery-status)).

## Engine: verification (project 3, the bulk of the work)

- **T1. Upgrade readings to running cases.** 5,790 recovered functions rest on a reading of the disassembly only (`kind: read-only` in `docs/evidence/`). Pick a class outside the reserved lanes, write an emulator or oracle case per function, flip the evidence, and fix what the case shows. List them with `grep -l "^kind: read-only" docs/evidence/*.md`. About 1 function in 8 turns out wrong, so this is where most bugs are found.
- **T2. Message layer.** Four areas, [#340](https://github.com/thierbig/iwd2r/issues/340)-[#343](https://github.com/thierbig/iwd2r/issues/343) (getters and constructors, the two codec halves, the Run bodies). They were offered to Deoroot, who declined; they are open. Comment on the issue to take a part.
- **T3. New scenarios.** 42 recorded scenarios replay identically today, all early-game. Record new ones in the original and replay them in ours: later chapters, more spells and creatures, dialogs with branches, traps, resting, chapter transitions. See [verification.md](verification.md).

## Engine: recovery and bugs

- **T4. The last unrecovered functions.** 1,118 functions are not recovered yet, mostly compiler-generated code and multiplayer. There is no published list yet: open an issue asking for an area and the maintainer generates one from the recovery-status pass.
- **T5. Base-engine gaps.** The night light map `m_pbmLumNight` is never allocated, and `CVidBitmap`'s 24→16-bit and tinted 24-bit blits are stubs ([hd-plan.md](hd-plan.md#1-the-one-rule-vanilla-first)). Recover them from the exe like any other function.
- **T6. Known divergences.** [followups.md](followups.md) lists engine differences found but not fixed yet: popup-background dimming, the requester's +/- buttons, post-death RNG drift in `chr_druid_cast`, and others. Each needs a reproduction and a fix with its case.
- **T7. Door-test crash under load.** Engine tests 217 and 219 crash with SIGSEGV now and then when the suite runs in parallel. Find the race and fix it.
- **T8. Hang after a kill.** A player reported a freeze right after killing a goblin in the opening area. It has not been reproduced on Linux yet; a scripted repro is the first step.

## Save compatibility (proposed)

- **T9. Saves load both ways.** Original saves in iwd2r and iwd2r saves in the original, over a corpus of saves from every chapter, with a field-by-field file diff and a crossload check in the gate. `oracle.py replay crossload` already does one save. Includes a reported crash loading an old save.

## IWD2EE (optional build, project 5)

- **T10. IWD2EE save loading.** The inert opcodes 500-502 behind the off-by-default CMake option, in review in [#334](https://github.com/thierbig/iwd2r/pull/334). Next comes the Lua runtime. See the README's [IWD2EE](../README.md#iwd2ee) section for the plan and its rules: nothing of IWD2EE is hosted here.

## HD (project 6; engine work starts after project 3)

The engine side follows [hd-plan.md](hd-plan.md) and its "vanilla first" rule: no HD engine feature lands before the base engine is verified. The art is made now, in the separate [iwd2r-hd-pack](https://github.com/thierbig/iwd2r-hd-pack) repository. Players never upscale anything themselves: everything ships in the pack.

- **T11. Sprite pilot.** Can upscaled creature animations hold up next to HD tiles? [hd-pack#6](https://github.com/thierbig/iwd2r-hd-pack/issues/6).
- **T12. Chapter screens.** Bring in smeagolheart's 16:9 chapter art ([hd-pack#3](https://github.com/thierbig/iwd2r-hd-pack/issues/3)) in the pack format once it exists.
- **T13. Pack pipeline.** Portraits (IWD:EE sources, credited to Beamdog), area tiles, UI and movies, each judged under the pack's `pipeline/fidelity.md`.

## Releases and tooling

- **T14. Install wizard.** One setup flow: vanilla or IWD2EE (downloaded from its own page), the HD pack as an optional download, then a prebuilt iwd2r. Nothing is built or upscaled on the player's machine beyond what the installers themselves do.
- **T15. Player builds.** Prebuilt downloads for Linux, Windows and macOS, so nobody has to compile to play.
- **T16. Gate fairness.** Every run of `tools/gates.sh` takes one shared lock, and the lock does not serve waiters in order, so landings can wait hours behind long worker runs. A landing-priority mechanism in `tools/gates.sh` would fix it.

## Compatibility and robustness

- **T17. Mods.** Mods that patch `iwd2.exe` at fixed addresses (exe-level widescreen and fix patches) cannot work on iwd2r; mods that only change data files through WeiDU should. Nobody has checked which popular IWD2 mods do: make a list of the common ones, install each on a copy of the game, run it in iwd2r, and record what works. For exe patches people rely on, decide case by case whether iwd2r should offer the same behaviour as an option. A modded install today stops at "Unknown effect id" for effects the vanilla engine does not know.
- **T18. Localization.** Everything is checked against the English GOG v2.01. Players with other-language copies (French, German, Spanish and others) have their own `dialog.tlk` and possibly a different exe. Check whether each release's exe matches the English one; run iwd2r on each language's data (start screen, character creation, a dialog, a save); and fix text handling where it breaks (code-page upper-casing is already a known gap in followups.md). Double-byte languages remain out of scope for now.
- **T19. Long sessions and performance.** Every test runs for minutes. Run iwd2r for hours (an unattended scripted loop, or a long manual session) and watch memory, frame time and the AI thread: leaks, slowdowns and stalls that only show up late. Record numbers next to the original's on the same machine. The engine pins itself to one core like the original; measure the cost before the HD lighting adds GPU work on top.

