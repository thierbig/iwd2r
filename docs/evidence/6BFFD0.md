---
address: 0x6BFFD0
name: CGameAnimationTypeMonsterLayeredSpell::IncrementFrame
oracle_case:
kind: trace
trace_source: emu c6bffd0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:7a419b2be3697eb524b53700e4512a54a0c583548db0e21dd544e95934d6babe at:3aa288ebe039 sets=7 equal=7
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

## Emulation

- `body-only`: EQUAL(layout)
- `both-mid`: EQUAL(layout)
- `both-zero`: EQUAL(layout)
- `both-edges`: EQUAL(layout)
- `both-one`: EQUAL(layout)
- `gate-null`: EQUAL
- `gate-null-weapon`: EQUAL

Case module: tools/emu/cases/c6bffd0.py
