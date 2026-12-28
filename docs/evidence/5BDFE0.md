---
address: 0x5BDFE0
name: CInfGame_B3AUTO_005bdfe0
kind: trace
trace_source: emu c5bdfe0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:0c2862a23113ab4215daa93d6e855f7fbbc387adc0bcd10f41694583e9f9601b at:17cf313de036 sets=15 equal=15
ghidra_version: 12.1.4
---

# 0x5BDFE0 CInfGame_B3AUTO_005bdfe0

## Decompiled (Ghidra)

```c
undefined4 CInfGame_B3AUTO_005bdfe0(int *param_1)

{
  char cVar1;
  short sVar2;
  int iVar3;
  int in_ECX;
  undefined4 uVar4;
  byte bVar5;
  byte bVar6;
  ushort uVar7;
  int iVar8;
  short sVar9;
  bool bVar10;
  undefined4 local_8;
  int local_4;
  
  iVar8 = 0;
  local_8 = 0xffffffff;
  local_4 = 0;
  switch(param_1._0_2_) {
  case 1:
    sVar2 = 0;
    uVar7 = 0x7fff;
    if (0 < *(short *)(in_ECX + 0x3846)) {
      do {
        if (sVar2 < *(short *)(in_ECX + 0x3846)) goto LAB_005be032;
        uVar4 = 0xffffffff;
        while ((cVar1 = CGameObjectArray::GetShare(uVar4,0,&param_1,0xffffffff), cVar1 != '\x04' &&
               (cVar1 != '\x05'))) {
          if (cVar1 == '\0') {
            if ((param_1[0x248] & 0x800U) == 0) {
              bVar6 = *(byte *)((int)param_1 + 0x966);
              if (bVar6 < uVar7) {
                if (sVar2 < *(short *)(in_ECX + 0x3846)) {
                  local_8 = *(undefined4 *)(in_ECX + 0x382e + sVar2 * 4);
                }
                else {
                  local_8 = 0xffffffff;
                }
                iVar3 = CDerivedStats::GetClassMaskLevel(0xd1);
              }
              else {
                if ((bVar6 != uVar7) ||
                   (iVar3 = CDerivedStats::GetClassMaskLevel(0xd1), iVar8 <= iVar3))
                goto LAB_005be0f9;
                if (sVar2 < *(short *)(in_ECX + 0x3846)) {
                  local_8 = *(undefined4 *)(in_ECX + 0x382e + sVar2 * 4);
                }
                else {
                  local_8 = 0xffffffff;
                }
                bVar6 = *(byte *)((int)param_1 + 0x966);
              }
              uVar7 = (ushort)bVar6;
              iVar8 = iVar3;
            }
LAB_005be0f9:
            if (sVar2 < *(short *)(in_ECX + 0x3846)) {
              uVar4 = *(undefined4 *)(in_ECX + 0x382e + sVar2 * 4);
            }
            else {
              uVar4 = 0xffffffff;
            }
            CGameObjectArray::ReleaseShare(uVar4,0,0xffffffff);
          }
          sVar2 = sVar2 + 1;
          if (*(short *)(in_ECX + 0x3846) <= sVar2) {
            return local_8;
          }
LAB_005be032:
          uVar4 = *(undefined4 *)(in_ECX + 0x382e + sVar2 * 4);
        }
      } while( true );
    }
    break;
  case 2:
    sVar2 = 0;
    bVar6 = 0;
    if (0 < *(short *)(in_ECX + 0x3846)) {
      do {
        if (sVar2 < *(short *)(in_ECX + 0x3846)) goto LAB_005be16d;
        uVar4 = 0xffffffff;
        bVar5 = bVar6;
        while ((cVar1 = CGameObjectArray::GetShare(uVar4,0,&param_1,0xffffffff), bVar6 = bVar5,
               cVar1 != '\x04' && (cVar1 != '\x05'))) {
          if (cVar1 == '\0') {
            if ((param_1[0x248] & 0x800U) == 0) {
              bVar6 = *(byte *)((int)param_1 + 0x966);
              bVar10 = bVar6 == bVar5;
              if (bVar5 < bVar6) {
                if (sVar2 < *(short *)(in_ECX + 0x3846)) {
                  local_8 = *(undefined4 *)(in_ECX + 0x382e + sVar2 * 4);
                }
                else {
                  local_8 = 0xffffffff;
                }
                iVar8 = CDerivedStats::GetClassMaskLevel(0xd1);
              }
              else {
                bVar6 = bVar5;
                if ((bVar10) && (iVar3 = CDerivedStats::GetClassMaskLevel(0xd1), iVar8 < iVar3)) {
                  if (sVar2 < *(short *)(in_ECX + 0x3846)) {
                    local_8 = *(undefined4 *)(in_ECX + 0x382e + sVar2 * 4);
                  }
                  else {
                    local_8 = 0xffffffff;
                  }
                  bVar6 = *(byte *)((int)param_1 + 0x966);
                  iVar8 = iVar3;
                }
              }
            }
            if (sVar2 < *(short *)(in_ECX + 0x3846)) {
              uVar4 = *(undefined4 *)(in_ECX + 0x382e + sVar2 * 4);
            }
            else {
              uVar4 = 0xffffffff;
            }
            CGameObjectArray::ReleaseShare(uVar4,0,0xffffffff);
          }
          sVar2 = sVar2 + 1;
          if (*(short *)(in_ECX + 0x3846) <= sVar2) {
            return local_8;
          }
LAB_005be16d:
          uVar4 = *(undefined4 *)(in_ECX + 0x382e + sVar2 * 4);
          bVar5 = bVar6;
        }
      } while( true );
    }
    break;
  case 3:
    sVar9 = 0;
    sVar2 = 0;
    if (0 < *(short *)(in_ECX + 0x3846)) {
      do {
        if (sVar9 < *(short *)(in_ECX + 0x3846)) goto LAB_005be435;
        uVar4 = 0xffffffff;
        while ((cVar1 = CGameObjectArray::GetShare(uVar4,0,&param_1,0xffffffff), cVar1 != '\x04' &&
               (cVar1 != '\x05'))) {
          if (cVar1 == '\0') {
            if ((param_1[0x248] & 0x800U) == 0) {
              if ((int)sVar2 < (int)(short)param_1[0x249] - (int)(short)param_1[0x170]) {
                if (sVar9 < *(short *)(in_ECX + 0x3846)) {
                  local_8 = *(undefined4 *)(in_ECX + 0x382e + sVar9 * 4);
                }
                else {
                  local_8 = 0xffffffff;
                }
                sVar2 = (short)param_1[0x249] - (short)param_1[0x170];
              }
              if (sVar9 < *(short *)(in_ECX + 0x3846)) goto LAB_005be4df;
              uVar4 = 0xffffffff;
            }
            else if (sVar9 < *(short *)(in_ECX + 0x3846)) {
LAB_005be4df:
              uVar4 = *(undefined4 *)(in_ECX + 0x382e + sVar9 * 4);
            }
            else {
              uVar4 = 0xffffffff;
            }
            CGameObjectArray::ReleaseShare(uVar4,0,0xffffffff);
          }
          sVar9 = sVar9 + 1;
          if (*(short *)(in_ECX + 0x3846) <= sVar9) {
            return local_8;
          }
LAB_005be435:
          uVar4 = *(undefined4 *)(in_ECX + 0x382e + sVar9 * 4);
        }
      } while( true );
    }
    break;
  case 4:
    sVar9 = 0;
    sVar2 = 0x7fff;
    if (0 < *(short *)(in_ECX + 0x3846)) {
      do {
        if (sVar9 < *(short *)(in_ECX + 0x3846)) goto LAB_005be546;
        uVar4 = 0xffffffff;
        while ((cVar1 = CGameObjectArray::GetShare(uVar4,0,&param_1,0xffffffff), cVar1 != '\x04' &&
               (cVar1 != '\x05'))) {
          if (cVar1 == '\0') {
            if ((param_1[0x248] & 0x800U) == 0) {
              if ((int)(short)param_1[0x249] - (int)(short)param_1[0x170] < (int)sVar2) {
                if (sVar9 < *(short *)(in_ECX + 0x3846)) {
                  local_8 = *(undefined4 *)(in_ECX + 0x382e + sVar9 * 4);
                }
                else {
                  local_8 = 0xffffffff;
                }
                sVar2 = (short)param_1[0x249] - (short)param_1[0x170];
              }
              if (sVar9 < *(short *)(in_ECX + 0x3846)) goto LAB_005be5f0;
              uVar4 = 0xffffffff;
            }
            else if (sVar9 < *(short *)(in_ECX + 0x3846)) {
LAB_005be5f0:
              uVar4 = *(undefined4 *)(in_ECX + 0x382e + sVar9 * 4);
            }
            else {
              uVar4 = 0xffffffff;
            }
            CGameObjectArray::ReleaseShare(uVar4,0,0xffffffff);
          }
          sVar9 = sVar9 + 1;
          if (*(short *)(in_ECX + 0x3846) <= sVar9) {
            return local_8;
          }
LAB_005be546:
          uVar4 = *(undefined4 *)(in_ECX + 0x382e + sVar9 * 4);
        }
      } while( true );
    }
    break;
  case 5:
    sVar2 = 0;
    bVar6 = 0;
    if (0 < *(short *)(in_ECX + 0x3846)) {
      do {
        if (sVar2 < *(short *)(in_ECX + 0x3846)) goto LAB_005be2ac;
        uVar4 = 0xffffffff;
        while ((cVar1 = CGameObjectArray::GetShare(uVar4,0,&param_1,0xffffffff), cVar1 != '\x04' &&
               (cVar1 != '\x05'))) {
          if (cVar1 == '\0') {
            bVar5 = bVar6;
            if ((param_1[0x248] & 0x800U) == 0) {
              iVar8 = (**(code **)(*param_1 + 0x10))();
              if (*(char *)(iVar8 + 0x14) == '\x01') {
                bVar5 = *(byte *)((int)param_1 + 0x966);
                bVar10 = bVar5 == bVar6;
                if (bVar6 < bVar5) {
                  if (sVar2 < *(short *)(in_ECX + 0x3846)) {
                    local_8 = *(undefined4 *)(in_ECX + 0x382e + sVar2 * 4);
                  }
                  else {
                    local_8 = 0xffffffff;
                  }
                  local_4 = CDerivedStats::GetClassMaskLevel(0xd1);
                }
                else {
                  bVar5 = bVar6;
                  if ((bVar10) && (iVar8 = CDerivedStats::GetClassMaskLevel(0xd1), local_4 < iVar8))
                  {
                    if (sVar2 < *(short *)(in_ECX + 0x3846)) {
                      local_8 = *(undefined4 *)(in_ECX + 0x382e + sVar2 * 4);
                    }
                    else {
                      local_8 = 0xffffffff;
                    }
                    bVar5 = *(byte *)((int)param_1 + 0x966);
                    local_4 = iVar8;
                  }
                }
                goto LAB_005be3c1;
              }
              if (sVar2 < *(short *)(in_ECX + 0x3846)) {
                uVar4 = *(undefined4 *)(in_ECX + 0x382e + sVar2 * 4);
              }
              else {
                uVar4 = 0xffffffff;
              }
            }
            else {
LAB_005be3c1:
              bVar6 = bVar5;
              if (sVar2 < *(short *)(in_ECX + 0x3846)) {
                uVar4 = *(undefined4 *)(in_ECX + 0x382e + sVar2 * 4);
              }
              else {
                uVar4 = 0xffffffff;
              }
            }
            CGameObjectArray::ReleaseShare(uVar4,0,0xffffffff);
          }
          sVar2 = sVar2 + 1;
          if (*(short *)(in_ECX + 0x3846) <= sVar2) {
            return local_8;
          }
LAB_005be2ac:
          uVar4 = *(undefined4 *)(in_ECX + 0x382e + sVar2 * 4);
        }
      } while( true );
    }
    break;
  case 6:
    sVar9 = 0;
    sVar2 = -0x14;
    if (0 < *(short *)(in_ECX + 0x3846)) {
      do {
        if (sVar9 < *(short *)(in_ECX + 0x3846)) goto LAB_005be65c;
        uVar4 = 0xffffffff;
        while ((cVar1 = CGameObjectArray::GetShare(uVar4,0,&param_1,0xffffffff), cVar1 != '\x04' &&
               (cVar1 != '\x05'))) {
          if (cVar1 == '\0') {
            if (((param_1[0x248] & 0x800U) == 0) && (iVar8 = CGameSprite::GetAC(), sVar2 < iVar8)) {
              if (sVar9 < *(short *)(in_ECX + 0x3846)) {
                local_8 = *(undefined4 *)(in_ECX + 0x382e + sVar9 * 4);
              }
              else {
                local_8 = 0xffffffff;
              }
              sVar2 = CGameSprite::GetAC();
            }
            if (sVar9 < *(short *)(in_ECX + 0x3846)) {
              uVar4 = *(undefined4 *)(in_ECX + 0x382e + sVar9 * 4);
            }
            else {
              uVar4 = 0xffffffff;
            }
            CGameObjectArray::ReleaseShare(uVar4,0,0xffffffff);
          }
          sVar9 = sVar9 + 1;
          if (*(short *)(in_ECX + 0x3846) <= sVar9) {
            return local_8;
          }
LAB_005be65c:
          uVar4 = *(undefined4 *)(in_ECX + 0x382e + sVar9 * 4);
        }
      } while( true );
    }
    break;
  case 7:
    sVar9 = 0;
    sVar2 = 0x14;
    if (0 < *(short *)(in_ECX + 0x3846)) {
      do {
        if (sVar9 < *(short *)(in_ECX + 0x3846)) goto LAB_005be753;
        uVar4 = 0xffffffff;
        while ((cVar1 = CGameObjectArray::GetShare(uVar4,0,&param_1,0xffffffff), cVar1 != '\x04' &&
               (cVar1 != '\x05'))) {
          if (cVar1 == '\0') {
            if (((param_1[0x248] & 0x800U) == 0) && (iVar8 = CGameSprite::GetAC(), iVar8 < sVar2)) {
              if (sVar9 < *(short *)(in_ECX + 0x3846)) {
                local_8 = *(undefined4 *)(in_ECX + 0x382e + sVar9 * 4);
              }
              else {
                local_8 = 0xffffffff;
              }
              sVar2 = CGameSprite::GetAC();
            }
            if (sVar9 < *(short *)(in_ECX + 0x3846)) {
              uVar4 = *(undefined4 *)(in_ECX + 0x382e + sVar9 * 4);
            }
            else {
              uVar4 = 0xffffffff;
            }
            CGameObjectArray::ReleaseShare(uVar4,0,0xffffffff);
          }
          sVar9 = sVar9 + 1;
          if (*(short *)(in_ECX + 0x3846) <= sVar9) {
            return local_8;
          }
LAB_005be753:
          uVar4 = *(undefined4 *)(in_ECX + 0x382e + sVar9 * 4);
        }
      } while( true );
    }
  }
  return 0xffffffff;
}
```

