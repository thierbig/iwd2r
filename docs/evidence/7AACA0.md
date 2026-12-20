---
address: 0x7AACA0
name: CSoundChannel::~CSoundChannel
oracle_case: sound_channel/dtor_queue
kind: oracle
ghidra_version: 12.1.4
---

# 0x7AACA0 CSoundChannel::~CSoundChannel

## Decompiled (Ghidra)

```c
void CSoundChannel::~CSoundChannel(void)

{
  undefined4 *puVar1;
  undefined4 *puVar2;
  undefined4 *in_ECX;
  void *local_c;
  code *pcStack_8;
  uint local_4;
  
  local_c = ExceptionList;
  pcStack_8 = SEH_7AACA0;
  ExceptionList = &local_c;
  *in_ECX = &PTR_CBaldurEngine_007fc8a4_0085e6e0;
  local_4 = 1;
  puVar2 = (undefined4 *)in_ECX[5];
  while (puVar2 != (undefined4 *)0x0) {
    puVar1 = (undefined4 *)*puVar2;
    CPtrList_RemoveAt(puVar2);
    puVar2 = puVar1;
  }
  local_4 = local_4 & 0xffffff00;
  FUN_007fbe0c();
  ExceptionList = local_c;
  return;
}
```

## Callers

- 0x7AAC80 FUN_007aac80 (call at 0x7AAC83)

## Callees

- 0x7FB3E3 CPtrList_RemoveAt
- 0x7FBE0C FUN_007fbe0c

## Notes

Oracle case `sound_channel/dtor_queue` (`oracle/cases/sound_channel.cpp`) plants a zeroed CSoundChannel with m_lQueue (CObList at +0x10) holding 0, 1 and 3 nodes (nodes from the original's operator new 0x7FC95B on the exe side, compat CList nodes on ours) and untouched m_nType/m_nVolume/m_nVolumeInit values. The real destructor walk runs on both sides; compared state is the final scalar fields and the list's count/head/tail (the exe recycles removed nodes onto its free list, ours deletes them, so the free pointer is not compared). No source change; ours matches the exe.

- Rig run (marvin, windows-msvc-x86 RelWithDebInfo build of the branch, seed 1, 100 iterations, report `C:\iwd2r-cos\runs\s23g-1\sound_channel.json`): `sound_channel/dtor_queue` passed (3 inputs, 0 failures).
