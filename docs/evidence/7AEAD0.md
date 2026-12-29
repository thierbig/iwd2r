---
address: 0x7AEAD0
name: CVidCell::Render
kind: trace
trace_source: emu c7aead0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:38979b746de02e74c35054778c0aabe4c0a4238f7229e9d746dd75056bf8157f at:02855b5b84d7 sets=6 equal=6
parity_waiver: "asm 2026-12-22 driver: CUtil::UtilAssert (0x780C00) is UTIL_ASSERT; GetNumSurfaces (0x7AEB4F) is called in that assert condition, inside the macro"
ghidra_version: 12.1.4
---

# 0x7AEAD0 CVidCell::Render

## Decompiled (Ghidra)

```c
int CVidCell::Render(int param_1,int param_2,int param_3,undefined4 param_4,int param_5,
                    undefined4 param_6,uint param_7,undefined4 param_8)

{
  int *piVar1;
  short sVar2;
  ushort *puVar3;
  undefined4 uVar4;
  int iVar5;
  int iVar6;
  int iVar7;
  int *in_ECX;
  int *piVar8;
  int yTop;
  int unaff_retaddr;
  undefined4 uStack_114;
  int iStack_110;
  int iStack_10c;
  int iStack_108;
  undefined4 uStack_104;
  tagRECT tStack_fc;
  tagRECT tStack_ec;
  undefined4 auStack_dc [4];
  undefined4 uStack_cc;
  undefined4 uStack_b8;
  undefined4 auStack_70 [20];
  undefined4 uStack_20;
  int iStack_8;
  int iStack_4;
  
  if (*(int *)(DAT_008cf6d8 + 0x91c) != 0) {
    iVar5 = Render3d(param_2,param_3,param_4,param_5,param_6,param_7 | 1,param_8,0);
    return iVar5;
  }
  iVar5 = CVidMode_GetNumSurfaces();
  if (param_1 < iVar5) {
    if (*(int *)(DAT_008cf6d8 + 0x3c4) == 0) {
      iVar5 = 0;
    }
    else {
      iVar5 = *(int *)(*(int *)(DAT_008cf6d8 + 0x3c4) + 4);
    }
    if (*(int *)(*(int *)(iVar5 + 0xa0) + param_1 * 4) != 0) goto LAB_007aeb9b;
  }
  CUtil::UtilAssert(0x811,s_C__Projects_Icewind2_src_chitin__008bac90,
                    s_nSurface_<_g_pChitin_>GetCurrent_008badc0,0);
LAB_007aeb9b:
  piVar1 = in_ECX + 1;
  if (in_ECX[1] == -1) {
    if (*(int *)(DAT_008cf6d8 + 0x3c4) == 0) {
      piVar8 = (int *)0x0;
    }
    else {
      piVar8 = *(int **)(*(int *)(DAT_008cf6d8 + 0x3c4) + 4);
    }
    iVar5 = (**(code **)(*piVar8 + 0xc4))(piVar1,param_7);
    if (iVar5 == 0) {
      return 0;
    }
  }
  if (*(int *)(DAT_008cf6d8 + 0x3c4) == 0) {
    iVar5 = 0;
  }
  else {
    iVar5 = *(int *)(*(int *)(DAT_008cf6d8 + 0x3c4) + 4);
  }
  piVar8 = *(int **)(*(int *)(iVar5 + 0xa0) + *piVar1 * 4);
  (**(code **)(*piVar8 + 0x40))(piVar8,8,&tStack_fc.top);
  if ((in_ECX[0x34] == 0) && (iVar5 = (**(code **)(*in_ECX + 0x18))(0), iVar5 == 0)) {
    return 0;
  }
  puVar3 = (ushort *)in_ECX[0x34];
  iVar5 = iStack_4 - (short)puVar3[2];
  yTop = unaff_retaddr - (short)puVar3[3];
  SetRect(&tStack_fc,0,0,(uint)*puVar3,(uint)puVar3[1]);
  SetRect(&tStack_ec,iVar5,yTop,(uint)*(ushort *)in_ECX[0x34] + iVar5,
          (uint)((ushort *)in_ECX[0x34])[1] + yTop);
  if (((param_7 & 2) == 0) && (((param_7 & 4) == 0 || (DAT_008bac8c == 0)))) {
    auStack_70[0] = 100;
    uStack_20 = uStack_104;
    if (*(int *)(DAT_008cf6d8 + 0x3c4) == 0) {
      iVar6 = 0;
    }
    else {
      iVar6 = *(int *)(*(int *)(DAT_008cf6d8 + 0x3c4) + 4);
    }
    CVidBlitter::Blt(*(undefined4 *)(*(int *)(iVar6 + 0xa0) + *piVar1 * 4),&tStack_fc,0,0,0x1000400,
                     auStack_70);
    if (*piVar1 == -1) {
      CUtil::UtilAssert(0x884,s_C__Projects_Icewind2_src_chitin__008bac90,
                        s_m_nFxSurface_____1_008afc18,0);
    }
    auStack_dc[0] = 0x6c;
    iVar6 = CVidMode::LockSurface(*piVar1,auStack_dc,&tStack_fc);
    if (iVar6 == 0) {
      CResCell::Release();
      return 0;
    }
    sVar2 = *(short *)(DAT_008cf6d8 + 0x7ea);
    uStack_114 = uStack_b8;
    if (sVar2 == 0x10) {
      iVar6 = sub_7AF1C0(uStack_b8,uStack_cc,param_7);
    }
    else if (sVar2 == 0x18) {
      iVar6 = sub_7CECD0(uStack_b8,uStack_cc,param_7);
    }
    else if (sVar2 == 0x20) {
      iVar6 = Blt8To32(uStack_b8,uStack_cc,param_7,0xff);
    }
    else {
      iVar6 = 0;
    }
  }
  else {
    if (*(int *)(DAT_008cf6d8 + 0x3c4) == 0) {
      iVar6 = 0;
    }
    else {
      iVar6 = *(int *)(*(int *)(DAT_008cf6d8 + 0x3c4) + 4);
    }
    BltBackGroundToFx(*(undefined4 *)(*(int *)(iVar6 + 0xa0) + iStack_8 * 4),&tStack_ec,param_1,
                      param_7);
    if (*piVar1 == -1) {
      CUtil::UtilAssert(0x840,s_C__Projects_Icewind2_src_chitin__008bac90,
                        s_m_nFxSurface_____1_008afc18,0);
    }
    auStack_dc[0] = 0x6c;
    iVar6 = CVidMode::LockSurface(*piVar1,auStack_dc,&tStack_fc);
    uVar4 = uStack_b8;
    if (iVar6 == 0) {
      CResCell::Release();
      return 0;
    }
    uStack_114 = uStack_b8;
    if ((param_7 & 4) == 0) {
      if (param_5 < 0) {
        CUtil::UtilAssert(0x861,s_C__Projects_Icewind2_src_chitin__008bac90,
                          s_nTransVal_>__0_008bad40,0);
      }
      sVar2 = *(short *)(DAT_008cf6d8 + 0x7ea);
      if (sVar2 == 0x10) {
        iVar6 = sub_7AFED0(uVar4,uStack_cc,param_7,param_5);
      }
      else if (sVar2 == 0x18) {
        iVar6 = sub_7CF8D0(uVar4,uStack_cc,param_7,param_5);
      }
      else if (sVar2 == 0x20) {
        iVar6 = sub_7D0950(uVar4,uStack_cc,param_7,param_5);
      }
      else {
        iVar6 = 0;
      }
    }
    else {
      sVar2 = *(short *)(DAT_008cf6d8 + 0x7ea);
      if (sVar2 == 0x10) {
        iVar6 = sub_7AF8A0(uStack_b8,uStack_cc,param_7);
      }
      else if (sVar2 == 0x18) {
        iVar6 = sub_7CF3F0(uStack_b8,uStack_cc,param_7);
      }
      else if (sVar2 == 0x20) {
        iVar6 = Blt8To32ClearShadow(uStack_b8,uStack_cc,param_7);
      }
      else {
        iVar6 = 0;
      }
    }
  }
  if ((param_2 != 0) && (0 < param_3)) {
    iStack_110 = param_3;
    do {
      iStack_10c = iVar5;
      iStack_108 = yTop;
      CVidPoly::FillPoly(uStack_114,uStack_cc,&tStack_fc,uStack_104,0,&iStack_10c);
      iStack_110 = iStack_110 + -1;
    } while (iStack_110 != 0);
  }
  CVidMode::UnLockSurface(in_ECX[1],uStack_b8);
  if (iVar6 != 0) {
    if (*(int *)(DAT_008cf6d8 + 0x3c4) == 0) {
      iVar7 = 0;
    }
    else {
      iVar7 = *(int *)(*(int *)(DAT_008cf6d8 + 0x3c4) + 4);
    }
    BltFromFX(*(undefined4 *)(*(int *)(iVar7 + 0xa0) + iStack_8 * 4),iVar5,yTop,param_1,param_7);
  }
  CResCell::Release();
  in_ECX[0x34] = 0;
  return iVar6;
}
```

