---
address: 0x4BAFC0
name: CGameEffectNon_CumulativeLuck::ApplyEffect
oracle_case: effects/non_cumulative_luck
kind: oracle
ghidra_version: 12.1.4
---

# 0x4BAFC0 CGameEffectNon_CumulativeLuck::ApplyEffect

## Decompiled (Ghidra)

```c
undefined4 CGameEffectNon_CumulativeLuck::ApplyEffect(int param_1)

{
  int in_ECX;
  
  *(short *)(param_1 + 0x95c) = *(short *)(param_1 + 0x95c) + (short)*(char *)(in_ECX + 0x18);
  return 1;
}
```

## Callers

- 0x849B84 (not in a function)

## Callees

None.

## Notes

The exe reads the amount's low byte sign-extended (`movsx cx, byte ptr [ecx+0x18]` at 0x4BAFC0) and adds it to the derived stats' luck word (+0x95C). The port cast it to `BYTE`, so a negative luck (an IESDP-documented use of opcode 133) was added as 256 - n; it now casts to `signed char`. Found by the 2026-10-30 IESDP cross-check.


The oracle case effects/non_cumulative_luck compares it with the original.
Both sides' sprite is a zeroed block (ours from ::operator new with the luck
word set through m_derivedStats.m_nLuck, the original's from its operator new
0x7FC95B with the same word at the derived stats' +0x95C) and the effect ours
from its constructor with a hand-filled zeroed ITEM_EFFECT, the original's a
zeroed 0x190 block with the amount's low byte at +0x18. Compared: the return,
the derived luck word, m_done and m_forceRepass over amounts -128, -129, -1, 0,
1, 127, 128, 255 and 256 (the movsx sign extension and the int-to-short
truncation) x luck 0, -1, 100, 0x7FFF and -0x8000 (45 inputs).
