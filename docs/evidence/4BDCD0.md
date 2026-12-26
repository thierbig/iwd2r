---
address: 0x4BDCD0
name: CGameEffectResistanceToMagic::ApplyEffect
kind: trace
trace_source: emu c4bdcd0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:61b404eec074f485db286a7f7fb7b6d9a1d14faf1c9a1b1d3301059a94932397 at:e61dea94796f sets=30 equal=30
ghidra_version: 12.1.4
parity_waiver: "asm 2026-12-26 claude: CPtrList Find and AddTail, GetCharacterPortraitNum and UpdatePortrait are AddPortraitIcon, inlined in the exe. Case c4bdcd0 sees the portrait calls on both sides, 18 each."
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

## Emulation

- `flags-0-duration-0-amount--60`: EQUAL
- `flags-0-duration-0-amount-0`: EQUAL
- `flags-0-duration-0-amount-5`: EQUAL
- `flags-0-duration-0-amount-45`: EQUAL
- `flags-0-duration-0-amount-100`: EQUAL
- `flags-0-duration-1-amount--60`: EQUAL
- `flags-0-duration-1-amount-0`: EQUAL
- `flags-0-duration-1-amount-5`: EQUAL
- `flags-0-duration-1-amount-45`: EQUAL
- `flags-0-duration-1-amount-100`: EQUAL
- `flags-1-duration-0-amount--60`: EQUAL
- `flags-1-duration-0-amount-0`: EQUAL
- `flags-1-duration-0-amount-5`: EQUAL
- `flags-1-duration-0-amount-45`: EQUAL
- `flags-1-duration-0-amount-100`: EQUAL
- `flags-1-duration-1-amount--60`: EQUAL
- `flags-1-duration-1-amount-0`: EQUAL
- `flags-1-duration-1-amount-5`: EQUAL
- `flags-1-duration-1-amount-45`: EQUAL
- `flags-1-duration-1-amount-100`: EQUAL
- `flags-2-duration-0-amount--60`: EQUAL
- `flags-2-duration-0-amount-0`: EQUAL
- `flags-2-duration-0-amount-5`: EQUAL
- `flags-2-duration-0-amount-45`: EQUAL
- `flags-2-duration-0-amount-100`: EQUAL
- `flags-2-duration-1-amount--60`: EQUAL
- `flags-2-duration-1-amount-0`: EQUAL
- `flags-2-duration-1-amount-5`: EQUAL
- `flags-2-duration-1-amount-45`: EQUAL
- `flags-2-duration-1-amount-100`: EQUAL

Case module: tools/emu/cases/c4bdcd0.py

