# The IWD2EE build option

IWD2EE support is a compile-time patch. Vanilla stays vanilla: the CMake option `IWD2R_IWD2EE` is OFF by default, and a default build compiles none of the IWD2EE code and behaves exactly as without it. The plan and its phases are in the README's IWD2EE section; the IWD2EE Lua is in [mod/iwd2ee/](../mod/iwd2ee/README.md); the grant is in [THIRD_PARTY.md](THIRD_PARTY.md#iwd2ee-and-ieex).

## Building with it

```
cmake --preset linux-gcc-iwd2ee
cmake --build --preset linux-gcc-iwd2ee
ctest --preset linux-gcc-iwd2ee
```

The `linux-gcc-iwd2ee` presets are `linux-gcc` with `-DIWD2R_IWD2EE=ON` and their own build folder, `build/linux-gcc-iwd2ee`, so both builds can stand side by side. Any other preset takes the option on the command line, for example `cmake --preset windows-msvc-x86 -DIWD2R_IWD2EE=ON` (then that preset's folder holds an IWD2EE build until it is configured again with `OFF`).

With the option ON, CMake defines the preprocessor symbol `IWD2R_IWD2EE` for every target (the engine, the tests, the oracle runner), so they all see the same declarations. IWD2EE code sits between `#ifdef IWD2R_IWD2EE` and `#endif`, with no `#else`: a default build compiles exactly what it compiled before.

## What it does today (P1: IWD2EE saves load)

- **Opcodes 500, 501 and 502.** IWD2EE adds three effect opcodes, which IEex hooks into `CGameEffect::DecodeEffect`'s default case (exe `0x48C882`, `mod/iwd2ee/ieex_override/IEex_Opcode_Patch.lua`): 500 InvokeLua, 501 ModifyData, 502 ScreenEffects. Without the option, a save, creature or item that carries one stops at the engine's "Unknown effect id" assertion, as the original exe does. With it, they decode into `CGameEffectInvokeLua`, `CGameEffectModifyData` and `CGameEffectScreenEffects` (`src/CGameEffect.h`), which are inert: `ApplyEffect` does nothing and returns what IEex's `ApplyEffect` returns. For 500 and 502 that is TRUE (`mov eax, 1` on both IEex's normal path and its `IEex_Debug_DisableOpcodes` path). For 501 it is FALSE: `IEex_Opcode_Patch.lua` gives ModifyData only `OnAddSpecific` and `OnRemove`, so `IEex_WriteOpcode` (`IEex_Common_State.lua`) leaves its `ApplyEffect` slot (vtable `+0x8`) at the exe's `0x799E20` (`xor eax, eax; ret 4`). `CGameEffect::ResolveEffect` returns that result, and `CGameEffectList::HandleList` (`0x4C0FA0`, `src/CGameEffectList.cpp`) stops resolving the list's later effects for that pass once one returns FALSE (it still removes finished ones and reports the FALSE to its caller), so an active 501 cuts the pass short in iwd2r exactly as it does under IEex. They are built the way IEex builds them (the `CGameEffect` constructor, `Copy` through `CopyFromBase`), so a save's effect record comes back from the save it was loaded from. The first one decoded in a run prints `iwd2r: IWD2EE content detected, rules not active` on stderr.
- Nothing else. IWD2EE's rules (its Lua) do not run: the game plays by the original rules on IWD2EE's data.

### What a load and a save keep

Every field of an effect record that the engine keeps for any effect comes back unchanged. Two things do not, for every opcode, in the original exe as in iwd2r:

- The last 0x3C bytes of the 0x108-byte record (`CGameEffectBase::m_pad`). `CopyFromBase` (`0x48C670`) copies a saved record only up to `m_secondaryType`. IEex keeps a random effect ID in the first of those dwords; it does not survive a load in either engine.
- The `SetLocalVariable` (187) records. The engine writes a creature's local variables as fresh 187 records on every save; IEex stamps `m_effectAmount4/5` (the source's constant ID, the game tick) on every effect it sees added, which iwd2r does not do with the rules not active.

## Testing with real IWD2EE saves

`tools/iwd2ee_saves.py` loads every save of an IWD2EE install in the ON build, headless, saves it again and compares the effect lists; its docstring explains the run and the table. A save passes the IWD2EE-record check only when every original 500/501/502 record comes back unchanged (or expired); an original creature that carries one and is missing from the re-save fails it. It never writes the install: each save runs on a private data view under `~/.cache/iwd2r-iwd2ee-scratch`.

```
python3 -I tools/iwd2ee_saves.py --game /path/to/an/IWD2EE/install
```

`tests/test_iwd2ee_effects.cpp` is the unit test of the inert round trip (catch2, `[iwd2ee]`); it is built only with the option, and needs `IWD2_DATA` (a vanilla install is enough).

## Evidence and structural parity

The IWD2EE code has no counterpart in the original exe. `tools/check_evidence.py` and the structural parity audit (`tools/parity/run.py`, which uses the same list of touched functions) compare a function by its default-build text: a change made only of `#ifdef IWD2R_IWD2EE` ... `#endif` blocks does not touch the function (`check_evidence.without_iwd2ee`). A block with an `#else` or `#elif`, or with another conditional nested inside, still counts: part of it may be compiled in the default build. The new IWD2EE functions carry no `// 0xADDR` marker, so the address-based tools do not see them.
