---
address: 0x6BDCB0
name: CGameAnimationTypeMonsterLayered::EquipWeapon
oracle_case:
kind: trace
trace_source: emu c6bdcb0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:4989e8d1a56a865d76307283d4cd02c08e21d323dace7defdb30675ea6436705 at:865a1a83ca5a sets=12 equal=12
ghidra_version: 12.1.4
---

# 0x6BDCB0 CGameAnimationTypeMonsterLayered::EquipWeapon

## Decompiled (Ghidra)

```c
void CGameAnimationTypeMonsterLayered::EquipWeapon(void)

{
  int *piVar1;
  byte bVar2;
  int iVar3;
  undefined4 uVar4;
  uint uVar5;
  int *in_ECX;
  undefined1 *puVar6;
  byte unaff_retaddr;
  int in_stack_00000010;
  undefined1 auStack_20 [8];
  void *pvStack_18;
  uint uStack_10;
  void *pvStack_c;
  int *piStack_8;
  undefined1 *puStack_4;
  
  puStack_4 = (undefined1 *)0xffffffff;
  piStack_8 = (int *)&LAB_00834e10;
  pvStack_c = ExceptionList;
  ExceptionList = &pvStack_c;
  if (in_stack_00000010 == 0) {
    ExceptionList = &pvStack_c;
    CUtil::UtilAssert(0x331e,s_C__Projects_Icewind2_src_Baldur__008b6234,
                      s_pAttackProb____NULL_008b69b4,0);
  }
  *(undefined4 *)((int)in_ECX + 0xb3a) = 0;
  (**(code **)(*in_ECX + 0x94))(0x15);
  (**(code **)(*in_ECX + 0x94))(0x14);
  (**(code **)(*in_ECX + 0x94))(0x10);
  piVar1 = piStack_8;
  if (*(int *)(*piStack_8 + -8) == 0) {
    *(undefined1 *)((int)in_ECX + 0xb3e) = 0;
    *(undefined4 *)((int)in_ECX + 0x79e) = 0;
    if (*(int *)((int)in_ECX + 0x84e) != 0) {
      CRes::CancelRequest();
    }
    if (*(int *)((int)in_ECX + 0xa02) != 0) {
      CRes::CancelRequest();
    }
    if (DAT_008f8e14 != 0) goto LAB_006be145;
    *(undefined4 *)((int)in_ECX + 0x7a2) = 0;
    iVar3 = in_ECX[0x24a];
  }
  else {
    bVar2 = 0;
    do {
      iVar3 = strcmp(in_ECX[bVar2 + 0x2d0],*piVar1);
      if (iVar3 == 0) {
        if (puStack_4 == (undefined1 *)0x0) {
          CUtil::UtilAssert(0x3339,s_C__Projects_Icewind2_src_Baldur__008b6234,
                            s_colorRangeValues____NULL_008b6998,0);
        }
        if (*(int *)((int)in_ECX + 0x406) == (int)in_ECX + 0x40e) {
          *(int *)((int)in_ECX + 0x79e) = (int)in_ECX + 0x7a6;
          *(int **)((int)in_ECX + 0x7a2) = in_ECX + 0x220;
        }
        else {
          *(int *)((int)in_ECX + 0x79e) = (int)in_ECX + 0x95a;
          *(int **)((int)in_ECX + 0x7a2) = in_ECX + 0x28d;
        }
        *(byte *)((int)in_ECX + 0xb3e) = bVar2;
        if ((unaff_retaddr & 0x80) != 0) {
          *(undefined4 *)((int)in_ECX + 0xb3a) = 1;
        }
        piStack_8 = (int *)CONCAT31(piStack_8._1_3_,*(undefined1 *)*piVar1);
        iVar3 = (int)in_ECX + 0x3fe;
        uVar4 = CString_operator_plus(&stack0x00000000,iVar3,piStack_8);
        uStack_10 = 0;
        uVar4 = CString_Concat_With_CString_InPlace(&piStack_8,uVar4,&DAT_008b62e0);
        uStack_10 = CONCAT31(uStack_10._1_3_,1);
        CResRef::CResRef(uVar4);
        CResHelper_CResCell_SetResRef(&stack0xffffffd8,1,1);
        CResHelper_CResBAH_SetResRef(&stack0xffffffd8,1,0);
        if (*(int *)((int)in_ECX + 0x84e) != 0) {
          uVar4 = CResRef::operator==(&DAT_008c5cf8);
          *(undefined4 *)(*(int *)((int)in_ECX + 0x84e) + 0x7e) = uVar4;
        }
        in_ECX[0x21f] = 0;
        uStack_10 = uStack_10 & 0xffffff00;
        CString_Destruct();
        uStack_10 = 0xffffffff;
        CString_Destruct();
        piStack_8 = (int *)CONCAT31(piStack_8._1_3_,*(undefined1 *)*piVar1);
        uVar4 = CString_operator_plus(&stack0x00000000,iVar3,piStack_8);
        uStack_10 = 2;
        uVar4 = CString_Concat_With_CString_InPlace(&piStack_8,uVar4,&DAT_008b64f4);
        uStack_10 = CONCAT31(uStack_10._1_3_,3);
        CResRef::CResRef(uVar4);
        CResHelper_CResCell_SetResRef(&stack0xffffffd8,1,1);
        CResHelper_CResBAH_SetResRef(&stack0xffffffd8,1,0);
        if (*(int *)((int)in_ECX + 0xa02) != 0) {
          uVar4 = CResRef::operator==(&DAT_008c5cf8);
          *(undefined4 *)(*(int *)((int)in_ECX + 0xa02) + 0x7e) = uVar4;
        }
        in_ECX[0x28c] = 0;
        uStack_10 = CONCAT31(uStack_10._1_3_,2);
        CString_Destruct();
        uStack_10 = 0xffffffff;
        CString_Destruct();
        if (DAT_008f8e14 == 0) {
          piStack_8 = (int *)CONCAT31(piStack_8._1_3_,*(undefined1 *)*piVar1);
          uVar4 = CString_operator_plus(&stack0x00000000,iVar3,piStack_8);
          uStack_10 = 4;
          uVar4 = CString_Concat_With_CString_InPlace(&piStack_8,uVar4,&PTR_DAT_008b6394);
          uStack_10 = CONCAT31(uStack_10._1_3_,5);
          CResRef::CResRef(uVar4);
          CResHelper_CResCell_SetResRef(&stack0xffffffd8,1,1);
          CResHelper_CResBAH_SetResRef(&stack0xffffffd8,1,0);
          if (in_ECX[0x24a] != 0) {
            uVar4 = CResRef::operator==(&DAT_008c5cf8);
            *(undefined4 *)(in_ECX[0x24a] + 0x7e) = uVar4;
          }
          *(undefined4 *)((int)in_ECX + 0x956) = 0;
          uStack_10 = CONCAT31(uStack_10._1_3_,4);
          CString_Destruct();
          uStack_10 = 0xffffffff;
          CString_Destruct();
          piStack_8 = (int *)CONCAT31(piStack_8._1_3_,*(undefined1 *)*piVar1);
          uVar4 = CString_operator_plus(&stack0xffffffd4,iVar3,piStack_8);
          uStack_10 = 6;
          uVar4 = CString_Concat_With_CString_InPlace(&stack0xffffffd0,uVar4,&DAT_008b675c);
          uStack_10 = CONCAT31(uStack_10._1_3_,7);
          CResRef::CResRef(uVar4);
          CResHelper_CResCell_SetResRef(auStack_20,1,1);
          CResHelper_CResBAH_SetResRef(auStack_20,1,0);
          if (in_ECX[0x2b7] != 0) {
            uVar4 = CResRef::operator==(&DAT_008c5cf8);
            *(undefined4 *)(in_ECX[0x2b7] + 0x7e) = uVar4;
          }
          *(undefined4 *)((int)in_ECX + 0xb0a) = 0;
          uStack_10 = CONCAT31(uStack_10._1_3_,6);
          CString_Destruct();
          uStack_10 = 0xffffffff;
          CString_Destruct();
        }
        break;
      }
      bVar2 = bVar2 + 1;
    } while (bVar2 < 2);
    if (bVar2 != 2) {
      bVar2 = 0;
      puVar6 = puStack_4;
      do {
        CVidPalette::SetRange
                  (CONCAT31((int3)((uint)DAT_008cf6dc >> 8),bVar2) & 0xffff00ff,*puVar6,
                   *(int *)(DAT_008cf6dc + 0x1c54) + 0x3672);
        bVar2 = bVar2 + 1;
        puVar6 = puVar6 + 1;
      } while (bVar2 < 7);
      if ((DAT_008f8e14 == 0) &&
         ((short)(ushort)*(byte *)((int)in_ECX + 0xb3f) < (short)in_ECX[0x2cd])) {
        *(undefined4 *)((int)in_ECX + 0x79a) = *(undefined4 *)((int)in_ECX + 0x7a2);
      }
      else {
        *(undefined4 *)((int)in_ECX + 0x79a) = *(undefined4 *)((int)in_ECX + 0x79e);
      }
      if ((DAT_008f8e14 == 0) ||
         ((short)in_ECX[0x2cd] <= (short)(ushort)*(byte *)((int)in_ECX + 0xb3f))) {
        iVar3 = (int)(short)in_ECX[0x2cd] / 2 + (uint)(ushort)(*(short *)((int)in_ECX + 0xb32) << 3)
        ;
      }
      else {
        uVar5 = 0x11U - (int)(short)in_ECX[0x2cd] & 0x8000000f;
        if ((int)uVar5 < 0) {
          uVar5 = (uVar5 - 1 | 0xfffffff0) + 1;
        }
        iVar3 = (int)uVar5 / 2 + (uint)(ushort)(*(short *)((int)in_ECX + 0xb32) << 3);
      }
      CVidCell::SequenceSet(iVar3);
      CVidCell::FrameSet(*(undefined2 *)(*(int *)((int)in_ECX + 0x402) + 0xc4));
      ExceptionList = pvStack_18;
      return;
    }
    *(undefined1 *)((int)in_ECX + 0xb3e) = 0;
    *(undefined4 *)((int)in_ECX + 0x79e) = 0;
    if (*(int *)((int)in_ECX + 0x84e) != 0) {
      CRes::CancelRequest();
    }
    if (*(int *)((int)in_ECX + 0xa02) != 0) {
      CRes::CancelRequest();
    }
    if (DAT_008f8e14 != 0) goto LAB_006be145;
    *(undefined4 *)((int)in_ECX + 0x7a2) = 0;
    iVar3 = in_ECX[0x24a];
  }
  if (iVar3 != 0) {
    CRes::CancelRequest();
  }
  if (in_ECX[0x2b7] != 0) {
    CRes::CancelRequest();
  }
LAB_006be145:
  *(undefined4 *)((int)in_ECX + 0x79a) = 0;
  ExceptionList = pvStack_18;
  return;
}
```

