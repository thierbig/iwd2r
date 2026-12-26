---
address: 0x6DFBB0
name: CGameAnimationTypeCharacterOld::SetSequence
kind: trace
trace_source: emu c6dfbb0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:e1afa6b7b00020c7f459d4518ef36c7b3d6ac56a3075cb75339c45ad1afd2ca1 at:505de67ec240 sets=61 equal=61
parity_waiver: "asm 2026-12-21 pr364-parity: the two flagged callees are spellings, not missing game calls: _rand (0x7E8160) is the CRT rand import the port spells rand() at src/CGameAnimationTypeCharacterOld.cpp:2834 and :2863 (precedent 5CEA70.md); CUtil::UtilAssert (0x780C00) is the UTIL_ASSERT macro at src/CGameAnimationTypeCharacterOld.cpp:2850, :2879 and :2960 (src/CUtil.h:29, the 0x471630/5AF160 macro family; the :2960 assertion expression is also the exe string 0x8B6DDC the strings column lists). Every named game callee is matched; emu c6dfbb0 is 61/61 EQUAL."
ghidra_version: 12.1.4
---

# 0x6DFBB0 CGameAnimationTypeCharacterOld::SetSequence

## Decompiled (Ghidra)

```c
undefined4 CGameAnimationTypeCharacterOld::SetSequence(short param_1)

{
  uint uVar1;
  undefined2 extraout_var;
  undefined2 extraout_var_00;
  undefined2 extraout_var_01;
  undefined2 extraout_var_02;
  undefined2 uVar2;
  ushort uVar3;
  int *in_ECX;
  int iVar4;
  bool bVar5;
  undefined4 uVar6;
  char *pcVar7;
  
  bVar5 = false;
  in_ECX[0xd27] = 1;
  in_ECX[0xd28] = 1;
  uVar3 = *(ushort *)((int)in_ECX + 0x349a) & 0xfe;
  switch(param_1) {
  case 1:
  case 5:
  case 0x11:
    in_ECX[0x105] = (int)(in_ECX + 0x107);
    in_ECX[0x106] = (int)in_ECX + 0x4f6;
    in_ECX[0xa96] = (int)(in_ECX + 0xa98);
    in_ECX[0xa97] = (int)in_ECX + 0x2b3a;
    in_ECX[0xd27] = 0;
    in_ECX[0xd28] = 0;
switchD_006dfee5_caseD_3:
    *(undefined2 *)(in_ECX + 0xd26) = 6;
    break;
  case 2:
    in_ECX[0x106] = (int)in_ECX + 0x85e;
    in_ECX[0x105] = (int)(in_ECX + 0x1e1);
    in_ECX[0xa96] = (int)(in_ECX + 0xb72);
    in_ECX[0xa97] = (int)in_ECX + 0x2ea2;
    in_ECX[0xd27] = 0;
    if (in_ECX[0x7fb] != 0) {
      in_ECX[0x7fc] = (int)(in_ECX + 0x8d8);
      in_ECX[0x7fd] = (int)in_ECX + 0x243a;
    }
    uVar1 = _rand();
    uVar1 = uVar1 & 0x80000003;
    if ((int)uVar1 < 0) {
      uVar1 = (uVar1 - 1 | 0xfffffffc) + 1;
    }
    switch(uVar1) {
    case 0:
      *(undefined2 *)(in_ECX + 0xd26) = 1;
      break;
    case 1:
      *(undefined2 *)(in_ECX + 0xd26) = 3;
      break;
    case 2:
      goto switchD_006dfe43_caseD_2;
    case 3:
      goto switchD_006dfe43_caseD_3;
    default:
      pcVar7 = s_FALSE_008a636c;
      uVar6 = 0x5e39;
      goto LAB_006e02d2;
    }
    break;
  case 3:
    in_ECX[0x106] = (int)in_ECX + 0x85e;
    in_ECX[0x105] = (int)(in_ECX + 0x1e1);
    in_ECX[0xa96] = (int)(in_ECX + 0xb72);
    in_ECX[0xa97] = (int)in_ECX + 0x2ea2;
    in_ECX[0xd27] = 0;
    if (in_ECX[0x7fb] != 0) {
      in_ECX[0x7fc] = (int)(in_ECX + 0x8d8);
      in_ECX[0x7fd] = (int)in_ECX + 0x243a;
    }
    uVar1 = _rand();
    uVar1 = uVar1 & 0x80000003;
    if ((int)uVar1 < 0) {
      uVar1 = (uVar1 - 1 | 0xfffffffc) + 1;
    }
    switch(uVar1) {
    case 0:
      goto switchD_006dfee5_caseD_0;
    case 1:
      *(undefined2 *)(in_ECX + 0xd26) = 2;
      break;
    case 2:
      *(undefined2 *)(in_ECX + 0xd26) = 4;
      break;
    case 3:
      goto switchD_006dfee5_caseD_3;
    default:
      pcVar7 = s_FALSE_008a636c;
      uVar6 = 0x5e5b;
      goto LAB_006e02d2;
    }
    break;
  case 4:
    in_ECX[0x106] = (int)in_ECX + 0x4f6;
    in_ECX[0x105] = (int)(in_ECX + 0x107);
    in_ECX[0xa96] = (int)(in_ECX + 0xa98);
    in_ECX[0xa97] = (int)in_ECX + 0x2b3a;
    if (in_ECX[0x39f] != 0) {
      in_ECX[0x3a0] = (int)(in_ECX + 0x3a2);
      in_ECX[0x3a1] = (int)in_ECX + 0xf62;
    }
    if (in_ECX[0x5cd] != 0) {
      in_ECX[0x5ce] = (int)(in_ECX + 0x5d0);
      in_ECX[0x5cf] = (int)in_ECX + 0x181a;
    }
    if (in_ECX[0x7fb] != 0) {
      in_ECX[0x7fc] = (int)(in_ECX + 0x7fe);
      in_ECX[0x7fd] = (int)in_ECX + 0x20d2;
    }
switchD_006dfe43_caseD_2:
    *(undefined2 *)(in_ECX + 0xd26) = 5;
    break;
  case 6:
    if (((short)in_ECX[0xd26] != 2) || ((int *)in_ECX[0x105] != in_ECX + 0x107)) {
      bVar5 = true;
    }
    in_ECX[0x106] = (int)in_ECX + 0x4f6;
    in_ECX[0xa97] = (int)in_ECX + 0x2b3a;
    in_ECX[0x105] = (int)(in_ECX + 0x107);
    in_ECX[0xa96] = (int)(in_ECX + 0xa98);
    if (in_ECX[0x39f] != 0) {
      in_ECX[0x3a0] = (int)(in_ECX + 0x3a2);
      in_ECX[0x3a1] = (int)in_ECX + 0xf62;
    }
    if (in_ECX[0x5cd] != 0) {
      in_ECX[0x5ce] = (int)(in_ECX + 0x5d0);
      in_ECX[0x5cf] = (int)in_ECX + 0x181a;
    }
    if (in_ECX[0x7fb] != 0) {
      in_ECX[0x7fc] = (int)(in_ECX + 0x7fe);
      in_ECX[0x7fd] = (int)in_ECX + 0x20d2;
    }
    *(undefined2 *)(in_ECX + 0xd26) = 2;
    break;
  case 8:
    in_ECX[0x106] = (int)in_ECX + 0xa12;
    in_ECX[0xa97] = (int)in_ECX + 0x3056;
    in_ECX[0x105] = (int)(in_ECX + 0x24e);
    in_ECX[0xa96] = (int)(in_ECX + 0xbdf);
    if (in_ECX[0x39f] != 0) {
      in_ECX[0x3a0] = (int)(in_ECX + 0x47c);
      in_ECX[0x3a1] = (int)in_ECX + 0x12ca;
    }
    if (in_ECX[0x5cd] != 0) {
      in_ECX[0x5ce] = (int)(in_ECX + 0x6aa);
      in_ECX[0x5cf] = (int)in_ECX + 0x1b82;
    }
    if (in_ECX[0x7fb] != 0) {
      in_ECX[0x7fc] = (int)(in_ECX + 0x945);
      in_ECX[0x7fd] = (int)in_ECX + 0x25ee;
    }
    if ((char)in_ECX[0xd2c] == '\x03') {
      *(undefined2 *)(in_ECX + 0xd26) = 1;
      break;
    }
switchD_006dfee5_caseD_0:
    *(undefined2 *)(in_ECX + 0xd26) = 0;
    break;
  case 9:
    in_ECX[0x105] = (int)(in_ECX + 0x107);
    in_ECX[0x106] = (int)in_ECX + 0x4f6;
    in_ECX[0xa96] = (int)(in_ECX + 0xa98);
    in_ECX[0xa97] = (int)in_ECX + 0x2b3a;
    in_ECX[0xd27] = 0;
    in_ECX[0xd28] = 0;
switchD_006dfe43_caseD_3:
    *(undefined2 *)(in_ECX + 0xd26) = 7;
    break;
  case 10:
    in_ECX[0x105] = (int)(in_ECX + 0x107);
    *(undefined2 *)(in_ECX + 0xd26) = 0;
    uVar3 = *(ushort *)((int)in_ECX + 0x349a);
    break;
  case 0xb:
    in_ECX[0x106] = (int)in_ECX + 0xa12;
    in_ECX[0x105] = (int)(in_ECX + 0x24e);
    in_ECX[0xa96] = (int)(in_ECX + 0xbdf);
    in_ECX[0xa97] = (int)in_ECX + 0x3056;
    if (in_ECX[0x39f] != 0) {
      in_ECX[0x3a0] = (int)(in_ECX + 0x47c);
      in_ECX[0x3a1] = (int)in_ECX + 0x12ca;
    }
    if (in_ECX[0x5cd] != 0) {
      in_ECX[0x5ce] = (int)(in_ECX + 0x6aa);
      in_ECX[0x5cf] = (int)in_ECX + 0x1b82;
    }
    if (in_ECX[0x7fb] != 0) {
      in_ECX[0x7fc] = (int)(in_ECX + 0x945);
      in_ECX[0x7fd] = (int)in_ECX + 0x25ee;
    }
    *(undefined2 *)(in_ECX + 0xd26) = 0;
    param_1 = 0;
    break;
  case 0xc:
    in_ECX[0x105] = (int)(in_ECX + 699);
    in_ECX[0xa97] = (int)in_ECX + 0x320a;
    in_ECX[0x106] = (int)in_ECX + 0xbc6;
    in_ECX[0xa96] = (int)(in_ECX + 0xc4c);
    if (in_ECX[0x39f] != 0) {
      in_ECX[0x3a0] = (int)(in_ECX + 0x4e9);
      in_ECX[0x3a1] = (int)in_ECX + 0x147e;
    }
    if (in_ECX[0x5cd] != 0) {
      in_ECX[0x5ce] = (int)(in_ECX + 0x717);
      in_ECX[0x5cf] = (int)in_ECX + 0x1d36;
    }
    if (in_ECX[0x7fb] != 0) {
      in_ECX[0x7fc] = (int)(in_ECX + 0x9b2);
      in_ECX[0x7fd] = (int)in_ECX + 0x27a2;
    }
    *(undefined2 *)(in_ECX + 0xd26) = 0;
    param_1 = 0;
    break;
  case 0xd:
    in_ECX[0xa96] = (int)(in_ECX + 0xcb9);
    in_ECX[0x105] = (int)(in_ECX + 0x328);
    in_ECX[0x106] = (int)in_ECX + 0xd7a;
    in_ECX[0xa97] = (int)in_ECX + 0x33be;
    if (in_ECX[0x39f] != 0) {
      in_ECX[0x3a0] = (int)(in_ECX + 0x556);
      in_ECX[0x3a1] = (int)in_ECX + 0x1632;
    }
    if (in_ECX[0x5cd] != 0) {
      in_ECX[0x5ce] = (int)(in_ECX + 0x784);
      in_ECX[0x5cf] = (int)in_ECX + 0x1eea;
    }
    if (in_ECX[0x7fb] != 0) {
      in_ECX[0x7fc] = (int)(in_ECX + 0xa1f);
      in_ECX[0x7fd] = (int)in_ECX + 0x2956;
    }
    *(undefined2 *)(in_ECX + 0xd26) = 0;
    param_1 = 0;
    break;
  case 0xe:
  case 0xf:
    param_1 = 7;
  case 7:
    in_ECX[0x105] = (int)(in_ECX + 0x107);
    in_ECX[0xa96] = (int)(in_ECX + 0xa98);
    in_ECX[0x106] = (int)in_ECX + 0x4f6;
    in_ECX[0xa97] = (int)in_ECX + 0x2b3a;
    if (in_ECX[0x39f] != 0) {
      in_ECX[0x3a0] = (int)(in_ECX + 0x3a2);
      in_ECX[0x3a1] = (int)in_ECX + 0xf62;
    }
    if (in_ECX[0x7fb] != 0) {
      in_ECX[0x7fc] = (int)(in_ECX + 0x7fe);
      in_ECX[0x7fd] = (int)in_ECX + 0x20d2;
    }
    if ((*(byte *)(in_ECX + 0xd2c) & 0xe0) == 0) {
      bVar5 = (short)in_ECX[0xd26] != 1;
      *(undefined2 *)(in_ECX + 0xd26) = 1;
      if (in_ECX[0x5cd] != 0) {
        in_ECX[0x5ce] = (int)(in_ECX + 0x5d0);
        in_ECX[0x5cf] = (int)in_ECX + 0x181a;
      }
    }
    else {
      bVar5 = (short)in_ECX[0xd26] != 3;
      *(undefined2 *)(in_ECX + 0xd26) = 3;
      if (in_ECX[0x5cd] != 0) {
        pcVar7 = s_m_currentVidCellShield____NULL_008b6ddc;
        uVar6 = 0x5ebf;
LAB_006e02d2:
        CUtil::UtilAssert(uVar6,s_C__Projects_Icewind2_src_Baldur__008b6234,pcVar7,0);
      }
    }
    break;
  default:
    pcVar7 = s_FALSE_008a636c;
    uVar6 = 0x5f01;
    goto LAB_006e02d2;
  }
  (**(code **)(*in_ECX + 0xc))(uVar3);
  if (bVar5) {
    uVar1 = CVidCell::GetSequenceLength(*(undefined2 *)(in_ECX[0x104] + 0xc6),0);
    if ((uVar1 & 0xff) == 0) {
      iVar4 = 0;
    }
    else {
      iVar4 = _rand();
      iVar4 = iVar4 % (int)(uVar1 & 0xff);
    }
  }
  else {
    iVar4 = 0;
  }
  CVidCell::FrameSet(iVar4);
  CVidCell::FrameSet(iVar4);
  uVar2 = extraout_var;
  if (in_ECX[0xd27] != 0) {
    pcVar7 = (char *)0x0;
    if (((in_ECX[0x39f] != 0) && (pcVar7 = (char *)CResRef::GetResRef(), pcVar7 != (char *)0x0)) &&
       (*pcVar7 != '\0')) {
      pcVar7 = (char *)CVidCell::FrameSet(iVar4);
    }
    uVar2 = (undefined2)((uint)pcVar7 >> 0x10);
    if (in_ECX[0x5cd] != 0) {
      CVidCell::FrameSet(iVar4);
      uVar2 = extraout_var_00;
    }
  }
  if ((in_ECX[0xd28] != 0) && (in_ECX[0x7fb] != 0)) {
    CVidCell::FrameSet(iVar4);
    uVar2 = extraout_var_01;
  }
  if (param_1 == 1) {
    (**(code **)(*in_ECX + 0x8c))();
    uVar2 = extraout_var_02;
  }
  return CONCAT22(uVar2,param_1);
}
```

