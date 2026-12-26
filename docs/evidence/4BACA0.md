---
address: 0x4BACA0
name: CGameEffectNon_CumulativeChant::ApplyEffect
kind: trace
trace_source: emu c4baca0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:2684688d47b1e8c38fa0b43b47d827c17520d55948fe60b7bdf264060ea47e0b at:5e57c5dd9f86 sets=6 equal=6
ghidra_version: 12.1.4
---

# 0x4BACA0 CGameEffectNon_CumulativeChant::ApplyEffect

## Decompiled (Ghidra)

```c
undefined4 CGameEffectNon_CumulativeChant::ApplyEffect(int param_1)

{
  char cVar1;
  int iVar2;
  undefined4 uVar3;
  int in_ECX;
  undefined4 uVar4;
  
  if (*(int *)(in_ECX + 0x1c) == 0) {
    cVar1 = FUN_004c4bf0(10);
    if (cVar1 != '\x01') {
      SpellStates_Set(10,1);
      iVar2 = CPtrList_Find(0x12,0);
      if (iVar2 == 0) {
        CPtrList_AddTail(0x12);
      }
      uVar4 = 1;
      uVar3 = CInfGame::GetCharacterPortraitNum(*(undefined4 *)(param_1 + 0x5c));
      CInfGame::UpdatePortrait(uVar3,uVar4);
      CGameEffect::AddColorEffect(param_1,0xc0,0x80,0,0x1e);
      *(short *)(param_1 + 0x9a6) = *(short *)(param_1 + 0x9a6) + 1;
      *(short *)(param_1 + 0x938) = *(short *)(param_1 + 0x938) + 1;
      *(short *)(param_1 + 0x93c) = *(short *)(param_1 + 0x93c) + 1;
      *(short *)(param_1 + 0x93e) = *(short *)(param_1 + 0x93e) + 1;
      *(short *)(param_1 + 0x940) = *(short *)(param_1 + 0x940) + 1;
    }
  }
  else if ((*(int *)(in_ECX + 0x1c) == 1) && ((*(uint *)(param_1 + 0xa0c) & 0x800) == 0)) {
    SpellStates_Set(0xb,1);
    iVar2 = CPtrList_Find(0x23,0);
    if (iVar2 == 0) {
      CPtrList_AddTail(0x23);
    }
    uVar4 = 1;
    uVar3 = CInfGame::GetCharacterPortraitNum(*(undefined4 *)(param_1 + 0x5c));
    CInfGame::UpdatePortrait(uVar3,uVar4);
    CGameEffect::AddColorEffect(param_1,0x80,0,0xc0,0x1e);
    *(short *)(param_1 + 0x9a6) = *(short *)(param_1 + 0x9a6) + -1;
    *(short *)(param_1 + 0x938) = *(short *)(param_1 + 0x938) + -1;
    *(short *)(param_1 + 0x93c) = *(short *)(param_1 + 0x93c) + -1;
    *(short *)(param_1 + 0x93e) = *(short *)(param_1 + 0x93e) + -1;
    *(short *)(param_1 + 0x940) = *(short *)(param_1 + 0x940) + -1;
    return 1;
  }
  return 1;
}
```

## Callers

- 0x849BD4 (not in a function)

## Callees

- 0x4A4EF0 CGameEffect::AddColorEffect
- 0x4C4B90 SpellStates_Set
- 0x4C4BF0 FUN_004c4bf0
- 0x5AF360 CInfGame::UpdatePortrait
- 0x5AF4E0 CInfGame::GetCharacterPortraitNum
- 0x7FB41A CPtrList_Find
- 0x7FBE4E CPtrList_AddTail

## Notes

## Emulation

- `f0-a5-d1-s1-clear`: EQUAL(state)
- `f0-a5-d1-s1-full`: EQUAL
- `f1-a5-d1-s1-clear`: EQUAL(state)
- `f1-a5-d1-s1-full`: EQUAL
- `f2-a5-d1-s1-clear`: EQUAL
- `f2-a5-d1-s1-full`: EQUAL

Case module: tools/emu/cases/c4baca0.py
