---
address: 0x5BACE0
name: CInfGame::GetNumQuickWeaponSlots
oracle_case:
kind: trace
trace_source: emu c5bace0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:71e17281d75fe9da5cb36279f7d06e52d17e888a1a22badf3712ff0adf01d360 at:e5054ddb11dd sets=5 equal=5
ghidra_version: 12.1.4
---

# 0x5BACE0 CInfGame::GetNumQuickWeaponSlots

## Decompiled (Ghidra)

```c
undefined2 CInfGame::GetNumQuickWeaponSlots(short param_1)

{
  char cVar1;
  undefined2 uVar2;
  int in_ECX;
  undefined4 uVar3;
  
  if (param_1 < *(short *)(in_ECX + 0x3846)) {
    uVar3 = *(undefined4 *)(in_ECX + 0x382e + param_1 * 4);
  }
  else {
    uVar3 = 0xffffffff;
  }
  do {
    do {
      cVar1 = CGameObjectArray::GetShare(uVar3,0,&param_1,0xffffffff);
    } while (cVar1 == '\x04');
  } while (cVar1 == '\x05');
  if (cVar1 != '\0') {
    return 0;
  }
  uVar2 = CGameSprite::GetNumQuickWeaponSlots();
  CGameObjectArray::ReleaseShare(uVar3,0,0xffffffff);
  return uVar2;
}
```

## Callers

- 0x5E6A30 CScreenCharacter::CheckDropSlot (call at 0x5E6B01)
- 0x62F360 CScreenInventory::SwapWithSlot (call at 0x62F44D)
- 0x62DDE0 CUIControlButtonInventorySlot::Render (call at 0x62DEEE)
- 0x630810 CScreenInventory::FindFreePersonalSlot (call at 0x630886)

## Callees

- 0x599A50 CGameObjectArray::GetShare
- 0x599E70 CGameObjectArray::ReleaseShare
- 0x71C0A0 CGameSprite::GetNumQuickWeaponSlots

## Notes

## Emulation

- `four`: EQUAL
- `eight`: EQUAL
- `wide`: EQUAL
- `held`: EQUAL
- `zero`: EQUAL

Case module: tools/emu/cases/c5bace0.py
