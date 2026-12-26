---
address: 0x4BAFE0
name: CGameEffectPetrification::ApplyEffect
kind: trace
trace_source: emu c4bafe0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:2684688d47b1e8c38fa0b43b47d827c17520d55948fe60b7bdf264060ea47e0b at:5e57c5dd9f86 sets=24 equal=24
ghidra_version: 12.1.4
parity_waiver: "asm 2026-12-25 claude: 0x45DEA0 is the base constructor inside new CMessageAddEffect; 0x7FC95B and 0x7FC984 are new and delete."
---

# 0x4BAFE0 CGameEffectPetrification::ApplyEffect

## Decompiled (Ghidra)

```c
undefined4 CGameEffectPetrification::ApplyEffect(int *param_1)

{
  undefined2 *puVar1;
  undefined4 uVar2;
  int *piVar3;
  int iVar4;
  undefined4 *puVar5;
  int in_ECX;
  undefined4 local_8;
  undefined4 local_4;
  
  if (*(int *)(*(int *)(DAT_008cf6dc + 0x1c54) + 0x43e6) == 1) {
    *(undefined4 *)(in_ECX + 0x110) = 1;
    return 1;
  }
  puVar1 = (undefined2 *)operator_new(0x30);
  puVar1[6] = 1;
  *puVar1 = 0xd;
  *(undefined1 *)(puVar1 + 1) = 0;
  *(undefined1 *)((int)puVar1 + 3) = 0;
  *(undefined4 *)(puVar1 + 2) = 0;
  *(undefined1 *)(puVar1 + 9) = 100;
  *(undefined1 *)((int)puVar1 + 0x13) = 0;
  *(undefined4 *)(puVar1 + 0xe) = 0;
  *(undefined4 *)(puVar1 + 0x10) = 0;
  *(undefined4 *)(puVar1 + 0x12) = 0;
  *(undefined4 *)(puVar1 + 0x14) = 0;
  *(undefined4 *)(puVar1 + 0x16) = 0;
  *(undefined4 *)(puVar1 + 4) = 0x10;
  *(undefined4 *)(puVar1 + 7) = 0;
  local_8 = 0xffffffff;
  local_4 = 0xffffffff;
  uVar2 = (**(code **)(*param_1 + 0x1c))(param_1[0x17],&local_8);
  piVar3 = (int *)CGameEffect::DecodeEffect(puVar1,uVar2);
  iVar4 = (**(code **)(*piVar3 + 4))();
  *(undefined4 *)(iVar4 + 0x10c) = *(undefined4 *)(in_ECX + 0x10c);
  puVar5 = (undefined4 *)operator_new(0x10);
  if (puVar5 == (undefined4 *)0x0) {
    puVar5 = (undefined4 *)0x0;
  }
  else {
    CMessage::CMessage(param_1[0x17],param_1[0x17]);
    *puVar5 = &PTR_FUN_008487cc;
    puVar5[3] = iVar4;
  }
  CMessageHandler::AddMessage(puVar5,0);
  if (piVar3 != (int *)0x0) {
    (**(code **)*piVar3)(1);
  }
  operator_delete(puVar1);
  *(undefined4 *)(in_ECX + 0x110) = 1;
  return 1;
}
```

## Callers

- 0x50C050 CMessageSpritePetrify::Run (call at 0x50C15B)
- 0x849B5C (not in a function)

## Callees

- 0x45DEA0 CMessage::CMessage
- 0x48C800 CGameEffect::DecodeEffect
- 0x4F7500 CMessageHandler::AddMessage
- 0x7FC95B operator_new
- 0x7FC984 operator_delete

## Notes

## Emulation

- `cut0-f0-a5-d1-s0-clear`: EQUAL(state)
- `cut0-f0-a5-d1-s1-clear`: EQUAL(state)
- `cut0-f0-a5-d1000-s0-clear`: EQUAL(state)
- `cut0-f0-a5-d1000-s1-clear`: EQUAL(state)
- `cut0-f1-a5-d1-s0-clear`: EQUAL(state)
- `cut0-f1-a5-d1-s1-clear`: EQUAL(state)
- `cut0-f1-a5-d1000-s0-clear`: EQUAL(state)
- `cut0-f1-a5-d1000-s1-clear`: EQUAL(state)
- `cut1-f0-a5-d1-s0-clear`: EQUAL
- `cut1-f0-a5-d1-s1-clear`: EQUAL
- `cut1-f0-a5-d1000-s0-clear`: EQUAL
- `cut1-f0-a5-d1000-s1-clear`: EQUAL
- `cut1-f1-a5-d1-s0-clear`: EQUAL
- `cut1-f1-a5-d1-s1-clear`: EQUAL
- `cut1-f1-a5-d1000-s0-clear`: EQUAL
- `cut1-f1-a5-d1000-s1-clear`: EQUAL
- `cut2-f0-a5-d1-s0-clear`: EQUAL(state)
- `cut2-f0-a5-d1-s1-clear`: EQUAL(state)
- `cut2-f0-a5-d1000-s0-clear`: EQUAL(state)
- `cut2-f0-a5-d1000-s1-clear`: EQUAL(state)
- `cut2-f1-a5-d1-s0-clear`: EQUAL(state)
- `cut2-f1-a5-d1-s1-clear`: EQUAL(state)
- `cut2-f1-a5-d1000-s0-clear`: EQUAL(state)
- `cut2-f1-a5-d1000-s1-clear`: EQUAL(state)

Case module: tools/emu/cases/c4bafe0.py

The Death effect carries this effect's source (0x4BB098), not the victim; ours lost it until 2026-12-25.
