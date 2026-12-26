---
address: 0x4ADCC0
name: CGameEffectDefrost::ApplyEffect
kind: trace
trace_source: emu c4adcc0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:2684688d47b1e8c38fa0b43b47d827c17520d55948fe60b7bdf264060ea47e0b at:5e57c5dd9f86 sets=16 equal=16
ghidra_version: 12.1.4
---

# 0x4ADCC0 CGameEffectDefrost::ApplyEffect

## Decompiled (Ghidra)

```c
void CGameEffectDefrost::ApplyEffect(int *param_1)

{
  int in_ECX;
  
  if ((param_1[0x248] & 0x40U) != 0) {
    param_1[0x248] = param_1[0x248] & 0xffffffbf;
    (**(code **)(*param_1 + 0xc0))();
    *(undefined2 *)(param_1 + 0x170) = 1;
    *(undefined4 *)(in_ECX + 0x110) = 1;
    return;
  }
  *(undefined4 *)(in_ECX + 0x110) = 1;
  return;
}
```

## Callers

- 0x84AE1C (not in a function)

## Callees

None.

## Notes

## Emulation

- `f0-a5-d1-s0-clear`: EQUAL
- `f0-a5-d1-s0-full`: EQUAL
- `f0-a5-d1-s1-clear`: EQUAL
- `f0-a5-d1-s1-full`: EQUAL
- `f0-a5-d1000-s0-clear`: EQUAL
- `f0-a5-d1000-s0-full`: EQUAL
- `f0-a5-d1000-s1-clear`: EQUAL
- `f0-a5-d1000-s1-full`: EQUAL
- `f1-a5-d1-s0-clear`: EQUAL
- `f1-a5-d1-s0-full`: EQUAL
- `f1-a5-d1-s1-clear`: EQUAL
- `f1-a5-d1-s1-full`: EQUAL
- `f1-a5-d1000-s0-clear`: EQUAL
- `f1-a5-d1000-s0-full`: EQUAL
- `f1-a5-d1000-s1-clear`: EQUAL
- `f1-a5-d1000-s1-full`: EQUAL

Case module: tools/emu/cases/c4adcc0.py