## Callers

- 0x4E66E0 CIcon::RenderIcon (call at 0x4E6895)
- 0x4E66E0 CIcon::RenderIcon (call at 0x4E69A6)
- 0x4E66E0 CIcon::RenderIcon (call at 0x4E6A96)
- 0x4E66E0 CIcon::RenderIcon (call at 0x4E6C8C)
- 0x5950F0 CButtonArray_PostRender (call at 0x595355)
- 0x5950F0 CButtonArray_PostRender (call at 0x595662)
- 0x5950F0 CButtonArray_PostRender (call at 0x595714)
- 0x5F7340 CUIControlButtonCharacterFeatsCircle::Render (call at 0x5F7738)
- 0x6236B0 CUIControlButtonCharGenFeatsCircle::Render (call at 0x623ACA)
- 0x6331D0 CUIControlButtonInventoryRequesterItem::Render (call at 0x633486)
- 0x66E6A0 CUIControlButtonSpellbookSpellInfoIcon::Render (call at 0x66E96E)
- 0x6817A0 CUIControlButtonStoreStoreItem::Render (call at 0x681A64)
- 0x6817A0 CUIControlButtonStoreStoreItem::Render (call at 0x681AF6)
- 0x6817A0 CUIControlButtonStoreStoreItem::Render (call at 0x681C24)
- 0x6817A0 CUIControlButtonStoreStoreItem::Render (call at 0x681CA1)
- 0x6817A0 CUIControlButtonStoreStoreItem::Render (call at 0x681D49)
- 0x6822F0 CUIControlButtonStoreGroupItem::Render (call at 0x6825B4)
- 0x6822F0 CUIControlButtonStoreGroupItem::Render (call at 0x682646)
- 0x6822F0 CUIControlButtonStoreGroupItem::Render (call at 0x682774)
- 0x6822F0 CUIControlButtonStoreGroupItem::Render (call at 0x6827F1)
- 0x6822F0 CUIControlButtonStoreGroupItem::Render (call at 0x682899)
- 0x682D10 CUIControlButtonStoreStoreSpell::Render (call at 0x682FE8)
- 0x683F00 CUIControlButtonStoreRequesterItem::Render (call at 0x6841B6)
- 0x696140 CUIControlButtonWorldContainerSlot::Render (call at 0x696472)
- 0x696140 CUIControlButtonWorldContainerSlot::Render (call at 0x69650D)
- 0x696140 CUIControlButtonWorldContainerSlot::Render (call at 0x69660B)
- 0x696140 CUIControlButtonWorldContainerSlot::Render (call at 0x696686)
- 0x696140 CUIControlButtonWorldContainerSlot::Render (call at 0x696730)
- 0x6975E0 CUIControlButtonWorldContainerIcon::Render (call at 0x697788)
- 0x79FBA0 CVidInf::RenderPointerImage (call at 0x79FF3F)
- 0x62DDE0 CUIControlButtonInventorySlot::Render (call at 0x62E38F)
- 0x62DDE0 CUIControlButtonInventorySlot::Render (call at 0x62E43B)
- 0x62DDE0 CUIControlButtonInventorySlot::Render (call at 0x62E542)
- 0x62DDE0 CUIControlButtonInventorySlot::Render (call at 0x62E5CA)
- 0x62DDE0 CUIControlButtonInventorySlot::Render (call at 0x62E677)
- 0x633F10 FUN_00633f10 (call at 0x634227)
- 0x85DD4C (not in a function)
- 0x85E6FC (not in a function)

