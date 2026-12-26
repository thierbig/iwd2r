---
address: 0x7AABF0
name: CVoice::IsSoundPlaying
oracle_case:
kind: trace
ghidra_version: 12.1.4
---

# 0x7AABF0 CVoice::IsSoundPlaying

## Decompiled (Ghidra)

```c
uint CVoice::IsSoundPlaying(void)

{
  int *piVar1;
  int in_ECX;
  uint uVar2;
  
  uVar2 = 0;
  if (*(int *)(in_ECX + 4) == 0) {
    if (*(int *)(in_ECX + 8) == 0) {
      CUtil::UtilAssert(0x868,s_C__Projects_Icewind2_src_chitin__008bab60,
                        s_m_pSoundBuffer____NULL_008bab8c,0);
    }
    uVar2 = 0;
    (**(code **)(**(int **)(in_ECX + 8) + 0x24))(*(int **)(in_ECX + 8));
    return uVar2 & 1;
  }
  piVar1 = *(int **)(*(int *)(in_ECX + 4) + 0x58);
  if (piVar1 == (int *)0x0) {
    return 0;
  }
  (**(code **)(*piVar1 + 0x24))(piVar1);
  return uVar2 & 1;
}
```

## Callers

- 0x7A9B10 CSound::Play (call at 0x7A9D01)
- 0x7A9DB0 CSound::Play (call at 0x7AA065)

## Callees

- 0x780C00 CUtil::UtilAssert

## Notes

exe inlines CSound::IsSoundPlaying into the m_pSound arm (reads
[m_pSound+0x58], NULL -> 0, else GetStatus on that buffer); ours calls
CSound::IsSoundPlaying (0x7D57C0) out-of-line -- same semantics, allowed
asymmetry (real code over preseeded fake data). GetStatus vcall: exe COM
push-this stdcall at vtable slot +0x24 (decompile line 35); ours' dsound
shim declares plain virtuals so the slot is +0x18 with ecx-this
(`call [eax+0x18]` at 0x84D493) -- ABI plumbing, recorded traffic
identical (slot0 = buffer, slot1 = &dwStatus, return status &
DSBSTATUS_PLAYING). Both-NULL arm reaches CUtil::UtilAssert (noreturn,
image-local string args) on both sides; not driven per c4022e0/c405f60
precedent.

## Emulation

- `sound-playing`: EQUAL
- `sound-stopped`: EQUAL
- `sound-null-buffer`: EQUAL
- `voice-buffer-playing`: EQUAL
- `voice-buffer-stopped`: EQUAL

Case module: tools/emu/cases/c7aabf0.py
