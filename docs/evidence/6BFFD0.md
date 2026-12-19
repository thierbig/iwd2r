---
address: 0x6BFFD0
name: CGameAnimationTypeMonsterLayeredSpell::IncrementFrame
oracle_case:
kind:
ghidra_version: 12.1.4
---

# 0x6BFFD0 CGameAnimationTypeMonsterLayeredSpell::IncrementFrame

## Decompiled (Ghidra)

```c
void CGameAnimationTypeMonsterLayeredSpell::IncrementFrame(void)

{
  int in_ECX;
  
  if (*(int *)(in_ECX + 0x402) == 0) {
    CUtil::UtilAssert(0x611,s___Include_ObjAnimation_h_008a64f0,s_m_currentVidCell____NULL_008aeb6c,
                      0);
  }
  (**(code **)**(undefined4 **)(in_ECX + 0x402))();
  if (*(undefined4 **)(in_ECX + 0x79a) != (undefined4 *)0x0) {
                    /* WARNING: Could not recover jumptable at 0x006c000d. Too many branches */
                    /* WARNING: Treating indirect jump as call */
    (**(code **)**(undefined4 **)(in_ECX + 0x79a))();
    return;
  }
  return;
}
```

## Callers

- 0x85B6C4 (not in a function)

## Callees

- 0x780C00 CUtil::UtilAssert

## Notes
