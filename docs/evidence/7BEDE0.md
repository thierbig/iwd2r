---
address: 0x7BEDE0
name: CVidMode::DeleteDisposableTextures
kind: trace
trace_source: emu c7bede0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:7d63bf657fa16309bc0b8ce56c3b3f51b594348487b02cc87786ada98f993ce3 at:af659a392f37 sets=4 equal=4
ghidra_version: 12.1.4
---

# 0x7BEDE0 CVidMode::DeleteDisposableTextures

## Decompiled (Ghidra)

```c
void CVidMode::DeleteDisposableTextures(void)

{
  int iVar1;
  int in_ECX;
  undefined4 local_1c [4];
  void *pvStack_c;
  code *pcStack_8;
  undefined4 local_4;
  
  local_4 = 0xffffffff;
  pcStack_8 = SEH_7BEDE0;
  pvStack_c = ExceptionList;
  ExceptionList = &pvStack_c;
  CSingleLock_Construct(in_ECX + 0x4a,0);
  local_4 = 0;
  CSingleLock_Lock(0xffffffff);
  iVar1 = *(int *)(in_ECX + 0x76);
  while (iVar1 != 0) {
    local_1c[0] = CPtrList_RemoveHead();
    (*DAT_00907600)(1,local_1c);
    CheckResults3d(0);
    iVar1 = *(int *)(in_ECX + 0x76);
  }
  CSingleLock_Unlock();
  local_4 = 0xffffffff;
  CSingleLock_Unlock();
  ExceptionList = pvStack_c;
  return;
}
```

## Callers

- 0x7BE210 CVidInf::DestroySurfaces3d (call at 0x7BE2EA)
- 0x7BC200 CVidMode::GetTextureId (call at 0x7BC201)

## Callees

- 0x7BEA80 CVidMode::CheckResults3d
- 0x7E6CBB CSingleLock_Construct
- 0x7E6CE2 CSingleLock_Lock
- 0x7E6CF7 CSingleLock_Unlock
- 0x7FBE77 CPtrList_RemoveHead

## Notes

No difference found. The exe calls CPtrList::RemoveHead (0x7FBE77), modelled in
the case; ours has it inline and frees the node.

## Emulation

- `empty`: EQUAL
- `one`: EQUAL
- `three`: EQUAL
- `no_engine`: EQUAL

Case module: tools/emu/cases/c7bede0.py
