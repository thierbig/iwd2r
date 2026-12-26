---
address: 0x6BCCA0
name: CGameAnimationTypeMonsterLayered::CGameAnimationTypeMonsterLayered
oracle_case:
kind: trace
trace_source: emu c6bcca0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:2b81c1748dae62f825450a703681d973e474048744eaddfd498cb167a2249e1a at:2800d8b81e60 sets=5 equal=5
ghidra_version: 12.1.4
---

# 0x6BCCA0 CGameAnimationTypeMonsterLayered::CGameAnimationTypeMonsterLayered

## Decompiled (Ghidra)

```c
void CGameAnimationTypeMonsterLayered::CGameAnimationTypeMonsterLayered
               (uint param_1,undefined1 *param_2,undefined4 param_3)

{
  undefined4 *puVar1;
  uint uVar2;
  undefined4 uVar3;
  int iVar4;
  undefined4 *in_ECX;
  int *piVar5;
  byte bVar6;
  undefined1 *puVar7;
  undefined1 auStack_1c [8];
  undefined1 auStack_14 [8];
  void *pvStack_c;
  undefined1 *puStack_8;
  undefined4 local_4;
  
  local_4 = 0xffffffff;
  puStack_8 = &LAB_00834cca;
  pvStack_c = ExceptionList;
  ExceptionList = &pvStack_c;
  CGameAnimationType::CGameAnimationType();
  puVar1 = (undefined4 *)((int)in_ECX + 0x3fe);
  *puVar1 = PTR_DAT_008c1758;
  local_4._0_1_ = 1;
  local_4._1_3_ = 0;
  CVidCell::CVidCell();
  local_4._0_1_ = 2;
  CVidCell::CVidCell();
  local_4._0_1_ = 3;
  CVidCell::CVidCell();
  local_4._0_1_ = 4;
  CVidCell::CVidCell();
  local_4._0_1_ = 5;
  CVidPalette::CVidPalette(1);
  local_4._0_1_ = 6;
  CVidCell::CVidCell();
  local_4._0_1_ = 7;
  CVidCell::CVidCell();
  local_4._0_1_ = 8;
  CVidCell::CVidCell();
  local_4._0_1_ = 9;
  CVidCell::CVidCell();
  local_4._0_1_ = 10;
  CVidPalette::CVidPalette(1);
  local_4._0_1_ = 0xb;
  construct_array(in_ECX + 0x2d0,4,2,FUN_00403310,CString_Destruct);
  uVar2 = param_1;
  local_4 = CONCAT31(local_4._1_3_,0xc);
  *in_ECX = &PTR_FUN_0085b568;
  *(short *)(in_ECX + 1) = (short)param_1;
  *(undefined1 *)((int)in_ECX + 0xb3e) = 0;
  *(undefined4 *)((int)in_ECX + 0xb36) = 1;
  *(undefined4 *)((int)in_ECX + 0xb3a) = 0;
  CGameAnimationType::SetNeckOffsets
            (0,10,0xfffffff6,10,0xfffffff6,0,0xfffffff6,0xfffffff6,0,0xfffffff6,10,0xfffffff6,10,0,
             10,10);
  uVar2 = uVar2 & 0xf00;
  if (uVar2 == 0) {
    *(undefined1 *)((int)in_ECX + 6) = 5;
    *(undefined1 *)((int)in_ECX + 7) = 5;
    *(undefined4 *)((int)in_ECX + 0x1a) = 7;
    CString_operator_equ(&DAT_008b6980);
    CString_operator_equ(&DAT_008abcdc);
    CString_operator_equ(&DAT_008abcc0);
    in_ECX[2] = 0xffffffe8;
    in_ECX[3] = 0xffffffee;
    in_ECX[4] = 0x18;
    *(char **)((int)in_ECX + 0x1e) = s_FAL_03B_008b6400;
    in_ECX[5] = 0x12;
  }
  else if (uVar2 == 0x100) {
    *(undefined1 *)((int)in_ECX + 6) = 5;
    *(undefined1 *)((int)in_ECX + 7) = 5;
    *(undefined4 *)((int)in_ECX + 0x1a) = 7;
    CString_operator_equ(&DAT_008b6988);
    CString_operator_equ(&DAT_008abcdc);
    CString_operator_equ(&DAT_008abccc);
  }
  else if (uVar2 == 0x200) {
    *(undefined1 *)((int)in_ECX + 6) = 6;
    *(undefined1 *)((int)in_ECX + 7) = 6;
    *(undefined4 *)((int)in_ECX + 0x1a) = 9;
    CString_operator_equ(&DAT_008b6990);
    CString_operator_equ(&DAT_008abca8);
    CString_operator_equ(&DAT_008abccc);
    *(char **)((int)in_ECX + 0x1e) = s_FAL_01B_008b63d0;
  }
  else {
    CUtil::UtilAssert(0x325b,s_C__Projects_Icewind2_src_Baldur__008b6234,s_FALSE_008a636c,0);
  }
  uVar3 = CString_Concat_With_CString_InPlace(&param_1,puVar1,&DAT_008b62e0);
  local_4 = CONCAT31(local_4._1_3_,0xd);
  CResRef::CResRef(uVar3);
  iVar4 = CResRef_operator_equ_equ((int)in_ECX + 0x4ba);
  if (iVar4 == 0) {
    if (((*(int *)((int)in_ECX + 0x4b6) != 0) &&
        (iVar4 = CResRef::operator!=(&DAT_008c5cf8), iVar4 != 0)) &&
       (*(int *)((int)in_ECX + 0x4b2) != 0)) {
      CRes::CancelRequest();
    }
    iVar4 = CResRef::operator==(&DAT_008c5cf8);
    if (iVar4 == 0) {
      iVar4 = CDimm::GetResObject(auStack_1c,1000,1);
      if (iVar4 == 0) {
        *(undefined4 *)((int)in_ECX + 0x4b6) = 0;
        CResRef::operator=(auStack_14,&DAT_008c5cf8);
      }
      else {
        *(int *)((int)in_ECX + 0x4b6) = iVar4;
        *(undefined4 *)((int)in_ECX + 0x4b2) = 1;
        CRes::Request();
        CResRef::operator=(auStack_14,auStack_1c);
      }
    }
    else {
      *(undefined4 *)((int)in_ECX + 0x4b6) = 0;
      CResRef::operator=(auStack_14,&DAT_008c5cf8);
    }
  }
  CResHelper_CResBAH_SetResRef(auStack_1c,1,0);
  if (*(int *)((int)in_ECX + 0x4b6) != 0) {
    uVar3 = CResRef::operator==(&DAT_008c5cf8);
    *(undefined4 *)(*(int *)((int)in_ECX + 0x4b6) + 0x7e) = uVar3;
  }
  in_ECX[0x139] = 0;
  local_4._0_1_ = 0xc;
  CString_Destruct();
  uVar3 = CString_Concat_With_CString_InPlace(&param_1,puVar1,&DAT_008b64f4);
  local_4 = CONCAT31(local_4._1_3_,0xe);
  CResRef::CResRef(uVar3);
  iVar4 = CResRef_operator_equ_equ((int)in_ECX + 0x66e);
  if (iVar4 == 0) {
    if (((*(int *)((int)in_ECX + 0x66a) != 0) &&
        (iVar4 = CResRef::operator!=(&DAT_008c5cf8), iVar4 != 0)) &&
       (*(int *)((int)in_ECX + 0x666) != 0)) {
      CRes::CancelRequest();
    }
    iVar4 = CResRef::operator==(&DAT_008c5cf8);
    if (iVar4 == 0) {
      iVar4 = CDimm::GetResObject(auStack_1c,1000,1);
      if (iVar4 == 0) {
        *(undefined4 *)((int)in_ECX + 0x66a) = 0;
        CResRef::operator=(auStack_14,&DAT_008c5cf8);
      }
      else {
        *(int *)((int)in_ECX + 0x66a) = iVar4;
        *(undefined4 *)((int)in_ECX + 0x666) = 1;
        CRes::Request();
        CResRef::operator=(auStack_14,auStack_1c);
      }
    }
    else {
      *(undefined4 *)((int)in_ECX + 0x66a) = 0;
      CResRef::operator=(auStack_14,&DAT_008c5cf8);
    }
  }
  CResHelper_CResBAH_SetResRef(auStack_1c,1,0);
  if (*(int *)((int)in_ECX + 0x66a) != 0) {
    uVar3 = CResRef::operator==(&DAT_008c5cf8);
    *(undefined4 *)(*(int *)((int)in_ECX + 0x66a) + 0x7e) = uVar3;
  }
  in_ECX[0x1a6] = 0;
  local_4._0_1_ = 0xc;
  CString_Destruct();
  if (DAT_008f8e14 == 0) {
    uVar3 = CString_Concat_With_CString_InPlace(&param_1,puVar1,&PTR_DAT_008b6394);
    local_4 = CONCAT31(local_4._1_3_,0xf);
    CResRef::CResRef(uVar3);
    iVar4 = CResRef_operator_equ_equ(in_ECX + 0x165);
    if (iVar4 == 0) {
      if (((in_ECX[0x164] != 0) && (iVar4 = CResRef::operator!=(&DAT_008c5cf8), iVar4 != 0)) &&
         (in_ECX[0x163] != 0)) {
        CRes::CancelRequest();
      }
      iVar4 = CResRef::operator==(&DAT_008c5cf8);
      if (iVar4 == 0) {
        iVar4 = CDimm::GetResObject(auStack_1c,1000,1);
        if (iVar4 == 0) {
          in_ECX[0x164] = 0;
          CResRef::operator=(auStack_14,&DAT_008c5cf8);
        }
        else {
          in_ECX[0x164] = iVar4;
          in_ECX[0x163] = 1;
          CRes::Request();
          CResRef::operator=(auStack_14,auStack_1c);
        }
      }
      else {
        in_ECX[0x164] = 0;
        CResRef::operator=(auStack_14,&DAT_008c5cf8);
      }
    }
    CResHelper_CResBAH_SetResRef(auStack_1c,1,0);
    if (in_ECX[0x164] != 0) {
      uVar3 = CResRef::operator==(&DAT_008c5cf8);
      *(undefined4 *)(in_ECX[0x164] + 0x7e) = uVar3;
    }
    *(undefined4 *)((int)in_ECX + 0x5be) = 0;
    local_4._0_1_ = 0xc;
    CString_Destruct();
    uVar3 = CString_Concat_With_CString_InPlace(&param_1,puVar1,&DAT_008b675c);
    local_4 = CONCAT31(local_4._1_3_,0x10);
    CResRef::CResRef(uVar3);
    iVar4 = CResRef_operator_equ_equ(in_ECX + 0x1d2);
    if (iVar4 == 0) {
      if (((in_ECX[0x1d1] != 0) && (iVar4 = CResRef::operator!=(&DAT_008c5cf8), iVar4 != 0)) &&
         (in_ECX[0x1d0] != 0)) {
        CRes::CancelRequest();
      }
      iVar4 = CResRef::operator==(&DAT_008c5cf8);
      if (iVar4 == 0) {
        iVar4 = CDimm::GetResObject(auStack_1c,1000,1);
        if (iVar4 == 0) {
          in_ECX[0x1d1] = 0;
          CResRef::operator=(auStack_14,&DAT_008c5cf8);
        }
        else {
          in_ECX[0x1d1] = iVar4;
          in_ECX[0x1d0] = 1;
          CRes::Request();
          CResRef::operator=(auStack_14,auStack_1c);
        }
      }
      else {
        in_ECX[0x1d1] = 0;
        CResRef::operator=(auStack_14,&DAT_008c5cf8);
      }
    }
    CResHelper_CResBAH_SetResRef(auStack_1c,1,0);
    if (in_ECX[0x1d1] != 0) {
      uVar3 = CResRef::operator==(&DAT_008c5cf8);
      *(undefined4 *)(in_ECX[0x1d1] + 0x7e) = uVar3;
    }
    *(undefined4 *)((int)in_ECX + 0x772) = 0;
    local_4._0_1_ = 0xc;
    CString_Destruct();
  }
  bVar6 = 0;
  puVar7 = param_2;
  do {
    CVidPalette::SetRange
              (CONCAT31((int3)((uint)DAT_008cf6dc >> 8),bVar6) & 0xffff00ff,*puVar7,
               *(int *)(DAT_008cf6dc + 0x1c54) + 0x3672);
    bVar6 = bVar6 + 1;
    puVar7 = puVar7 + 1;
  } while (bVar6 < 7);
  iVar4 = (int)in_ECX + 0x776;
  CVidCell::SetPalette(iVar4);
  CVidCell::SetPalette(iVar4);
  *(int *)((int)in_ECX + 0x406) = (int)in_ECX + 0x40e;
  if (DAT_008f8e14 == 0) {
    CVidCell::SetPalette(iVar4);
    CVidCell::SetPalette(iVar4);
  }
  *(undefined4 *)((int)in_ECX + 0x402) = *(undefined4 *)((int)in_ECX + 0x406);
  iVar4 = (int)in_ECX + 0xb0e;
  *(undefined4 **)((int)in_ECX + 0x40a) = in_ECX + 0x13a;
  CVidCell::SetPalette(iVar4);
  CVidCell::SetPalette(iVar4);
  *(undefined4 *)((int)in_ECX + 0x79e) = 0;
  if (DAT_008f8e14 == 0) {
    CVidCell::SetPalette(iVar4);
    CVidCell::SetPalette(iVar4);
  }
  *(undefined4 *)((int)in_ECX + 0x7a2) = 0;
  *(undefined4 *)((int)in_ECX + 0x79a) = *(undefined4 *)((int)in_ECX + 0x79e);
  *(undefined2 *)((int)in_ECX + 0xb32) = 1;
  if (DAT_008f8e14 != 0) {
    if (*(int *)(DAT_008cf6dc + 0x3c4) == 0) {
      piVar5 = (int *)0x0;
    }
    else {
      piVar5 = *(int **)(*(int *)(DAT_008cf6dc + 0x3c4) + 4);
    }
    uVar3 = (**(code **)(*piVar5 + 0xdc))();
    CVidPalette::SetPaletteEntry(&param_1,1,uVar3);
  }
  *(undefined1 *)((int)in_ECX + 0xb3f) = 9;
  ChangeDirection(param_3);
  ExceptionList = pvStack_c;
  return;
}
```