## Callees

- 0x11B USER32.DLL::SetRect
- 0x77F820 CResCell::Release
- 0x780C00 CUtil::UtilAssert
- 0x799F80 CVidMode_GetNumSurfaces
- 0x799FA0 CVidMode::LockSurface
- 0x79A820 CVidMode::UnLockSurface
- 0x7AF1C0 CVidCell::sub_7AF1C0
- 0x7AF8A0 CVidCell::sub_7AF8A0
- 0x7AFED0 CVidCell::sub_7AFED0
- 0x7B0490 CVidCell::BltBackGroundToFx
- 0x7B06E0 CVidCell::BltFromFX
- 0x7B6840 CVidBlitter::Blt
- 0x7C13A0 CVidPoly::FillPoly
- 0x7C4A90 CVidCell::Render3d
- 0x7CECD0 CVidCell::sub_7CECD0
- 0x7CF3F0 CVidCell::sub_7CF3F0
- 0x7CF8D0 CVidCell::sub_7CF8D0
- 0x7CFBC0 CVidCell::Blt8To32
- 0x7D0470 CVidCell::Blt8To32ClearShadow
- 0x7D0950 CVidCell::sub_7D0950

## Notes

Ours adds one line at the top of the body, the render API dispatch guard (src/render/api.h): with a backend installed it calls Backend::DrawCell (the cell, its current frame, (x, y), its palette, dwFlags, nTransVal; clip rClip) and returns when the backend handled it; with none, the classic renderer, render::Active() is null, the guard falls through and the rest of the body is the decompiled one, unchanged. A handled call returns render::CellHandled(*this), the body's own tail: when the frame is fetched it releases the resource and clears m_pFrame, so the demand count is what the body would leave.

