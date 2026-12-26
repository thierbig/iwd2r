---
address: 0x5CECD0
name: CInfinity::OutlinePoly
oracle_case: tools/emu/cases/c5cecd0.py
kind: trace
ghidra_version: 12.1.4
---

# 0x5CECD0 CInfinity::OutlinePoly

## Decompiled (Ghidra)

```c
uint CInfinity::OutlinePoly(uint param_1,undefined4 param_2,int *param_3,undefined4 param_4)

{
  int *piVar1;
  int iVar2;
  int *piVar3;
  undefined4 uVar4;
  uint uVar5;
  int in_ECX;
  int iVar6;
  int local_18;
  int local_14;
  int local_10;
  int local_c;
  int local_8;
  int local_4;
  
  piVar3 = param_3;
  if ((param_1 != 0) && (1 < (short)param_2)) {
    iVar2 = *(int *)(in_ECX + 0x4c);
    local_18 = *(int *)(in_ECX + 0x90) - *(int *)(in_ECX + 0x48);
    piVar1 = param_3 + 3;
    local_14 = *(int *)(in_ECX + 0x94) - iVar2;
    param_3 = (int *)(*(int *)(in_ECX + 0x54) + -1);
    if (*piVar1 - local_14 <= (int)param_3) {
      param_3 = (int *)(*piVar1 - local_14);
    }
    iVar6 = *(int *)(in_ECX + 0x50) + -1;
    local_8 = piVar3[2] - local_18;
    if (iVar6 < piVar3[2] - local_18) {
      local_8 = iVar6;
    }
    local_c = piVar3[1] - local_14;
    if (piVar3[1] - local_14 < iVar2) {
      local_c = iVar2;
    }
    local_10 = *(int *)(in_ECX + 0x48);
    if (*(int *)(in_ECX + 0x48) <= *piVar3 - local_18) {
      local_10 = *piVar3 - local_18;
    }
    local_4 = (int)param_3;
    uVar4 = CVidMode::ApplyFadeAmount(param_4);
    uVar4 = CVidMode::ApplyBrightnessContrast(uVar4);
    uVar5 = (**(code **)(**(int **)(in_ECX + 0x1c) + 0xb0))
                      (param_1,param_2,&local_10,uVar4,&local_18);
    return uVar5;
  }
  return param_1 & 0xffffff00;
}
```

## Callers

- 0x47F580 CGameContainer::Render (call at 0x47FB76)
- 0x47F580 CGameContainer::Render (call at 0x47FD52)
- 0x47F580 CGameContainer::Render (call at 0x47FDF2)
- 0x488B30 CGameDoor::Render (call at 0x488CA3)
- 0x488B30 CGameDoor::Render (call at 0x488D34)
- 0x488B30 CGameDoor::Render (call at 0x488E76)
- 0x488B30 CGameDoor::Render (call at 0x488F1C)
- 0x488B30 CGameDoor::Render (call at 0x48929D)
- 0x4CFA60 CGameTrigger::Render (call at 0x4CFC10)

## Callees

- 0x795E00 CVidMode::ApplyBrightnessContrast
- 0x795FB0 CVidMode::ApplyFadeAmount

## Notes

Emulation trace (`python3 -I tools/oracle.py emu 0x5CECD0 --build --write-evidence`,
clean MSVC build): 7 sets, all EQUAL(layout) — 0 DIFF, 0 ERROR.

Fixture: rViewPort (10,20,640,480), nCurrentX/Y (10,20) (ptOffset 0,0
unless the set scrolls), poly {(5,7),(11,13),(23,29)} in a value cell
(so the NULL set pushes 0), colour 0x1E2F3C4D. Fade/Brightness are
compared stubs at the real addresses both sides with sentinel rets
0x13579BDF -> 0x2468ACE0 chaining into the virtual call's colour arg;
the virtual CVidMode::OutlinePoly is an `iat` stub planted at
synthetic-vtable slot +0xB0 (same slot both sides: exe 0x5CEDAF
`call [edx+0xb0]`, ours build 0x65d549 `call [edx+0xb0]`), 5 stack
args, ret 1. Members rViewPort/nCurrentX/nCurrentY/pVidMode and the
warp-chain offsets (exe 0x3C4/4; ours CChitin::pActiveEngine /
CWarp::pVidMode live from the PDB) are resolved per side.

- s1-poly-null: pPoly NULL -> guard exit, FALSE, zero calls.
- s2-nvert-1: nVertices 1 < 2 -> guard exit (exe reads only the low
  word of the arg home; 1 keeps word == dword).
- s3-min-verts: nVertices 2, clip == viewport: right/bottom mins take
  the viewport-1 terms (639/479).
- s4-scrolled: curr (17,29): ptOffset (7,9) shifts every clip term;
  mins take the clip side (633/471).
- s5-clip-beyond: clip far past the viewport: mins clamp to
  vp.right-1/vp.bottom-1, maxes keep vp.left/top.
- s6-clip-inside: clip (100,100,300,200) inside: all four surface
  terms come from the clip.
- s7-negative-offset: curr (3,20): negative ptOffset.x, the left max
  takes the clip term.

EQUAL(layout) because the synthetic vtable/warp blocks sit at
different per-side addresses; the write sequences, the compared
fade/bri/virtual-call argument records (this, rSurface, ptOffset
content-deref'd; nVertices, colour raw), return value (u8 — the exe
guard exit zeroes only AL while ours returns full FALSE) and final
state all match.

## Emulation

- `s1-poly-null`: EQUAL(layout)
- `s2-nvert-1`: EQUAL(layout)
- `s3-min-verts`: EQUAL(layout)
- `s4-scrolled`: EQUAL(layout)
- `s5-clip-beyond`: EQUAL(layout)
- `s6-clip-inside`: EQUAL(layout)
- `s7-negative-offset`: EQUAL(layout)

Case module: tools/emu/cases/c5cecd0.py