## Callers

- 0x85B584 (not in a function)

## Callees

- 0x4428A0 CResHelper_CResCell_SetResRef
- 0x442990 CResHelper_CResBAH_SetResRef
- 0x77E370 CRes::CancelRequest
- 0x780C00 CUtil::UtilAssert
- 0x78A970 CResRef::CResRef
- 0x78ABB0 CResRef::operator==
- 0x7ADFF0 CVidCell::FrameSet
- 0x7AE290 CVidCell::SequenceSet
- 0x7BF7D0 CVidPalette::SetRange
- 0x7E7A54 strcmp
- 0x7FA83C CString_operator_plus
- 0x7FCC1A CString_Destruct
- 0x7FCE63 CString_Concat_With_CString_InPlace

## Notes

## Emulation

- `match0-g1-base-basic`: EQUAL(layout)
- `match0-g2-extend-left`: EQUAL(layout)
- `match0-other-base-g2`: EQUAL(layout)
- `match1-mirror-base`: EQUAL(layout)
- `match1-mirror-noextend`: EQUAL(layout)
- `match0-dir-eq-ext`: EQUAL(layout)
- `nomatch-cancel`: EQUAL(layout)
- `nomatch-cancel-mirror`: EQUAL(state,layout)
- `nomatch-nores`: EQUAL(layout)
- `nomatch-nores-idle`: EQUAL(layout)
- `assert-pp-null`: EQUAL
- `assert-colors-null-match`: EQUAL