## Callers

- 0x40B880 CAIObjectType::Decode (call at 0x40C445)

## Callees

- 0x447950 CDerivedStats::GetClassMaskLevel
- 0x599A50 CGameObjectArray::GetShare
- 0x599E70 CGameObjectArray::ReleaseShare
- 0x723CC0 CGameSprite::GetAC

## Notes

Emulator case (2026-12-26): made from the EQUAL sets of the search.

The party member a Decode object picks: 1 the lowest level (a tie: the lower class mask level 0xD1), 2 the highest (a tie: the higher class mask level), 3 the most damaged (max HP - HP), 4 the least damaged, 5 the highest-level male (same tie rule as 2: the class level of the best so far is kept in [esp+0x14] at 0x5BE3BD; an earlier note here took the write at 0x5BE36D, one push deeper, for that slot and called it unset), 6 the worst AC, 7 the best AC. Dead members (derived STATE_DEAD) are skipped; a busy share is retried. INVALID_INDEX when none qualifies. Decode's case (CAIObjectType.cpp, ai-dispatch's file) still answers NOONE; wiring it is a request.

## Emulation

- `draw-0`: EQUAL
- `draw-1`: EQUAL
- `draw-2`: EQUAL
- `draw-3`: EQUAL
- `draw-4`: EQUAL
- `draw-5`: EQUAL
- `draw-6`: EQUAL
- `draw-7`: EQUAL
- `draw-8`: EQUAL
- `draw-9`: EQUAL
- `draw-10`: EQUAL
- `draw-11`: EQUAL
- `draw-12`: EQUAL
- `draw-13`: EQUAL
- `draw-14`: EQUAL