## Callers

- 0x85B964 (not in a function)

## Callees

- 0x780C00 CUtil::UtilAssert
- 0x78AA20 CResRef::GetResRef
- 0x7ADAE0 CVidCell::GetSequenceLength
- 0x7ADFF0 CVidCell::FrameSet
- 0x7E8160 _rand

## Notes

- Emu case `c6dfbb0.py`: 61 sets.  Switch: 1/5/17 -> g1 + shadow, render flags 0, seq6; 2/3 -> ca + shadow, renderWeapons 0, helmet ca pair when present, rand()%4 selects 1/3/5/7 or 0/2/4/6; 4 -> g1 + shadow + gear, seq5; 6 -> g1 + shadow + gear, seq2 (cond bamseq!=2 || base!=&g1); 7/14/15 -> 7, g1 + shadow + weapon/helmet gear; weaponCode & 0xE0 == 0: g1 shield pair if present, seq1 (cond bamseq!=1), else seq3 (cond bamseq!=3) with UTIL_ASSERT(m_currentVidCellShield == NULL) arm; 8 -> a1 + shadow + gear, seq = weaponCode==3 ? 1 : 0; 9 -> g1 + shadow, render flags 0, seq7; 10 -> g1 base only, seq0; 11/12/13 -> a1/a2/a3 + shadow + gear, seq0 return 0; default asserts line 24321.  Tail virtual ChangeDirection (slot 0xC, exe 0x6D4A30), random frame via GetSequenceLength/rand, FrameSet body, FrameSet shadow, if renderWeapons: weapon FrameSet when weapon != NULL && IsValid (exe 0x78AA20 / ours CResRef::IsValid with vstr 'A'), and shield FrameSet when shield != NULL; if renderHelmet && helmet != NULL: helmet FrameSet; virtual DecrementFrame (slot 0x8C, exe 0x6DD940) for returned 1.  FINDINGS FIXED: (a) ChangeDirection argument: exe preloads (BYTE)m_currentBamDirection & 0xFE for every arm except case 10 (raw low word via EAX 0x6E02B5); our port passed raw direction for all arms -- odd-direction probes for seq4 and seq10 now pass; (b) the exe tail calls FrameSet on m_currentVidCellShield inside the renderWeapons gate (0x6E0361), missing from our port; (c) our case 7/14/15 wrote the g1 shield base/extend pair twice when weaponCode&0xE0==0 (duplicate block before the weaponCode test; exe writes only once, 0x6E0154); removed.

