---
address: 0x5FADD0
name: CScreenConnection::EngineInitialized
kind: trace
trace_source: emu c5fadd0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:e404df6748881e083ce60732c2e2a7875185017743ed9d4660c11fa97236d8d1 at:0bd7ce2c70d2 sets=4 equal=4
ghidra_version: 12.1.4
---

# 0x5FADD0 CScreenConnection::EngineInitialized

## Decompiled (Ghidra)

```c
/* WARNING: Removing unreachable block (ram,0x005fae95) */

void CScreenConnection::EngineInitialized(void)

{
  int in_ECX;
  byte bVar1;
  int iVar2;
  undefined4 in_stack_ffffffdc;
  undefined4 in_stack_ffffffe0;
  undefined4 uVar3;
  int local_8;
  int local_4;
  
  uVar3 = *(undefined4 *)(DAT_008cf6dc + 0x4a28);
  CResRef::CResRef(s_GUICONN_008b3388);
  CUIManager::fInit(in_ECX,in_stack_ffffffdc,in_stack_ffffffe0,uVar3);
  if (*(int *)(DAT_008cf6dc + 0x4a28) == 0) {
    local_8 = (int)(DAT_008ba31c - 800) / 2;
    local_4 = (int)(DAT_008ba31e - 600) / 2;
  }
  else {
    local_8 = (DAT_008ba31c >> 1) - 800;
    local_4 = (DAT_008ba31e >> 1) - 600;
  }
  CUIManager::ShiftPanels(&local_8);
  bVar1 = 0;
  iVar2 = 0;
  do {
    CUIManager::AddPanel(iVar2 + 0x49b4 + DAT_008cf6dc);
    bVar1 = bVar1 + 1;
    iVar2 = iVar2 + 0x1c;
  } while (bVar1 < 4);
  uVar3 = 0;
  *(undefined4 *)(in_ECX + 0xfa) = 0;
  CUIManager::GetPanel(1);
  CUIPanel::SetActive(uVar3);
  uVar3 = 0;
  CUIManager::GetPanel(3);
  CUIPanel::SetActive(uVar3);
  uVar3 = 0;
  CUIManager::GetPanel(4);
  CUIPanel::SetActive(uVar3);
  uVar3 = 0;
  CUIManager::GetPanel(6);
  CUIPanel::SetActive(uVar3);
  uVar3 = 0;
  CUIManager::GetPanel(7);
  CUIPanel::SetActive(uVar3);
  uVar3 = 0;
  CUIManager::GetPanel(8);
  CUIPanel::SetActive(uVar3);
  uVar3 = 0;
  CUIManager::GetPanel(0xb);
  CUIPanel::SetActive(uVar3);
  uVar3 = 0;
  CUIManager::GetPanel(5);
  CUIPanel::SetActive(uVar3);
  uVar3 = 0;
  CUIManager::GetPanel(0xc);
  CUIPanel::SetActive(uVar3);
  uVar3 = 0;
  CUIManager::GetPanel(0x15);
  CUIPanel::SetActive(uVar3);
  uVar3 = 0;
  CUIManager::GetPanel(0x13);
  CUIPanel::SetActive(uVar3);
  uVar3 = 0;
  CUIManager::GetPanel(0x14);
  CUIPanel::SetActive(uVar3);
  uVar3 = 0;
  CUIManager::GetPanel(0x16);
  CUIPanel::SetActive(uVar3);
  uVar3 = 0;
  CUIManager::GetPanel(0x17);
  CUIPanel::SetActive(uVar3);
  uVar3 = 0;
  CUIManager::GetPanel(0x18);
  CUIPanel::SetActive(uVar3);
  uVar3 = 0;
  CUIManager::GetPanel(0x19);
  CUIPanel::SetActive(uVar3);
  iVar2 = DAT_008cf6dc;
  *(undefined4 *)(DAT_008cf6dc + 0x95a) = 0x588c135f;
  *(undefined4 *)(iVar2 + 0x95e) = 0x4a020b15;
  *(undefined4 *)(iVar2 + 0x962) = 0x69042d8f;
  *(undefined4 *)(iVar2 + 0x966) = 0x4e90e27b;
  *(undefined1 *)(iVar2 + 0x96a) = 1;
  return;
}
```

## Callers

- 0x852EDC (not in a function)

## Callees

- 0x4D3980 CUIPanel::SetActive
- 0x4D3B80 CUIManager::fInit
- 0x4D3DE0 CUIManager::AddPanel
- 0x4D4000 CUIManager::GetPanel
- 0x4D46F0 CUIManager::ShiftPanels
- 0x78A990 CResRef::CResRef

## Notes

4 sets, found by the search in that module; they reach 42 of the 44
basic blocks of the original.
No set reaches 0x5FAE95, 0x5FAEA6 (CUIManager::AddPanel). The callees are stand-ins that record their
receiver and arguments; what the function writes is compared byte by byte.

## Emulation

- `draw-0`: EQUAL
- `draw-1`: EQUAL
- `draw-2`: EQUAL
- `draw-3`: EQUAL

Case module: tools/emu/cases/c5fadd0.py