Case module: tools/emu/cases/c5bdfe0.py

17 sets, found by the search in that module plus two deciding sets for
the damage-width bug (dmg-wide, dmg-wide-4); they reach 135 of the 187
basic blocks of the original. The damage pickers (types 3/4) compare the
FULL 32-bit maxHP - hitPoints difference (movsx ebp/ax, sub at
0x5be4a2/0x5be5b3) against the SHORT-truncated stored best (movsx edx,bx
at 0x5be4a4/0x5be5b5) and store only the truncation (sub eax,ecx into
ebx at 0x5be4ce/0x5be5df, re-read movsx bx next round); ours truncated
the fresh damage to SHORT before the compare, and dmg-wide pins
maxHP=32767/hitPoints=-32768 on the second member (damage 65535, as
SHORT -1) with distinct portrait ids so the pick itself diverged (exe
0xde, ours 0x6f) until the fix. The sets that remain missed are the two
structural families: the dead INVALID_INDEX loads behind the per-use
bounds re-checks (mov ecx,ds:0x851878 - m_nCharacters cannot change
mid-loop and ours' GetCharacterId makes the same check), and join blocks
entered mid-TB by fallthrough from a not-taken jcc, which the TB-start
block hook never counts (proved executed by the disassembly pairs, e.g.
5be02a dead arm / 5be03c join). The callees are stand-ins that record their
receiver and arguments; what the function writes is compared byte by byte.