Render task 5, fix round 1: the 32-bpp translucent call to sub_7D0950 passes the bytes it may write, CVidCell::SurfaceExtent(ddsd), the surface this body locked (its first row to the end of its last). Ours only: the original's helper writes past the frame on raw frames, and ours keeps those writes inside the locked surface (ruling P4-10; docs/evidence/7D0950.md).

Ours differs (2026-12-27, HD pack): src/render/ui_art.h lives through the body as `Cell`, which notes what the frame held and gives the pack's picture of the BAM frame to the finer frame at the end. Without an HD pack that has interface art it returns at its first test; the engine's own surfaces are only read, never written. Checked with a pack whose pictures are the game's own, four times as large: the presented screens are the same as without a pack.

## Emulation

- `base`: EQUAL
- `xy-probe`: EQUAL
- `blt-zero`: EQUAL
- `lockfail`: EQUAL
- `bpp-other`: EQUAL
- `assert-badsurf`: EQUAL

Case module: tools/emu/cases/c7aead0.py

thiscall, 8 stack args (INT nSurface, int x, int y, const CRect& rClip,
CVidPoly* pClipPoly, int nPolys, DWORD dwFlags, int nTransVal), int,
ret 0x20 (src/CVidCell.h line 57).  Evidence docs/evidence/7AEAD0.md /
ours src/CVidCell.cpp:873.


Shape: ours adds one line at the top of the body, the render-API
dispatch guard (src/CVidCell.cpp:876, exempted in the evidence front
matter); render::Active() stays 0 on ours' side, so the guard falls
through.  The base set plants m_nFxSurface (this+4, CVidImage base,
no vtable) to 0 so the GetFXSurface virtual arm is skipped, and
m_pFrame (this+0xD0) to a real FRAMEENTRY blob so GetFrame is skipped
and the centre arithmetic is driven for real: left = x - nCenterX,
top = y - nCenterY.  dwFlags 0 selects the plain arm.  The surface is
a real object with a fake vtable so the GetColorKey virtual
(DDCKEY_SRCBLT) fires on both sides; the color key is then the
COLORFILL fill colour through CVidBlitter::Blt, the cell blits
through Blt8To32 (bpp 0x20), and the composite goes out through
BltFromFX(pSurfaces[nSurface], left, top, rClip, dwFlags) -- the
recorded BltFromFX lane carries the left/top arithmetic proof.

Second read (Task 259): the whole listing (0x7AEAD0..0x7AF079) was
read against src/CVidCell.cpp:873, statement by statement, and is
the same everywhere.  Ticked off: the 3d arm (0x7AEAEB..0x7AEB39)
passing x, y, &rClip, pClipPoly, nPolys, dwFlags | 1, nTransVal, 0;
the nSurface assert (id 0x811); GetFXSurface (mode slot 0xC4, pushes
dwFlags and &m_nFxSurface; FALSE -> early FALSE); GetColorKey (slot
0x40); GetFrame (cell slot 0x18, bDemanded FALSE; the exe re-reads
m_pFrame after the call, 0x7AEC32); the two SetRects; the
translucent gate (bit 1, else bit 2 with TRANSLUCENT_SHADOWS_ON at
0x8BAC8C); the three paths (opaque: DDBLTFX fill + CVidBlitter::Blt,
assert 0x884; translucent: BltBackGroundToFx, assert 0x840; then
LockSurface, the bpp switch 0x10/0x18/0x20, shadow versus
nTransVal); the FillPoly loop (pClipPoly != 0 and nPolys > 0, this
+= 0x18 per poly); UnLockSurface; BltFromFX when bSuccess; Release;
the m_pFrame clear.  No src change.

