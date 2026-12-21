---
address: 0x4ECAB0
name: CtrlAltDelete_AddGold
kind: trace
trace_source: emu c4ecab0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:07f6d73bd6a2d2caddc36e0bfa806e8af1ca32a06cdc923edd643e815f629033 at:0447c86add5a sets=4 equal=4
ghidra_version: 12.1.4
---

# 0x4ECAB0 CtrlAltDelete_AddGold

A debug console "CtrlAltDelete:" cheat-command handler, free function
consuming one DWORD by value (`ret 4`), 25 bytes (0x4ECAB0-0x4ECAC8).
Ported in commit (see report).

## Body

Loads the argument from [esp+4], takes the world screen from
g_pBaldurChitin+0x1C88 (spelled `GetScreenWorld()` in the port), pushes
the argument and calls `CScreenWorld::AddGold` (0x6907E0); `ret 4`
then pops the handler's own argument. The port:

```cpp
g_pBaldurChitin->GetScreenWorld()->AddGold(dwGold);
```

Same shape as CtrlAltDelete_SetCurrentXP (0x4EC370) with the gold
callee.

## ecx / calling convention

ecx is never read. `ret 4` pops the DWORD argument; the callee
(0x6907E0) pops its own. Free function.

## Callers

Not in tree: the console dispatcher 0x5838A0 (deliberately unported;
docs/followups.md).

## Test

None: the callee reaches the party's gold, which needs a loaded game.
Verified against the listing above.

## Emulation

- `set1-zero`: EQUAL
- `set2-one`: EQUAL
- `set3-typical`: EQUAL
- `set4-max`: EQUAL

Case module: tools/emu/cases/c4ecab0.py
