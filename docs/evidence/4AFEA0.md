---
address: 0x4AFEA0
name: CGameEffectResistCold::ApplyEffect
kind: trace
trace_source: emu c4afea0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:7d63bf657fa16309bc0b8ce56c3b3f51b594348487b02cc87786ada98f993ce3 at:af659a392f37 sets=42 equal=42
ghidra_version: 12.1.4
parity_waiver: "asm 2026-12-25 claude: this change removes no call; the check reports the same callees on the tree before it. They are spelled as C++ operators, constructors, macros or helpers in the source."
---

# 0x4AFEA0 CGameEffectResistCold::ApplyEffect

## Decompiled (Ghidra)

```c
undefined4 CGameEffectResistCold::ApplyEffect(int param_1)

{
  int in_ECX;
  char cVar1;
  int iVar2;
  
  iVar2 = *(int *)(in_ECX + 0x1c);
  if (iVar2 == 0) {
    if (*(int *)(in_ECX + 0x20) == 1) {
      *(char *)(param_1 + 0x5f2) = *(char *)(param_1 + 0x5f2) + *(char *)(in_ECX + 0x18);
      if ('d' < *(char *)(param_1 + 0x5f2)) {
        *(undefined1 *)(param_1 + 0x5f2) = 100;
      }
      if (*(char *)(param_1 + 0x5f2) < '\0') {
        *(undefined1 *)(param_1 + 0x5f2) = 0;
      }
      *(undefined4 *)(in_ECX + 0x114) = 1;
      *(undefined4 *)(in_ECX + 0x110) = 1;
      return 1;
    }
    *(short *)(param_1 + 0x25f4) = *(short *)(param_1 + 0x25f4) + *(short *)(in_ECX + 0x18);
  }
  else {
    if (iVar2 != 1) {
      if (iVar2 != 2) {
        CUtil::UtilAssert(0x264d,s_C__Projects_Icewind2_src_Baldur__008aa610,s_FALSE_008a636c,0);
        return 1;
      }
      if (*(int *)(in_ECX + 0x20) == 1) {
        iVar2 = (int)*(short *)(in_ECX + 0x18) * (int)*(char *)(param_1 + 0x5f2);
        cVar1 = ((char)(iVar2 / 100) + (char)(iVar2 >> 0x1f)) -
                (char)((longlong)iVar2 * 0x51eb851f >> 0x3f);
        *(char *)(param_1 + 0x5f2) = cVar1;
        if ('d' < cVar1) {
          *(undefined1 *)(param_1 + 0x5f2) = 100;
        }
        if (*(char *)(param_1 + 0x5f2) < '\0') {
          *(undefined1 *)(param_1 + 0x5f2) = 0;
        }
        *(undefined4 *)(in_ECX + 0x114) = 1;
        *(undefined4 *)(in_ECX + 0x110) = 1;
        return 1;
      }
      iVar2 = (int)*(char *)(param_1 + 0x5f2) * (int)*(short *)(in_ECX + 0x18);
      *(short *)(param_1 + 0x944) =
           ((short)(iVar2 / 100) + (short)(iVar2 >> 0x1f)) -
           (short)((longlong)iVar2 * 0x51eb851f >> 0x3f);
      *(undefined4 *)(in_ECX + 0x110) = 0;
      return 1;
    }
    if (*(int *)(in_ECX + 0x20) == 1) {
      cVar1 = *(char *)(in_ECX + 0x18);
      *(char *)(param_1 + 0x5f2) = cVar1;
      if ('d' < cVar1) {
        *(undefined1 *)(param_1 + 0x5f2) = 100;
      }
      if (*(char *)(param_1 + 0x5f2) < '\0') {
        *(undefined1 *)(param_1 + 0x5f2) = 0;
      }
      *(undefined4 *)(in_ECX + 0x114) = 1;
      *(undefined4 *)(in_ECX + 0x110) = 1;
      return 1;
    }
    if ((int)*(short *)(param_1 + 0x944) < *(int *)(in_ECX + 0x18)) {
      *(ushort *)(param_1 + 0x944) = (ushort)*(byte *)(in_ECX + 0x18);
      *(undefined4 *)(in_ECX + 0x110) = 0;
      return 1;
    }
  }
  *(undefined4 *)(in_ECX + 0x110) = 0;
  return 1;
}
```

## Callers

- 0x84ABEC (not in a function)

## Callees

- 0x780C00 CUtil::UtilAssert

## Notes

fix(effects): negative resistance effects lower the resistance (0x4AFCF0 and six more)

Acid, cold, electricity, slashing, crushing, piercing and missile
(0x4AFCF0, 0x4AFEA0, 0x4B0050, 0x4B6400, 0x4B68A0, 0x4B6A50, 0x4B6C00) add
the amount as a signed word (0x4AFE81) and read the percentage the same way
(0x4AFD44); ours cut both to an unsigned byte, so -20 became +236.

## Emulation

- `set-f0-perm-5`: EQUAL
- `set-f0-perm-neg20`: EQUAL
- `set-f0-perm-90`: EQUAL
- `set-f0-perm-150`: EQUAL
- `set-f0-perm-200`: EQUAL
- `set-f0-perm-300`: EQUAL
- `set-f0-perm-neg1`: EQUAL
- `set-f0-timed-5`: EQUAL
- `set-f0-timed-neg20`: EQUAL
- `set-f0-timed-90`: EQUAL
- `set-f0-timed-150`: EQUAL
- `set-f0-timed-200`: EQUAL
- `set-f0-timed-300`: EQUAL
- `set-f0-timed-neg1`: EQUAL
- `set-f1-perm-5`: EQUAL
- `set-f1-perm-neg20`: EQUAL
- `set-f1-perm-90`: EQUAL
- `set-f1-perm-150`: EQUAL
- `set-f1-perm-200`: EQUAL
- `set-f1-perm-300`: EQUAL
- `set-f1-perm-neg1`: EQUAL
- `set-f1-timed-5`: EQUAL
- `set-f1-timed-neg20`: EQUAL
- `set-f1-timed-90`: EQUAL
- `set-f1-timed-150`: EQUAL
- `set-f1-timed-200`: EQUAL
- `set-f1-timed-300`: EQUAL
- `set-f1-timed-neg1`: EQUAL
- `set-f2-perm-5`: EQUAL
- `set-f2-perm-neg20`: EQUAL
- `set-f2-perm-90`: EQUAL
- `set-f2-perm-150`: EQUAL
- `set-f2-perm-200`: EQUAL
- `set-f2-perm-300`: EQUAL
- `set-f2-perm-neg1`: EQUAL
- `set-f2-timed-5`: EQUAL
- `set-f2-timed-neg20`: EQUAL
- `set-f2-timed-90`: EQUAL
- `set-f2-timed-150`: EQUAL
- `set-f2-timed-200`: EQUAL
- `set-f2-timed-300`: EQUAL
- `set-f2-timed-neg1`: EQUAL

Case module: tools/emu/cases/c4afea0.py
