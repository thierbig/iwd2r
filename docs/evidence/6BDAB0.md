---
address: 0x6BDAB0
name: CGameAnimationTypeMonsterLayered::CalculateGCBoundsRect
ghidra_version: 12.1.4
kind: trace
trace_source: emu c6bdab0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:2f2e7e934e3467d897f54becfcd333beb204df5e86a6a14fc9781d2f76979ab9 at:5fbd1a43fda1 sets=7 equal=7
---

# 0x6BDAB0 CGameAnimationTypeMonsterLayered::CalculateGCBoundsRect

## Decompiled (Ghidra)

```c
void CGameAnimationTypeMonsterLayered::CalculateGCBoundsRect
               (int *param_1,int *param_2,int *param_3,int param_4,int param_5,int param_6)

{
  int in_ECX;
  int iVar1;
  
  if ((DAT_008f8e14 == 0) ||
     (*(short *)(in_ECX + 0xb34) <= (short)(ushort)*(byte *)(in_ECX + 0xb3f))) {
    iVar1 = *param_2 - *param_3;
  }
  else {
    iVar1 = (*param_2 - param_5) + *param_3;
  }
  *param_1 = iVar1;
  param_4 = (param_2[1] - param_3[1]) + param_4;
  param_1[2] = *param_1 + param_5;
  param_1[1] = param_4;
  param_1[3] = param_4 + param_6;
  return;
}
```

## Callers

- 0x85B570 (not in a function)

## Callees

None.

## Notes

CGameAnimationTypeMonsterLayered::CalculateGCBoundsRect (slot 2). 106-byte MIRROR_BAM-gated rect math on direction (+0xB34) > extendDirectionTest BYTE (+0xB3F). Case c6bdab0 sweeps MIRROR_BAM 0/1 x boundary, negatives and edges.

## Emulation

- `s01-bam0-nomirror`: EQUAL(layout)
- `s02-bam1-mirror`: EQUAL(layout)
- `s03-bam0-dir-extend`: EQUAL(layout)
- `s04-bam1-equal`: EQUAL(layout)
- `s05-bam1-below`: EQUAL(layout)
- `s06-bam0-zero`: EQUAL(layout)
- `s07-bam1-negative`: EQUAL(layout)

Case module: tools/emu/cases/c6bdab0.py
