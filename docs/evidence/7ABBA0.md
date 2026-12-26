---
address: 0x7ABBA0
name: CSoundMixer::UpdateSoundList
oracle_case: sound_mixer_queue/update_sound_list
kind: oracle
ghidra_version: 12.1.4
---

# 0x7ABBA0 CSoundMixer::UpdateSoundList

## Decompiled (Ghidra)

```c
void CSoundMixer::UpdateSoundList(void)

{
  int iVar1;
  undefined4 *puVar2;
  uint uVar3;
  int iVar4;
  int *piVar5;
  int in_ECX;
  undefined4 *puVar6;
  byte abStack_4 [4];
  
  if (((*(byte *)(in_ECX + 0xc0) & 1) != 0) && (*(int *)(in_ECX + 0x4c) == 0)) {
    *(undefined4 *)(in_ECX + 0x4c) = 1;
    if ((DAT_008cf6d8 != 0) && (*(int *)(DAT_008cf6d8 + 0x390) != 1)) {
      EnterCriticalSection((LPCRITICAL_SECTION)(DAT_008cf6d8 + 0x394));
    }
    if (*(int *)(in_ECX + 0x48) == 0) {
      puVar6 = *(undefined4 **)(in_ECX + 0x88);
      while (puVar2 = puVar6, puVar2 != (undefined4 *)0x0) {
        puVar6 = (undefined4 *)*puVar2;
        piVar5 = (int *)puVar2[2];
        if (piVar5[1] == 0) {
          if (piVar5[2] == 0) {
            CUtil::UtilAssert(0x868,s_C__Projects_Icewind2_src_chitin__008bab60,
                              s_m_pSoundBuffer____NULL_008bab8c,0);
          }
          (**(code **)(*(int *)piVar5[2] + 0x24))((int *)piVar5[2],abStack_4);
          if ((abStack_4[0] & 1) == 0) goto LAB_007abc51;
LAB_007abc77:
          iVar4 = *(int *)(in_ECX + 0xf0);
          if ((((iVar4 != 0) && (iVar1 = piVar5[1], iVar1 != 0)) && (*(int *)(iVar1 + 0x60) != 0))
             && ((*(int *)(iVar1 + 0x60) != iVar4 && (iVar4 != -1)))) {
            if (*(int *)(iVar1 + 0x48) != 0) {
              CPtrList_AddHead(iVar1);
            }
            iVar4 = CPtrList_Find(piVar5,0);
            if (iVar4 != 0) {
              CPtrList_RemoveAt(puVar2);
              goto joined_r0x007abccd;
            }
          }
        }
        else {
          uVar3 = CSound::GetStatus();
          if ((uVar3 & 1) != 0) goto LAB_007abc77;
LAB_007abc51:
          iVar4 = CPtrList_Find(piVar5,0);
          if (iVar4 != 0) {
            CPtrList_RemoveAt(puVar2);
joined_r0x007abccd:
            if (piVar5 != (int *)0x0) {
              (**(code **)(*piVar5 + 4))(1);
            }
          }
        }
      }
      if (*(int *)(in_ECX + 0xdc) < *(int *)(in_ECX + 0x90)) {
        do {
          piVar5 = (int *)CPtrList_RemoveHead();
          iVar4 = piVar5[1];
          if ((iVar4 != 0) && (*(int *)(iVar4 + 0x48) != 0)) {
            CPtrList_AddHead(iVar4);
          }
          if (piVar5 != (int *)0x0) {
            (**(code **)(*piVar5 + 4))(1);
          }
        } while (*(int *)(in_ECX + 0xdc) < *(int *)(in_ECX + 0x90));
      }
      puVar6 = *(undefined4 **)(in_ECX + 0x6c);
      while (puVar6 != (undefined4 *)0x0) {
        puVar2 = (undefined4 *)*puVar6;
        piVar5 = puVar6 + 2;
        puVar6 = puVar2;
        if (((*(int *)(in_ECX + 0xf0) == 0) || (*(int *)(*piVar5 + 0x60) == 0)) ||
           (*(int *)(*piVar5 + 0x60) == *(int *)(in_ECX + 0xf0))) {
          CSound::ResetVolume();
        }
      }
    }
    puVar6 = *(undefined4 **)(in_ECX + 0xa4);
    if (*(int *)(in_ECX + 0x90) < *(int *)(in_ECX + 0xdc)) {
      do {
        if (puVar6 == (undefined4 *)0x0) break;
        puVar2 = (undefined4 *)*puVar6;
        iVar4 = puVar6[2];
        if (((*(int *)(in_ECX + 0xf0) == 0) || (*(int *)(iVar4 + 0x60) == 0)) ||
           (*(int *)(iVar4 + 0x60) == *(int *)(in_ECX + 0xf0))) {
          if (*(int *)(iVar4 + 0x14) == 0) {
            CSound::Play(0);
          }
          else {
            CSound::Play(*(undefined4 *)(iVar4 + 0x28),*(undefined4 *)(iVar4 + 0x2c),
                         *(undefined4 *)(iVar4 + 0x30),0);
          }
        }
        else if (*(int *)(iVar4 + 0x48) == 0) {
          CPtrList_RemoveAt(puVar6);
          piVar5 = *(int **)(iVar4 + 0x58);
          if (piVar5 != (int *)0x0) {
            (**(code **)(*piVar5 + 8))(piVar5);
            *(undefined4 *)(iVar4 + 0x58) = 0;
          }
        }
        puVar6 = puVar2;
      } while (*(int *)(in_ECX + 0x90) < *(int *)(in_ECX + 0xdc));
    }
    if ((DAT_008cf6d8 != 0) && (*(int *)(DAT_008cf6d8 + 0x390) != 1)) {
      LeaveCriticalSection((LPCRITICAL_SECTION)(DAT_008cf6d8 + 0x394));
    }
    *(undefined4 *)(in_ECX + 0x4c) = 0;
  }
  return;
}
```