## Callers

- 0x6A1800 CGameAnimationType::SetAnimationType (call at 0x6A1BF3)

## Callees

- 0x40F940 CResRef_operator_equ_equ
- 0x442990 CResHelper_CResBAH_SetResRef
- 0x6A15F0 CGameAnimationType::CGameAnimationType
- 0x6A1E80 CGameAnimationType::SetNeckOffsets
- 0x6BDB20 CGameAnimationTypeMonsterLayered::ChangeDirection
- 0x77E370 CRes::CancelRequest
- 0x77E610 CRes::Request
- 0x780C00 CUtil::UtilAssert
- 0x786DF0 CDimm::GetResObject
- 0x78A970 CResRef::CResRef
- 0x78AB40 CResRef::operator!=
- 0x78ABB0 CResRef::operator==
- 0x78AC30 CResRef::operator=
- 0x78AD40 CResRef::operator=
- 0x7ACD70 CVidCell::CVidCell
- 0x7AE300 CVidCell::SetPalette
- 0x7BEEA0 CVidPalette::CVidPalette
- 0x7BF3F0 CVidPalette::SetPaletteEntry
- 0x7BF7D0 CVidPalette::SetRange
- 0x7E79D2 construct_array
- 0x7FCC1A CString_Destruct
- 0x7FCD57 CString_operator_equ
- 0x7FCE63 CString_Concat_With_CString_InPlace

## Notes

Emu case c6bcca0 (5 sets): 0x000, 0x100, 0x200 arms, 0x200 with
MIRROR_BAM 1 and 0x300 default assert. The CString m_weaponResRef[2]
array ctor (exe construct_array / ours __ehvec_ctor) is stubbed inline_ok;
two palettes, master bitmap planted; ChangeDirection real. No divergence.

## Emulation

- `g000`: EQUAL(state,layout)
- `g100`: EQUAL(state,layout)
- `g200`: EQUAL(state,layout)
- `g200-mirror`: EQUAL(state,layout)
- `g300-default-assert`: EQUAL

Case module: tools/emu/cases/c6bcca0.py
