---
address: 0x6AAFC0
name: CGameAnimationTypeMonster::IsBeginningOfSequence
kind: read-only
exemption: unmeasured WSO import (pending emu c6aafc0 measurement)
ghidra_version: 12.1.4
---

# 0x6AAFC0 CGameAnimationTypeMonster::IsBeginningOfSequence

## Decompiled (Ghidra)

```c
bool CGameAnimationTypeMonster::IsBeginningOfSequence(void)

{
  int in_ECX;
  
  if (*(int *)(in_ECX + 0x402) == 0) {
    CUtil::UtilAssert(0x40b,s___Include_ObjAnimation_h_008a64f0,s_m_currentVidCell____NULL_008aeb6c,
                      0);
  }
  return *(short *)(*(int *)(in_ECX + 0x402) + 0xc4) == 0;
}
```

## Callers

- 0x85B0EC (not in a function)

## Callees

- 0x780C00 CUtil::UtilAssert

## Notes

CGameAnimationTypeMonster::IsBeginningOfSequence: UTIL_ASSERT(m_currentVidCell != NULL) (Include\ObjAnimation.h line 1035), then reads the 16-bit m_currentVidCell->m_nCurrentFrame (+0xC4) and returns == 0 as a BOOLEAN (full clean EAX 0/1).  Emu case c6aafc0 plants the cell at each side's live offset and varies the frame word 0/1/-1/SHORT edges.
