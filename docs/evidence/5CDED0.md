---
address: 0x5CDED0
name: CInfinity::GetSegmentPoints
oracle_case: tools/emu/cases/c5cded0.py
kind: trace
ghidra_version: 12.1.4
---

# 0x5CDED0 CInfinity::GetSegmentPoints

## Decompiled (Ghidra)

```c
int CInfinity::GetSegmentPoints(undefined4 *param_1,int param_2,int param_3,int param_4,int param_5)

{
  int iVar1;
  undefined4 uVar2;
  int iVar3;
  int iVar4;
  undefined4 local_8;
  
  local_8 = 1;
  iVar3 = param_5;
  iVar4 = param_2;
  if (param_5 < param_3) {
    iVar3 = param_3;
    iVar4 = param_4;
    param_4 = param_2;
    param_3 = param_5;
  }
  param_4 = param_4 - iVar4;
  iVar3 = iVar3 - param_3;
  if (param_4 < 0) {
    param_4 = -param_4;
    local_8 = 0xffffffff;
  }
  if (param_4 <= iVar3) {
    iVar1 = iVar3 / 10 + 2;
    uVar2 = operator_new(iVar1 * 8);
    *param_1 = uVar2;
    GetPointsOctant1(uVar2,iVar4,param_3,param_4,iVar3,local_8);
    return iVar1;
  }
  iVar1 = param_4 / 10 + 2;
  uVar2 = operator_new(iVar1 * 8);
  *param_1 = uVar2;
  GetPointsOctant0(uVar2,iVar4,param_3,param_4,iVar3,local_8);
  return iVar1;
}
```

## Callers

- 0x5CFB40 CInfinity::RenderLightning (call at 0x5CFCA8)
- 0x5CFB40 CInfinity::RenderLightning (call at 0x5CFCC4)
- 0x5CFB40 CInfinity::RenderLightning (call at 0x5CFCDC)
- 0x5CFB40 CInfinity::RenderLightning (call at 0x5CFCFC)

## Callees

- 0x5CEA70 CInfinity::GetPointsOctant0
- 0x5CEB90 CInfinity::GetPointsOctant1
- 0x7FC95B operator_new

## Notes

Ours (src/CInfinity.cpp `// 0x5CDED0`) matches term-for-term; case
tools/emu/cases/c5cded0.py, 8 sets, all EQUAL on a clean build.  Fixture
drives the four int args (a2..a5 = nEndX/nEndY/nStartX/nStartY) plus a
ppPoints ref block; `this` is never dereferenced; the octant walkers are
stubbed thiscall nargs 6 pop 24 with raw arg compare (their six stack
args ARE the check), operator new[] 0x7FC95B stubbed bump_new with the
size arg compared raw (pins count*8; ours names ??_U@YAPAXI@Z).

- Swap: exe `cmp a3, a5; jle` at 0x5CDEDF — branch A (a3 > a5) shifts
  the register roles instead of swapping memory; net effect is the same
  pair swap ours writes out.  Sets A/E/F take branch A, rest branch B.
- Dispatch: `cmp nDx, nDy; jle` 0x5CDF1B — strict > is Octant0, equal
  falls to Octant1 (set D pins dx == dy -> Octant1).
- Count: divide-by-10 is the 0x66666667 imul + `sar edx,2` + sign
  fixup (`shr eax,0x1f; lea edx,[edx+eax+2]`) at 0x5CDF22-0x5CDF30,
  i.e. plain C `n/10 + 2`; set G pins nDx=9 -> count 2, 16-byte alloc.
- nDx < 0 negated with xdir flag -1 at 0x5CDF0F-0x5CDF11 (sets C/F/H).
- Octant call args (buffer, ebp, edi, esi=nDx, ebx=nDy, flag) via the
  push sequence 0x5CDF4C-0x5CDF55: (ebp, edi) = branch B (a2, a3) /
  branch A (a4, a5) = ours' post-swap (nEndX, nEndY); `*ppPoints =
  buffer` store at 0x5CDF56/0x5CDF9F.
- Return value: the exe keeps the count in the dead a4 arg slot
  (0x5CDF38) and returns it from there (0x5CDF5D); ours uses a local —
  caller-invisible, eax compared equal.

## Emulation

- `A-octant0-plain`: EQUAL
- `B-octant1-swap`: EQUAL
- `C-neg-dx`: EQUAL
- `D-equal-boundary`: EQUAL
- `E-swap-octant0`: EQUAL
- `F-swap-neg-dx`: EQUAL
- `G-div-truncation`: EQUAL
- `H-octant1-negdx`: EQUAL

Case module: tools/emu/cases/c5cded0.py
