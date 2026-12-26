---
address: 0x4BEFE0
name: CGameEffectMentalSpeed::ApplyEffect
kind: trace
trace_source: emu c4befe0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:7d63bf657fa16309bc0b8ce56c3b3f51b594348487b02cc87786ada98f993ce3 at:af659a392f37 sets=14 equal=14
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

## Emulation

- `set-f0-perm-5`: EQUAL
- `set-f0-perm-neg20`: EQUAL
- `set-f0-perm-90`: EQUAL
- `set-f0-perm-150`: EQUAL
- `set-f0-perm-200`: EQUAL
- `set-f0-perm-300`: EQUAL
- `set-f0-perm-neg1`: EQUAL
- `set-f0-timed-5`: EQUAL
- `set-f0-timed-neg20`: EQUAL
- `set-f0-timed-90`: EQUAL
- `set-f0-timed-150`: EQUAL
- `set-f0-timed-200`: EQUAL
- `set-f0-timed-300`: EQUAL
- `set-f0-timed-neg1`: EQUAL

Case module: tools/emu/cases/c4befe0.py
