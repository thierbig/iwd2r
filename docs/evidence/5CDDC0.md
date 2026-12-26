---
address: 0x5CDDC0
name: CInfinity::DrawHighlightRect
oracle_case: tools/emu/cases/c5cddc0.py
kind: trace
ghidra_version: 12.1.4
---

# 0x5CDDC0 CInfinity::DrawHighlightRect

## Decompiled (Ghidra)

```c
void CInfinity::DrawHighlightRect(int *param_1,undefined4 param_2)

{
  int iVar1;
  int iVar2;
  int iVar3;
  undefined4 uVar4;
  int in_ECX;
  int iVar5;
  undefined4 local_20;
  undefined4 local_1c;
  int local_18;
  int local_14;
  int local_10;
  int local_c;
  int local_8;
  int local_4;
  
  iVar1 = *param_1;
  iVar2 = param_1[1];
  iVar5 = param_1[2];
  iVar3 = param_1[3];
  CRect::NormalizeRect();
  local_10 = (*(int *)(in_ECX + 0x48) - *(int *)(in_ECX + 0x90)) + iVar1;
  local_c = (*(int *)(in_ECX + 0x4c) - *(int *)(in_ECX + 0x94)) + iVar2;
  iVar5 = iVar5 - iVar1;
  if (iVar5 < 1) {
    iVar5 = 1;
  }
  local_8 = iVar5 + local_10;
  iVar3 = iVar3 - iVar2;
  if (iVar3 < 1) {
    iVar3 = 1;
  }
  local_4 = iVar3 + local_c;
  uVar4 = CVidMode::ApplyFadeAmount(param_2);
  uVar4 = CVidMode::ApplyBrightnessContrast(uVar4);
  local_20 = *(undefined4 *)(in_ECX + 0x48);
  local_1c = *(undefined4 *)(in_ECX + 0x4c);
  local_18 = *(int *)(in_ECX + 0x50) + -1;
  local_14 = *(int *)(in_ECX + 0x54) + -1;
  (**(code **)(**(int **)(in_ECX + 0x1c) + 0xa8))(&local_10,0,&local_20,uVar4);
  return;
}
```

## Callers

- 0x477740 CGameArea::Render (call at 0x477C73)

## Callees

- 0x795E00 CVidMode::ApplyBrightnessContrast
- 0x795FB0 CVidMode::ApplyFadeAmount
- 0x802641 CRect::NormalizeRect

## Notes

Differential emu case tools/emu/cases/c5cddc0.py, 7 sets, 7 EQUAL(layout) on a
clean build. Fixture: c5cecd0 chain chassis (g_pChitin 0x8CF6D8 -> [+0x3C4] warp ->
[+4] pVidMode = the same vm block as this->pVidMode; synthetic vtable, DrawRect iat
stub at vt+0xA8 with arg_cstr deref of vm/&rActual/&rClip); fade 0x795FB0 and
brightness 0x795E00 compared stubs, sentinel rets FADE_RET=0x13579BDF ->
BRI_RET=0x2468ACE0 chained into the virtual colour arg; DRAW_RET=0x1234FEDC pins
the full-eax BOOL passthrough ('u32'). Members rViewPort/nCurrentX/nCurrentY/
pVidMode resolved per side through ctx['off'] (exe literals 0x48/0x4C/0x90/0x94/
0x1C; ours live from the PDB).

Sets: s1-default (rSquare == viewport, zero offset, -1 clip right/bottom);
s2-unnormalized (reversed corners -> NormalizeRect swap); s3-degenerate-width /
s4-degenerate-height (Width/Height 0 -> max(,1) -> left+1/top+1); s5-scrolled
(curr (17,29), offset shifts rActual); s6-offscreen (far negative square pins the
ABSENCE of clamping; bottom carries a 0x00 high byte so the &rActual cstr token
terminates on the rect's own byte 16 -- without it the all-0xFF rect made the
comparator read frame-local stack junk past the rect on ours' side, a fixture
artifact, not a code diff); s7-no-chain (chain unplanted: the exe re-loads the
chain twice and ours calls the null-guarded GetCurrentVideoMode twice, both sides
call the transforms with this=0 -- fade/bri stubs compare raw, the virtual tail
still fires via the planted member).

Known-shape notes recorded as matching: width (arg3) is DEAD in the exe (no read
of the [esp+C] home) and ours keeps the parameter unused; the exe builds
rActual/rClip as stack locals and passes &local, ours the same; the colour passes
through ApplyFadeAmount then ApplyBrightnessContrast on both sides. EQUAL(layout)
because the two sides lay the four rect locals at different frame offsets.

## Emulation

- `s1-default`: EQUAL(layout)
- `s2-unnormalized`: EQUAL(layout)
- `s3-degenerate-width`: EQUAL(layout)
- `s4-degenerate-height`: EQUAL(layout)
- `s5-scrolled`: EQUAL(layout)
- `s6-offscreen`: EQUAL(layout)
- `s7-no-chain`: EQUAL(layout)

Case module: tools/emu/cases/c5cddc0.py
