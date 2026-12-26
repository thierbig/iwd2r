---
address: 0x4BDCD0
name: CGameEffectResistanceToMagic::ApplyEffect
kind: trace
trace_source: emu c4bdcd0 orig:0 ours:0 at:0000000 sets=0 equal=0
ghidra_version: 12.1.4
---

# 0x4BDCD0 CGameEffectResistanceToMagic::ApplyEffect

## Decompiled (Ghidra)

```c
undefined4 CGameEffectResistanceToMagic::ApplyEffect(int param_1)

{
  int iVar1;
  undefined4 uVar2;
  int in_ECX;
  undefined4 uVar3;
  
  if (0 < *(int *)(in_ECX + 0x18)) {
    iVar1 = CPtrList_Find(0x1c,0);
    if (iVar1 == 0) {
      CPtrList_AddTail(0x1c);
    }
    uVar3 = 1;
    uVar2 = CInfGame::GetCharacterPortraitNum(*(undefined4 *)(param_1 + 0x5c));
    CInfGame::UpdatePortrait(uVar2,uVar3);
  }
  if (*(int *)(in_ECX + 0x1c) == 0) {
    if (*(int *)(in_ECX + 0x20) == 1) {
      *(char *)(param_1 + 0x5f5) = *(char *)(param_1 + 0x5f5) + *(char *)(in_ECX + 0x18);
      *(undefined4 *)(in_ECX + 0x114) = 1;
      *(undefined4 *)(in_ECX + 0x110) = 1;
    }
    else {
      *(short *)(param_1 + 0x94a) = *(short *)(param_1 + 0x94a) + *(short *)(in_ECX + 0x18);
    }
  }
  else if (*(int *)(in_ECX + 0x1c) == 1) {
    if (*(int *)(in_ECX + 0x20) == 1) {
      *(undefined1 *)(param_1 + 0x5f5) = *(undefined1 *)(in_ECX + 0x18);
      *(undefined4 *)(in_ECX + 0x114) = 1;
      *(undefined4 *)(in_ECX + 0x110) = 1;
    }
    else {
      *(undefined2 *)(param_1 + 0x94a) = *(undefined2 *)(in_ECX + 0x18);
    }
  }
  if (*(char *)(param_1 + 0x5f5) < '\0') {
    *(undefined1 *)(param_1 + 0x5f5) = 0;
  }
  else if ('2' < *(char *)(param_1 + 0x5f5)) {
    *(undefined1 *)(param_1 + 0x5f5) = 0x32;
  }
  if (*(short *)(param_1 + 0x94a) < 0) {
    *(undefined2 *)(param_1 + 0x94a) = 0;
    return 1;
  }
  if (0x32 < *(short *)(param_1 + 0x94a)) {
    *(undefined2 *)(param_1 + 0x94a) = 0x32;
  }
  return 1;
}
```

## Callers

- 0x849774 (not in a function)

## Callees

- 0x5AF360 CInfGame::UpdatePortrait
- 0x5AF4E0 CInfGame::GetCharacterPortraitNum
- 0x7FB41A CPtrList_Find
- 0x7FBE4E CPtrList_AddTail

## Notes
