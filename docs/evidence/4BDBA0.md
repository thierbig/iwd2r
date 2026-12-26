---
address: 0x4BDBA0
name: CGameEffectRestoreMovementRate::ApplyEffect
kind: trace
trace_source: emu c4bdba0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:2684688d47b1e8c38fa0b43b47d827c17520d55948fe60b7bdf264060ea47e0b at:5e57c5dd9f86 sets=4 equal=4
ghidra_version: 12.1.4
---

# 0x4BDBA0 CGameEffectRestoreMovementRate::ApplyEffect

## Decompiled (Ghidra)

```c
void CGameEffectRestoreMovementRate::ApplyEffect(int param_1)

{
  int in_ECX;
  
  if (*(int *)(param_1 + 0x50f0) == 0) {
    CUtil::UtilAssert(0x82a,s___Include_ObjAnimation_h_008a64f0,s_m_animation____NULL_008a650c,0);
  }
  (**(code **)(**(int **)(param_1 + 0x50f0) + 0x48))();
  CGameEffectList::RemoveAllOfType(param_1,0xb0,*(undefined4 *)(param_1 + 0x551a),0xffffffff);
  CGameEffectList::RemoveAllOfType(param_1,0xb0,*(undefined4 *)(param_1 + 0x5546),0xffffffff);
  *(undefined4 *)(in_ECX + 0x110) = 1;
  return;
}
```

## Callers

- 0x8497EC (not in a function)

## Callees

- 0x4C08E0 CGameEffectList::RemoveAllOfType
- 0x780C00 CUtil::UtilAssert

## Notes

## Emulation

- `f0-a5-d1-s0-clear`: EQUAL
- `f0-a5-d1-s0-full`: EQUAL
- `f1-a5-d1-s0-clear`: EQUAL
- `f1-a5-d1-s0-full`: EQUAL

Case module: tools/emu/cases/c4bdba0.py