## Callers

- 0x7A9910 CSound::ExclusiveStop (call at 0x7A9A04)
- 0x7AA910 CSound::Stop (call at 0x7AAB2B)
- 0x7AA110 CSound::ResetVolume (call at 0x7AA49E)
- 0x5C0EA0 CInfGame::ApplyVolumeSliders (call at 0x5C107F)
- 0x7AA730 CSound::SetVolume (call at 0x7AA8FA)
- 0x5C3B20 FUN_005c3b20 (call at 0x5C3C42)
- 0x5C3B20 FUN_005c3b20 (call at 0x5C4A6A)
- 0x4750E0 CGameArea::OnActivation (call at 0x475178)
- 0x475330 CGameArea::OnDeactivation (call at 0x47538B)
- 0x5C4AD0 CInfGame::sub_5C4AD0 (call at 0x5C4BE2)
- 0x5C4AD0 CInfGame::sub_5C4AD0 (call at 0x5C6D1F)
- 0x4406B0 CCacheStatus::Update (call at 0x440F31)
- 0x4406B0 CCacheStatus::Update (call at 0x4413F3)
- 0x46E3D0 CGameArea::AIUpdate (call at 0x46F1EB)
- 0x69ACF0 CScreenWorldMap::OnAreaMouseClick (call at 0x69B3FE)
- 0x74CDB0 CGameSprite::LeaveAreaName (call at 0x74DC3F)
- 0x74CDB0 CGameSprite::LeaveAreaName (call at 0x74F506)
- 0x74B340 CGameSprite_LeaveAreaLUA (call at 0x74B759)
- 0x74B340 CGameSprite_LeaveAreaLUA (call at 0x74BFBF)

## Callees

- 0x9B KERNEL32.DLL::LeaveCriticalSection
- 0x9C KERNEL32.DLL::EnterCriticalSection
- 0x780C00 CUtil::UtilAssert
- 0x7A9AB0 CSound::GetStatus
- 0x7A9B10 CSound::Play
- 0x7A9DB0 CSound::Play
- 0x7AA110 CSound::ResetVolume
- 0x7FB319 CPtrList_AddHead
- 0x7FB3E3 CPtrList_RemoveAt
- 0x7FB41A CPtrList_Find
- 0x7FBE77 CPtrList_RemoveHead

## Notes

rig run marvin (windows-msvc-x86 RelWithDebInfo, seed 1, 100 iterations, code tip 36b9052a3), report C:\iwd2r-cos\runs\s26a-queue-2\sound_mixer_queue.json. Fourteen inputs cover field_C0 bit 0 off, m_bInReleaseAll guard, m_bInPositionUpdate skip (no voice cleanup/trim/looping reset), empty lists, voice cleanup of non-playing and ghost voices (fake buffers GetStatus), playing voice area mismatch looping (added to m_lWaiting) and non-looping (removed only), active area -1 and sound area 0 normal cases, max-voice trim adding looping sounds to waiting, m_lLooping ResetVolume sweeps, waiting dispatch to Play(bool)/Play(x,y,z,bool) by positioned flag, waiting area mismatch removing non-looping and releasing/nulling its buffer while keeping looping sounds, and the max-voice cap skipping dispatch. CSound::ResetVolume/Play overloads are patched to recorders; voice deletes use the fake vtable; compares the full call log, list shapes, scalar flags and every sound/voice field.
