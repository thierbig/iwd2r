---
address: 0x4BEFC0
name: CGameEffectAuraCleansing::ApplyEffect
kind: trace
trace_source: emu c4befc0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:b1f1bb0802fdcb750eafe89c2c107c9e5e66f22b32acd2f9c5dcbc11ae3c225b at:e1334670bb3e sets=3 equal=3
ghidra_version: 12.1.4
---

# 0x4BEFC0 CGameEffectAuraCleansing::ApplyEffect

## Decompiled (Ghidra)

```c
undefined4 CGameEffectAuraCleansing::ApplyEffect(int param_1)

{
  int in_ECX;
  
  *(undefined4 *)(param_1 + 0x9e0) = *(undefined4 *)(in_ECX + 0x1c);
  return 1;
}
```

## Callers

- 0x849454 (not in a function)

## Callees

None.

## Notes

## Emulation

- `draw-0`: EQUAL
- `draw-1`: EQUAL
- `draw-2`: EQUAL

Case module: tools/emu/cases/c4befc0.py
