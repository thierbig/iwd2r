---
address: 0x5FBEF0
name: CScreenConnection::TimerSynchronousUpdate
kind: trace
trace_source: emu c5fbef0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:b38df347991a6e07d6040c455b31b61737ba1c0a2694d07a63d80adf258db145 at:a61baa25e900 sets=7 equal=7
ghidra_version: 12.1.4
---

# 0x5FBEF0 CScreenConnection::TimerSynchronousUpdate

## Decompiled (Ghidra)

```c
void CScreenConnection::TimerSynchronousUpdate(void)

{
  short sVar1;
  undefined1 uVar2;
  uint uVar3;
  int in_ECX;
  int local_4;
  
  if (*(int *)(in_ECX + 0xfa2) != 0) {
    (**(code **)(*DAT_00906908 + 0x9c))(0xffffffff,0,0);
    return;
  }
  local_4 = in_ECX;
  if (*(char *)(in_ECX + 0x497) == '\x01') {
    CNetwork::RemoveInitializeConnection();
    *(undefined1 *)(in_ECX + 0x497) = 0;
  }
  if ((*(char *)(in_ECX + 0x49a) == '\x01') && (*(char *)(in_ECX + 0x498) == '\0')) {
    CVideo::SetExclusiveMode(*(undefined1 *)(in_ECX + 0x499));
    *(undefined1 *)(in_ECX + 0x498) = 1;
    return;
  }
  if ((*(char *)(in_ECX + 0x4b7) == '\x01') && (*(char *)(in_ECX + 0x4b8) == '\0')) {
    local_4 = 0;
    uVar2 = CNetwork::JoinSelectedSession(&local_4);
    *(int *)(in_ECX + 0x4ba) = local_4;
    *(undefined1 *)(in_ECX + 0x4be) = uVar2;
    *(undefined1 *)(in_ECX + 0x4b8) = 1;
  }
  if (0 < *(int *)(in_ECX + 0x48e)) {
    if (*(int *)(in_ECX + 0x48e) == 1) {
      CNetwork::EnumerateServiceProviders();
    }
    *(int *)(in_ECX + 0x48e) = *(int *)(in_ECX + 0x48e) + -1;
  }
  if (*(int *)(in_ECX + 0xf9e) == 1) {
    (**(code **)(**(int **)(*(int *)(DAT_008cf6d8 + 0x3c4) + 4) + 0xb4))(0,0);
  }
  else {
    CUIManager::Render();
  }
  (**(code **)(**(int **)(in_ECX + 4) + 0xb8))(1);
  RenderTorch();
  if ((*(int *)(in_ECX + 0xf9a) != 0) &&
     ((*(int *)(in_ECX + 0x452) == 0 || (*(int *)(*(int *)(in_ECX + 0x452) + 8) == 0)))) {
    sVar1 = *(short *)(in_ECX + 0xf84);
    uVar3 = CVidCell::GetSequenceLength(*(undefined2 *)(in_ECX + 0xf86),0);
    if (sVar1 + 1 < (int)(uVar3 & 0xff)) {
      (*(code *)**(undefined4 **)(in_ECX + 0xec0))();
      return;
    }
    CVidCell::FrameSet(0);
  }
  return;
}
```

## Callers

- 0x852F80 (not in a function)

## Callees

- 0x4D4540 CUIManager::Render
- 0x5FB020 CScreenConnection::RenderTorch
- 0x795630 CVideo::SetExclusiveMode
- 0x7A5340 CNetwork::EnumerateServiceProviders
- 0x7A5720 CNetwork::RemoveInitializeConnection
- 0x7A64B0 CNetwork::JoinSelectedSession
- 0x7ADAE0 CVidCell::GetSequenceLength
- 0x7ADFF0 CVidCell::FrameSet

## Notes

Read against the disassembly line by line, all branches.

2026-12-22: ours holds the UI manager's lock while it looks at the popup stack for the torch; the
exe holds none. Same gap as CScreenCreateChar::TimerSynchronousUpdate (0x607A40).

7 sets, found by the search in that module; they reach 31 of the 33
basic blocks of the original.
No set reaches 0x5FC065, 0x5FC06B. The callees are stand-ins that record their
receiver and arguments; what the function writes is compared byte by byte.

## Emulation

- `draw-0`: EQUAL
- `draw-1`: EQUAL
- `draw-2`: EQUAL
- `draw-3`: EQUAL
- `draw-4`: EQUAL
- `draw-5`: EQUAL
- `draw-6`: EQUAL

Case module: tools/emu/cases/c5fbef0.py