Case module: tools/emu/cases/c6bdcb0.py

Clean-room fixture through tools/emu/equip_fixture.py: synthetic vtable slot
0x94 (virtual ClearColorEffects 21/20/16), the weapon-search loop over
m_weaponResRef[0..1] (strcmp/CStringCompare), the match arm (g1/g2 weapon
cells, m_nMeleeWeaponReady, m_weaponLeftHand, palette SetRange x7,
SequenceSet/FrameSet), the no-match/empty arms (CancelRequest over the four
g1/g2 weapon cells), and the two assert arms (pAttackProb NULL,
colorRangeValues NULL on a match).  MIRROR_BAM and direction vs
m_extendDirectionTest sweep both cell/sequence formulas.

nomatch-cancel-mirror (mirror=1, cancel_live=1) is the gate-proof set: exe
0x6be119 cmp ds:0x8F8E14,ebp / 0x6be11f jne 0x6be145 (and empty-arm twins
0x6bdd50/0x6bdd56) skip m_currentVidCellWeaponExtend=NULL + the g1/g2
extend CancelRequests under MIRROR_BAM.  It ran DIFF until ffc584322 gated
ours' teardown on !MIRROR_BAM -- but only after the arming bug below was
fixed; with cancel_obj bound to 0 the guards never let a CancelRequest
fire on either side and the gate was invisible (calls 3/3, the 0x4E2E20
lesson).  The resref concat difference (exe resRef[0] via 0x7fa83c char
overload at 0x6bde42/0x6bdeea/0x6bdfa2/0x6be04e vs ours' whole-CString
concat, fixed in 5ec86bf86) stays emu-invisible: both sides' CString
helpers are inline_ok stubs and SetRes is ret-1 faked, so no compared lane
sees the built CResRef. The callees are stand-ins that record their
receiver and arguments; what the function writes is compared byte by byte.
