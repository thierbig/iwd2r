---
address: 0x5EEEF0
name: CUIControlButtonCharacterAppearanceLeft::OnLButtonClick
kind: trace
trace_source: emu c5eeef0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:4380e9559a2f17bb97c9de8c7ec2379e901b59d7dd78c9f80050fcc747d5f3c8 at:794fc6ae80c7 sets=5 equal=5
ghidra_version: 12.1.4
---

# 0x5EEEF0 CUIControlButtonCharacterAppearanceLeft::OnLButtonClick

## Decompiled (Ghidra)

```c
void CUIControlButtonCharacterAppearanceLeft::OnLButtonClick(void)

{
  int *piVar1;
  char cVar2;
  short sVar3;
  undefined4 uVar4;
  int iVar5;
  undefined4 uVar6;
  undefined *puStack_2c;
  int iStack_28;
  char acStack_24 [4];
  int local_20;
  undefined1 auStack_1c [8];
  undefined1 auStack_14 [8];
  void *pvStack_c;
  undefined1 *puStack_8;
  int iStack_4;
  
  iStack_4 = 0xffffffff;
  puStack_8 = &LAB_00827a90;
  pvStack_c = ExceptionList;
  piVar1 = *(int **)(DAT_008cf6dc + 0x1c60);
  iVar5 = *(int *)(DAT_008cf6dc + 0x1c54);
  if ((iVar5 == 0) || (ExceptionList = &pvStack_c, piVar1 == (int *)0x0)) {
    ExceptionList = &pvStack_c;
    CUtil::UtilAssert(0x3b6b,s_C__Projects_Icewind2_src_Baldur__008b2afc,
                      s_pGame____NULL____pCharacter____N_008b313c,0);
  }
  sVar3 = (**(code **)(*piVar1 + 0xd0))();
  if (sVar3 < *(short *)(iVar5 + 0x3846)) {
    uVar6 = *(undefined4 *)(iVar5 + 0x382e + sVar3 * 4);
  }
  else {
    uVar6 = 0xffffffff;
  }
  do {
    do {
      cVar2 = CGameObjectArray::GetDeny(uVar6,0,&iStack_28,0xffffffff);
    } while (cVar2 == '\x04');
  } while (cVar2 == '\x05');
  if (cVar2 == '\0') {
    puStack_2c = PTR_DAT_008c1758;
    iStack_4 = 0;
    CResRef::CResRef();
    cVar2 = *(char *)(iStack_28 + 0x3e4a);
    acStack_24[0] = cVar2;
    if (cVar2 == '\x01') {
      iVar5 = 0x33;
    }
    else if (cVar2 == '\x02') {
      iVar5 = 0x20;
    }
    else {
      CUtil::UtilAssert(0x73b,s_C__Projects_Icewind2_src_Baldur__008b2afc,s_FALSE_008a636c,0);
      iVar5 = local_20;
    }
    *(int *)((int)piVar1 + 0x802) = (iVar5 + -1 + *(int *)((int)piVar1 + 0x802)) % iVar5;
    uVar4 = CScreenCharacter::GetCurrentPortrait(acStack_24,iStack_28);
    iStack_4._0_1_ = 1;
    CString_operator_equ(uVar4);
    iStack_4._0_1_ = 0;
    CString_Destruct();
    uVar4 = CString_Concat_With_CString_InPlace(acStack_24,&puStack_2c,&DAT_008afe3c);
    iStack_4._0_1_ = 2;
    CResRef::operator=(auStack_14,uVar4);
    iStack_4._0_1_ = 0;
    CString_Destruct();
    CResRef::operator=(auStack_14,auStack_1c);
    uVar4 = CString_Concat_With_CString_InPlace(acStack_24,&puStack_2c,&DAT_008afe2c);
    iStack_4._0_1_ = 3;
    CResRef::operator=(auStack_14,uVar4);
    iStack_4 = (uint)iStack_4._1_3_ << 8;
    CString_Destruct();
    CResRef::operator=(auStack_14,auStack_1c);
    CScreenCharacter::UpdatePopupPanel(*(undefined4 *)(*(int *)(local_20 + 6) + 0x20),iStack_28);
    CGameObjectArray::ReleaseDeny(uVar6,0,0xffffffff);
    iStack_4 = 0xffffffff;
    CString_Destruct();
  }
  ExceptionList = pvStack_c;
  return;
}
```

## Callers

- 0x85C8EC (not in a function)

## Callees

- 0x599C70 CGameObjectArray::GetDeny
- 0x59A010 CGameObjectArray::ReleaseDeny
- 0x5D7B80 CScreenCharacter::GetCurrentPortrait
- 0x5E0B20 CScreenCharacter::UpdatePopupPanel
- 0x780C00 CUtil::UtilAssert
- 0x78A960 CResRef::CResRef
- 0x78AC30 CResRef::operator=
- 0x78ACC0 CResRef::operator=
- 0x7FCC1A CString_Destruct
- 0x7FCD07 CString_operator_equ
- 0x7FCE63 CString_Concat_With_CString_InPlace

## Notes


## Emulation

- `draw-0`: EQUAL
- `draw-1`: EQUAL
- `draw-2`: EQUAL
- `draw-3`: EQUAL
- `draw-4`: EQUAL

Case module: tools/emu/cases/c5eeef0.py

6 sets, found by the search in that module; they reach 32 of the 34
basic blocks of the original.
'chitin-null' plants m_pEngineCharacter = 0 and fires the line-15211
assertion body 0x5eef2b.  The two misses are dead tails behind the
noreturn UtilAssert 0x780c00: 0x5eef40 (add esp,0x10 after the
pGame/pCharacter assert) and 0x5eefe8 (the tail after the
default-arm assert 0x5eefe3, reached via draw-1; the tail pops and
returns, which UtilAssert never lets happen). The callees are stand-ins that record their
receiver and arguments; what the function writes is compared byte by byte.
