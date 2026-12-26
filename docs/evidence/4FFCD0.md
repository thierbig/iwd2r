---
address: 0x4FFCD0
name: CMessageExitStoreMode::UnmarshalMessage
kind: trace
trace_source: emu c4ffcd0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:826be98d4c4fbe237a09a0ca31fae2099926c2c8e92fb89d167868781c1d3f3d at:58a264702a7f sets=4 equal=4
ghidra_version: 12.1.4
---

# 0x4FFCD0 CMessageExitStoreMode::UnmarshalMessage

## Decompiled (Ghidra)

```c
undefined4 CMessageExitStoreMode::UnmarshalMessage(int param_1,int param_2)

{
  int iVar1;
  int in_ECX;
  
  iVar1 = param_1;
  if (param_1 == 0) {
    CUtil::UtilAssert(0x2da8,s_C__Projects_Icewind2_src_Baldur__008abe54,s_pData____NULL_008abea4,0)
    ;
  }
  iVar1 = CGameRemoteObjectArray::Find
                    (*(undefined4 *)(iVar1 + 3),*(undefined4 *)(iVar1 + 7),&param_1);
  if (iVar1 == 1) {
    *(int *)(in_ECX + 4) = param_1;
  }
  else {
    *(undefined4 *)(in_ECX + 4) = 0xffffffff;
  }
  if (param_2 != 0xb) {
    CUtil::UtilAssert(0x2dbf,s_C__Projects_Icewind2_src_Baldur__008abe54,s_cnt____dwSize_008a7758,0)
    ;
  }
  return 1;
}
```

## Callers

- 0x4EE020 CMessageHandler::AsynchronousUpdate (call at 0x4F051B)
- 0x84D198 (not in a function)

## Callees

- 0x59B300 CGameRemoteObjectArray::Find
- 0x780C00 CUtil::UtilAssert

## Notes

verification area: see the CMessage verification issues

## Emulation

- `ok`: EQUAL
- `ok-2`: EQUAL
- `fail0`: EQUAL
- `fail2`: EQUAL

Case module: tools/emu/cases/c4ffcd0.py