28 new sets, written by hand: the 3d arm (return 1, return 0, all
eight arguments compared); GetFXSurface (success with the index
written 2, failure -> early FALSE, index 0); GetFrame (writes
m_pFrame, and failing twice); bpp 0x10 and 0x18 on the opaque, the
translucent and the shadow path; TRANSLUCENT_SHADOWS_ON off with flag
4 (opaque path); bits 1 and 2 together (shadow wins); an unhandled
bpp on the translucent path (FALSE, still unlocks and releases); a
LockSurface failure on each path; FillPoly with 1 poly, 3 polys with
the blit returning 0 (no BltFromFX), 0 and a negative count; 2 polys
on the 16bpp translucent path.  Jump targets reached 20 -> 35 of 47.

Carve-outs (documented, undriven):
- 32bpp translucent (0x7D0950) and 32bpp shadow (0x7D0470): ours
  passes the extra SurfaceExtent bound argument (ruling P4-10,
  docs/evidence/7D0950.md) -- a known intentional divergence.  The 16
  and 24 bpp blitters of the same family are stubs with the same
  arity on both sides here.
- ten arms for a NULL video mode (0x7AEB4B, 0x7AEB74, 0x7AEBC2,
  0x7AEBF3, 0x7AECE8, 0x7AED53, 0x7AEE01, 0x7AEE64, 0x7AEFDB,
  0x7AF004): the exe tests the mode pointer and returns 0, and the
  fall-through then reads [0+0xa0] -- a fault, never reached.  Ours
  keeps its NULL guards; not copied.
- the exe writes the color key into DDBLTFX at +0x50 while ours
  writes fx.dwFillColor; both DDBLTFX blobs are stack locals the
  stubbed Blt never dereferences, so the difference is unobservable
  here (row-14 evidence: scratch-stack writes are not strictly
  compared).

Kept restructure: the exe builds rSrc/rDest with two USER32 SetRect
IAT calls, ours uses inline CRect constructors (src/CVidCell.cpp:886).
The exe-only iat stub is inline_ok so the rects drop out of the
compared lane; the arithmetic itself is re-proven by the BltFromFX
args (left, top) and by the frame-table blob in final_state.

Stub plan: GetColorKey via the all-slots fake vtable (inline_ok --
the two sides disagree on the virtual's ABI: exe dispatches
[vptr+0x40] flat with this as explicit stack arg 0 / callee pops 12,
ours a plain thiscall -- so the lanes can't compare; rets_writes
fills DDCOLORKEY per side so the fill colour is deterministic);
LockSurface recorded with a 24-dword DDSURFACEDESC
fill so the lpSurface/lPitch values both blitters read are identical
(c7b0c80 pattern); Blt8To32 recorded and its ret is the flip lever
(blt-zero: ret 0 -> bSuccess FALSE -> no BltFromFX, early FALSE);
BltFromFX/Blt8To32 args fully compared; UtilAssert cdecl noreturn with
all args masked (per-image __LINE__/strings, c7af060 pattern).  bpp is
planted per side at g_pChitin+0x7ea, ours resolved as nested
(cVideo, m_nBpp) and asserted equal to the exe literal; m_nFxSurface
and m_pFrame ours offsets are asserted equal to the exe slots.
Second read: GetFXSurface (mode slot 0xC4) and GetFrame (cell slot
0x18, a Python action that writes m_pFrame through the side's own
offset and records the write) have stubs of their own behind the
all-slots fill; the 16/24 bpp blitters, Render3d, BltBackGroundToFx
and FillPoly are stubs on both sides; TRANSLUCENT_SHADOWS_ON is
resolved on ours' side as the class static (it is not in the map).

Sets cover: the six base sets (32bpp base, a second geometry with a
tight clip rect, blit failure, LockSurface failure, unknown bpp, the
nSurface >= GetNumSurfaces() UtilAssert, noreturn) and the 28 sets of
the second read above.  Expected EQUAL(state): outside the stack, the
m_nFxSurface, m_pFrame and surface-array cells are the witnesses. The callees are stand-ins that record their
receiver and arguments; what the function writes is compared byte by byte.
