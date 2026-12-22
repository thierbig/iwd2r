---
address: 0x4FFAB0
name: CMessageExitDialogMode::UnmarshalMessage
kind: trace
trace_source: emu c4ffab0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:21e8f89fe3deb5bba603b9b0adb8bf9860c3024447550c7987e69056079fc921 at:7eefd5e9bb86 sets=5 equal=5
ghidra_version: 12.1.4
---

# 0x4FFAB0 CMessageExitDialogMode::UnmarshalMessage

## Decompiled (Ghidra)

```c
undefined4 CMessageExitDialogMode::UnmarshalMessage(int param_1,int param_2)

{
  int iVar1;
  int iVar2;
  int in_ECX;
  
  iVar1 = param_1;
  if (param_1 == 0) {
    CUtil::UtilAssert(0x2cf9,s_C__Projects_Icewind2_src_Baldur__008abe54,s_pData____NULL_008abea4,0)
    ;
  }
  iVar2 = CGameRemoteObjectArray::Find
                    (*(undefined4 *)(iVar1 + 3),*(undefined4 *)(iVar1 + 7),&param_1);
  if (iVar2 == 1) {
    *(int *)(in_ECX + 4) = param_1;
  }
  else {
    *(undefined4 *)(in_ECX + 4) = 0xffffffff;
  }
  *(undefined1 *)(in_ECX + 0xc) = *(undefined1 *)(iVar1 + 0xb);
  *(undefined1 *)(*(int *)(DAT_008cf6dc + 0x1c88) + 0x1204) = *(undefined1 *)(iVar1 + 0xc);
  if (param_2 != 0xd) {
    CUtil::UtilAssert(0x2d1c,s_C__Projects_Icewind2_src_Baldur__008abe54,s_cnt____dwSize_008a7758,0)
    ;
  }
  return 1;
}
```

## Callers

- 0x4EE020 CMessageHandler::AsynchronousUpdate (call at 0x4F048B)
- 0x84D17C (not in a function)

## Callees

- 0x59B300 CGameRemoteObjectArray::Find
- 0x780C00 CUtil::UtilAssert

## Notes

verification area: see the CMessage verification issues

## Emulation

- `plain`: EQUAL(layout)
- `find-miss`: EQUAL(layout)
- `values-extreme`: EQUAL(layout)
- `find-extreme`: EQUAL(layout)
- `zero-wire`: EQUAL(layout)

Case module: tools/emu/cases/c4ffab0.py
