---
address: 0x4FACF0
name: CMessageColorUpdate::Run
kind: trace
trace_source: emu c4facf0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:b86bc4c840a46aac9cb2dc17ce57354cd7ee7db4794508829b3599817dc6ee71 at:bb8508cc8958 sets=6 equal=6
ghidra_version: 12.1.4
---

# 0x4FACF0 CMessageColorUpdate::Run

## Decompiled (Ghidra)

```c
void CMessageColorUpdate::Run(void)

{
  char cVar1;
  int in_ECX;
  int iVar2;
  int *local_c;
  int local_8;
  undefined4 uStack_4;
  
  local_8 = in_ECX;
  do {
    do {
      cVar1 = CGameObjectArray::GetDeny(*(undefined4 *)(in_ECX + 4),0,&local_c,0xffffffff);
    } while (cVar1 == '\x04');
  } while (cVar1 == '\x05');
  if (cVar1 == '\0') {
    cVar1 = (**(code **)(*local_c + 4))();
    if (cVar1 == '1') {
      iVar2 = 0;
      do {
        uStack_4 = CONCAT31(uStack_4._1_3_,*(undefined1 *)((int)local_c + iVar2 + 0x5c8));
        if (local_c[0x143c] == 0) {
          CUtil::UtilAssert(0x83f,s___Include_ObjAnimation_h_008a64f0,s_m_animation____NULL_008a650c
                            ,0);
        }
        (**(code **)(*(int *)local_c[0x143c] + 0xa4))(iVar2,uStack_4);
        iVar2 = iVar2 + 1;
      } while (iVar2 < 7);
      CColorRanges::Apply(local_c);
      CColorEffects::Apply(local_c);
      in_ECX = local_8;
    }
    CGameObjectArray::ReleaseDeny(*(undefined4 *)(in_ECX + 4),0,0xffffffff);
  }
  return;
}
```

## Callers

- 0x4EE020 CMessageHandler::AsynchronousUpdate (call at 0x4EFC77)
- 0x84D49C (not in a function)

## Callees

- 0x442F90 CColorRanges::Apply
- 0x4431C0 CColorEffects::Apply
- 0x599C70 CGameObjectArray::GetDeny
- 0x59A010 CGameObjectArray::ReleaseDeny
- 0x780C00 CUtil::UtilAssert

## Notes

verification area: see the CMessage verification issues

## Emulation

- `ok`: EQUAL
- `deny-retry2`: EQUAL
- `deny-fail`: EQUAL
- `not-sprite`: EQUAL
- `mixed`: EQUAL
- `zero-colors`: EQUAL

Case module: tools/emu/cases/c4facf0.py
