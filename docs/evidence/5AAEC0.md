---
address: 0x5AAEC0
name: CInfGame::SaveMultiPlayerPermissions
kind: trace
trace_source: emu c5aaec0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:3e515dfd49738841d99cb27e96031130a61ccaca050f97b2ef2031e9d711626b at:daeaa457ff68 sets=4 equal=4
ghidra_version: 12.1.4
---

# 0x5AAEC0 CInfGame::SaveMultiPlayerPermissions

## Decompiled (Ghidra)

```c
void CInfGame::SaveMultiPlayerPermissions(void)

{
  char cVar1;
  LPCSTR pCVar2;
  LPCSTR pCVar3;
  int in_ECX;
  LPCSTR pCStack_30;
  LPCSTR pCStack_2c;
  uint uStack_28;
  uint uStack_24;
  uint uStack_20;
  uint uStack_1c;
  uint uStack_18;
  uint uStack_14;
  uint uStack_10;
  void *local_c;
  undefined1 *puStack_8;
  int iStack_4;
  
  iStack_4 = 0xffffffff;
  puStack_8 = &LAB_00822800;
  local_c = ExceptionList;
  if ((*(char *)((int)DAT_008cf6dc + 0x1032) != '\0') &&
     (*(char *)((int)DAT_008cf6dc + 0x1033) != '\0')) {
    ExceptionList = &local_c;
    if (in_ECX == -0x1bb2) {
      ExceptionList = &local_c;
      CUtil::UtilAssert(0x20c6,s_C__Projects_Icewind2_src_Baldur__008b019c,
                        s_pSettings____NULL_008b11e4,0);
    }
    cVar1 = CMultiplayerSettings::GetPermission(0xffffffff,0);
    uStack_28 = CMultiplayerSettings::GetPermission(0xffffffff,1);
    uStack_28 = uStack_28 & 0xff;
    uStack_24 = CMultiplayerSettings::GetPermission(0xffffffff,2);
    uStack_24 = uStack_24 & 0xff;
    uStack_20 = CMultiplayerSettings::GetPermission(0xffffffff,3);
    uStack_20 = uStack_20 & 0xff;
    uStack_1c = CMultiplayerSettings::GetPermission(0xffffffff,4);
    uStack_1c = uStack_1c & 0xff;
    uStack_18 = CMultiplayerSettings::GetPermission(0xffffffff,5);
    uStack_18 = uStack_18 & 0xff;
    uStack_14 = CMultiplayerSettings::GetPermission(0xffffffff,6);
    uStack_14 = uStack_14 & 0xff;
    uStack_10 = CMultiplayerSettings::GetPermission(0xffffffff,7);
    uStack_10 = uStack_10 & 0xff;
    CString_Construct(s_00000000_008b11f8);
    iStack_4 = 0;
    CString_SetAt(0,cVar1 + '0');
    CString_SetAt(1,(char)uStack_28 + '0');
    CString_SetAt(2,(char)uStack_24 + '0');
    CString_SetAt(3,(char)uStack_20 + '0');
    CString_SetAt(4,(char)uStack_1c + '0');
    CString_SetAt(5,(char)uStack_18 + '0');
    CString_SetAt(6,(char)uStack_14 + '0');
    CString_SetAt(7,(char)uStack_10 + '0');
    pCVar2 = (LPCSTR)(**(code **)(*DAT_008cf6dc + 0xa0))();
    WritePrivateProfileStringA
              (s_Multiplayer_008a7194,s_Default_Permissions_008b11d0,pCStack_30,pCVar2);
    pCStack_2c = PTR_DAT_008c1758;
    iStack_4._0_1_ = 1;
    uStack_10._0_1_ = *(undefined1 *)(in_ECX + 0x1c40);
    CString_Format(&pCStack_2c,&DAT_008a64c4,*(undefined1 *)(in_ECX + 0x1c40));
    pCVar2 = pCStack_2c;
    pCVar3 = (LPCSTR)(**(code **)(*DAT_008cf6dc + 0xa0))();
    WritePrivateProfileStringA(s_Multiplayer_008a7194,s_Restrict_Stores_008b11c0,pCVar2,pCVar3);
    uStack_10 = CONCAT31(uStack_10._1_3_,*(undefined1 *)(in_ECX + 0x1c3f));
    CString_Format(&pCStack_2c,&DAT_008a64c4,*(undefined1 *)(in_ECX + 0x1c3f));
    pCVar2 = pCStack_2c;
    pCVar3 = (LPCSTR)(**(code **)(*DAT_008cf6dc + 0xa0))();
    WritePrivateProfileStringA(s_Multiplayer_008a7194,s_Import_Character_008b11ac,pCVar2,pCVar3);
    iStack_4 = (uint)iStack_4._1_3_ << 8;
    CString_Destruct();
    iStack_4 = 0xffffffff;
    CString_Destruct();
  }
  ExceptionList = local_c;
  return;
}
```

## Callers

- 0x64AA10 FUN_0064aa10 (call at 0x64AA9D)
- 0x64AA10 FUN_0064aa10 (call at 0x64AABB)
- 0x64A8B0 FUN_0064a8b0 (call at 0x64A95B)
- 0x64A8B0 FUN_0064a8b0 (call at 0x64A97C)

## Callees

- 0xAB KERNEL32.DLL::WritePrivateProfileStringA
- 0x517FE0 CMultiplayerSettings::GetPermission
- 0x780C00 CUtil::UtilAssert
- 0x7FAEE8 CString_Format
- 0x7FCC1A CString_Destruct
- 0x7FCC88 CString_Construct
- 0x7FD114 CString_SetAt

## Notes

## Emulation

- `draw-0`: EQUAL
- `draw-1`: EQUAL
- `draw-2`: EQUAL
- `draw-3`: EQUAL

Case module: tools/emu/cases/c5aaec0.py
