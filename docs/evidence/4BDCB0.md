---
address: 0x4BDCB0
name: CGameEffectPauseCaster::ApplyEffect
kind: trace
trace_source: emu c4bdcb0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:61b404eec074f485db286a7f7fb7b6d9a1d14faf1c9a1b1d3301059a94932397 at:e61dea94796f sets=3 equal=3
ghidra_version: 12.1.4
---

# 0x4BDCB0 CGameEffectPauseCaster::ApplyEffect

## Decompiled (Ghidra)

```c
void CGameEffectPauseCaster::ApplyEffect(int param_1)

{
  *(undefined4 *)(param_1 + 0x9ce) = 1;
  return;
}
```

## Callers

- 0x84979C (not in a function)

## Callees

None.

## Notes

## Emulation

- `draw-0`: EQUAL
- `draw-1`: EQUAL
- `draw-2`: EQUAL

Case module: tools/emu/cases/c4bdcb0.py

