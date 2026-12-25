---
address: 0x4BEFE0
name: CGameEffectMentalSpeed::ApplyEffect
kind: trace
trace_source: emu c4befe0 orig:0 ours:0 at:0000000 sets=0 equal=0
ghidra_version: 12.1.4
---

# 0x4BEFE0 CGameEffectMentalSpeed::ApplyEffect

## Decompiled (Ghidra)

```c
undefined4 CGameEffectMentalSpeed::ApplyEffect(int param_1)

{
  int in_ECX;
  
  *(short *)(param_1 + 0x9e4) = (short)*(char *)(in_ECX + 0x18);
  return 1;
}
```

## Callers

- 0x84942C (not in a function)

## Callees

None.

## Notes

fix(effects): casting speed and level penalties stay negative (0x4BEFE0, 0x4BF000, 0x4BF020)

The exe sign-extends the byte (movsx ax,[ecx+18h]); ours made -1 into 255.