## Emulation

- `s01-g1seq6`: EQUAL(state,layout)
- `s05-g1seq6`: EQUAL(state,layout)
- `s17-g1seq6`: EQUAL(state,layout)
- `s02-rand0`: EQUAL(state,layout)
- `s02-rand1`: EQUAL(state,layout)
- `s02-rand2`: EQUAL(state,layout)
- `s02-rand3`: EQUAL(state,layout)
- `s02-rand3-helmet-null`: EQUAL(state,layout)
- `s03-rand0`: EQUAL(state,layout)
- `s03-rand1`: EQUAL(state,layout)
- `s03-rand2`: EQUAL(state,layout)
- `s03-rand3`: EQUAL(state,layout)
- `s03-rand2-helmet-null`: EQUAL(state,layout)
- `s04-all-present`: EQUAL(state,layout)
- `s04-all-null`: EQUAL(state,layout)
- `s04-mixed`: EQUAL(state,layout)
- `s06-clean-len5`: EQUAL(state,layout)
- `s06-dirty-len5`: EQUAL(state,layout)
- `s06-dirty-len0`: EQUAL(state,layout)
- `s06-clean-all-null`: EQUAL(state,layout)
- `s07-low-clean-len5`: EQUAL(state,layout)
- `s07-low-dirty-len5`: EQUAL(state,layout)
- `s07-low-dirty-len0`: EQUAL(state,layout)
- `s07-low-all-null`: EQUAL(state,layout)
- `s07-low-shield-null`: EQUAL(state,layout)
- `s14-low-clean-len5`: EQUAL(state,layout)
- `s14-low-dirty-len5`: EQUAL(state,layout)
- `s14-low-dirty-len0`: EQUAL(state,layout)
- `s14-low-all-null`: EQUAL(state,layout)
- `s14-low-shield-null`: EQUAL(state,layout)
- `s15-low-clean-len5`: EQUAL(state,layout)
- `s15-low-dirty-len5`: EQUAL(state,layout)
- `s15-low-dirty-len0`: EQUAL(state,layout)
- `s15-low-all-null`: EQUAL(state,layout)
- `s15-low-shield-null`: EQUAL(state,layout)
- `s07-high-clean`: EQUAL(state,layout)
- `s07-high-dirty`: EQUAL(state,layout)
- `s14-high`: EQUAL(state,layout)
- `s07-high-shield-present-assert`: EQUAL
- `s08-wcode3-seq1`: EQUAL(state,layout)
- `s08-wcode0-seq0`: EQUAL(state,layout)
- `s08-wcode3-all-null`: EQUAL(state,layout)
- `s09-g1seq7-rw0`: EQUAL(state,layout)
- `s09-wv-invalid`: EQUAL(state,layout)
- `s09-all-null`: EQUAL(state,layout)
- `s10-g1seq0`: EQUAL(layout)
- `s10-wv-invalid`: EQUAL(layout)
- `s10-all-null`: EQUAL(layout)
- `s11-all-present`: EQUAL(state,layout)
- `s11-all-null`: EQUAL(state,layout)
- `s12-all-present`: EQUAL(state,layout)
- `s12-all-null`: EQUAL(state,layout)
- `s13-all-present`: EQUAL(state,layout)
- `s13-all-null`: EQUAL(state,layout)
- `s11-wv-invalid`: EQUAL(state,layout)
- `d-zero`: EQUAL
- `d-16`: EQUAL
- `d-18`: EQUAL
- `d-neg`: EQUAL
- `odd-dir5-s04`: EQUAL(state,layout)
- `odd-dir5-s10`: EQUAL(layout)

Case module: tools/emu/cases/c6dfbb0.py
