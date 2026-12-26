---
address: 0x4BEFC0
name: CGameEffectAuraCleansing::ApplyEffect
kind: trace
trace_source: emu c4befc0 orig:0 ours:0 at:0000000 sets=0 equal=0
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
