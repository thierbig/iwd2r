---
address: 0x4BDDE0
name: CGameEffectDestroySelf::ApplyEffect
kind: trace
trace_source: emu c4bdde0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:b1f1bb0802fdcb750eafe89c2c107c9e5e66f22b32acd2f9c5dcbc11ae3c225b at:e1334670bb3e sets=3 equal=3
ghidra_version: 12.1.4
---

# 0x4BDDE0 CGameEffectDestroySelf::ApplyEffect

## Decompiled (Ghidra)

```c
void CGameEffectDestroySelf::ApplyEffect(int param_1)

{
  *(undefined4 *)(param_1 + 0x5644) = 1;
  return;
}
```

## Callers

- 0x849724 (not in a function)

## Callees

None.

## Notes

## Emulation

- `draw-0`: EQUAL
- `draw-1`: EQUAL
- `draw-2`: EQUAL

Case module: tools/emu/cases/c4bdde0.py
