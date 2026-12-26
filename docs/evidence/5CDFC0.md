---
address: 0x5CDFC0
name: CInfinity::GetWorldCoordinates
oracle_case: tools/emu/cases/c5cdfc0.py
kind: trace
trace_source: emu c5cdfc0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:e61ed3339731c5a80c647ae2495d071f0fa808b12726dd198b0c231e6cae5b10 at:07258f2121301b8330d1b45b0f6c9db7bad93939 sets=5 equal=5
ghidra_version: 12.1.4
---

# 0x5CDFC0 CInfinity::GetWorldCoordinates

## Decompiled (Ghidra)

```c
void CInfinity::GetWorldCoordinates(int *param_1,int *param_2)

{
  int iVar1;
  int iVar2;
  int iVar3;
  int iVar4;
  int in_ECX;
  
  iVar1 = *param_2;
  if ((*(int *)(in_ECX + 0x48) <= iVar1) && (iVar1 <= *(int *)(in_ECX + 0x50))) {
    iVar2 = param_2[1];
    iVar3 = *(int *)(in_ECX + 0x4c);
    if ((iVar3 <= iVar2) && (iVar2 <= *(int *)(in_ECX + 0x54))) {
      iVar4 = *(int *)(in_ECX + 0x44);
      *param_1 = (*(int *)(in_ECX + 0x40) - *(int *)(in_ECX + 0x48)) + iVar1;
      param_1[1] = (iVar4 - iVar3) + iVar2;
      return;
    }
  }
  *param_1 = -1;
  param_1[1] = -1;
  return;
}
```

## Callers

- 0x46E3D0 CGameArea::AIUpdate (call at 0x46E4BC)
- 0x46E3D0 CGameArea::AIUpdate (call at 0x46E8A2)
- 0x475440 CGameArea::OnActionButtonDown (call at 0x475458)
- 0x475DC0 CGameArea::OnActionButtonUp (call at 0x475DD9)
- 0x4765C0 CGameArea::OnActionButtonDblClk (call at 0x47665B)
- 0x476680 CGameArea::OnFormationButtonDown (call at 0x4766AD)
- 0x476680 CGameArea::OnFormationButtonDown (call at 0x476748)
- 0x4767E0 CGameArea::OnFormationButtonUp (call at 0x4767F6)
- 0x476970 CGameArea::OnMouseMove (call at 0x4769CE)
- 0x476970 CGameArea::OnMouseMove (call at 0x476B75)
- 0x4ED2C0 FUN_004ed2c0 (call at 0x4ED30F)
- 0x6872D0 CScreenWorld::OnKeyDown (call at 0x6887BF)
- 0x6872D0 CScreenWorld::OnKeyDown (call at 0x68AA52)
- 0x6872D0 CScreenWorld::OnKeyDown (call at 0x68B6F4)

## Callees

None.

## Notes

Top-level sret thiscall: `ret 8`, hidden sret slot is arg0 (stack [esp+4]),
`&ptScreen` is arg1 ([esp+8]); the case wires `('out', out, 8, 'ref')` first so
the sret writes land in the compared `arg:out` lane and `'returns': 'ptr'`
compares EAX.

Exe shape (listing `/tmp/task113/5CDFC0.asm`): four signed compares against
rViewPort — x vs left 0x5CDFCC/CE (jge in), x vs right 0x5CDFD0/D3 (jle out),
y vs top 0x5CDFDD (jl out), y vs bottom 0x5CDFDF/E2 (jg out) — so right/bottom
are INCLUSIVE; hit computes 0x5CDFE4-F0 (`x + nNewX - left`,
`y + nNewY - top`), miss stores (-1,-1) at 0x5CE006/09.

Finding fixed pre-case (commit 11bff1db0): ours gated the map through
`CPoint::PtInRect` (compat/mfc_geometry.h:118 → user32!PtInRect),
right/bottom-EXCLUSIVE, and the emu run faulted on the unhooked user32 import
at ours+0x2a (the call marker that exposed it). Ours dropped the
(right, y) / (x, bottom) / (right, bottom) seam points the exe maps. Fix
inlines the inclusive compare mirroring the GetScreenCoordinates precedent
(its exe inline copy 0x5CEF63-78); compat/ untouched. Sets B-right-seam /
C-bottom-seam / D-corner-seam pin exactly those seam points, E-out the miss
arm.

5/5 EQUAL(state) after the fix (clean rebuild): out-lane sret words, EAX, and
rViewPort/nNewX/nNewY reads all match; no stubs (Callees: none).

## Emulation

- `A-mid`: EQUAL(state)
- `B-right-seam`: EQUAL(state)
- `C-bottom-seam`: EQUAL(state)
- `D-corner-seam`: EQUAL(state)
- `E-out`: EQUAL(state)

Case module: tools/emu/cases/c5cdfc0.py

