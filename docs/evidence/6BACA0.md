---
address: 0x6BACA0
name: CGameAnimationTypeMonsterQuadrant::IsEndOfSequence
kind: read-only
exemption: unmeasured WSO import (pending emu c6baca0 measurement)
ghidra_version: 12.1.4
---

# 0x6BACA0 CGameAnimationTypeMonsterQuadrant::IsEndOfSequence

## Decompiled (Ghidra)

```c
void CGameAnimationTypeMonsterQuadrant::IsEndOfSequence(void)

{
  int in_ECX;
  
  if (*(int *)(in_ECX + 0x402) == 0) {
    CUtil::UtilAssert(0x574,s___Include_ObjAnimation_h_008a64f0,s_m_currentVidCell____NULL_008aeb6c,
                      0);
  }
  CVidCell::IsEndOfSequence(0);
  return;
}
```

## Callers

- 0x85B518 (not in a function)

## Callees

- 0x780C00 CUtil::UtilAssert
- 0x7AE010 CVidCell::IsEndOfSequence

## Notes

CGameAnimationTypeMonsterQuadrant::IsEndOfSequence: UTIL_ASSERT(m_currentVidCell != NULL) (Include\ObjAnimation.h line 1396), then tail-forwards m_currentVidCell->IsEndOfSequence(FALSE) (0x7AE010, BOOLEAN passed through EAX).  Emu case c6baca0 plants the cell at each side's live offset and stubs CVidCell::IsEndOfSequence(FALSE) ret 0/1 on both sides.
