---
address: 0x4BDAB0
name: CGameEffectRemovePanic::ApplyEffect
kind: trace
trace_source: emu c4bdab0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:2684688d47b1e8c38fa0b43b47d827c17520d55948fe60b7bdf264060ea47e0b at:5e57c5dd9f86 sets=4 equal=4
ghidra_version: 12.1.4
---

# 0x4BDAB0 CGameEffectRemovePanic::ApplyEffect

## Decompiled (Ghidra)

```c
void CGameEffectRemovePanic::ApplyEffect(int param_1)

{
  int in_ECX;
  
  *(uint *)(param_1 + 0x5bc) = *(uint *)(param_1 + 0x5bc) & 0xfffffffb;
  *(uint *)(param_1 + 0x920) = *(uint *)(param_1 + 0x920) & 0xfffffffb;
  CGameEffectList::RemoveAllOfType(param_1,0x18,*(undefined4 *)(param_1 + 0x551a),0xffffffff);
  CGameEffectList::RemoveAllOfType(param_1,0x18,*(undefined4 *)(param_1 + 0x5546),0xffffffff);
  CGameEffectList::RemoveAllOfType(param_1,0x8e,*(undefined4 *)(param_1 + 0x551a),0x24);
  CGameEffectList::RemoveAllOfType(param_1,0x8e,*(undefined4 *)(param_1 + 0x5546),0x24);
  *(undefined4 *)(in_ECX + 0x110) = 1;
  return;
}
```

## Callers

- 0x84983C (not in a function)

## Callees

- 0x4C08E0 CGameEffectList::RemoveAllOfType

## Notes

## Emulation

- `f0-a5-d1-s0-clear`: EQUAL
- `f0-a5-d1-s0-full`: EQUAL
- `f1-a5-d1-s0-clear`: EQUAL
- `f1-a5-d1-s0-full`: EQUAL

Case module: tools/emu/cases/c4bdab0.py
