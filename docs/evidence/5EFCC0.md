---
address: 0x5EFCC0
name: CScreenCharacter::sub_5EFCC0
kind: trace
trace_source: emu c5efcc0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:27795dc69794e28ea39d1511e97fd184ff3501b84b7de124018b275d201f5f71 at:f4d2b950f7be sets=18 equal=18
ghidra_version: 12.1.4
parity_waiver: "asm lints 2026-12-12 task97: the one asm flag is CString_Destruct (0x7FCC1A) -- a real call (listing 0x5eff54 / 0x5eff65, five sites total) but VC6 CString runtime machinery; ours runs the compat mfc_string.h equivalent instead of porting runtime bodies (47B150.md / 4AB370.md precedent, same waiver shape).  In the emu case it is stubbed at the real exe address and inline_ok (case waiver 4: fire counts differ one-sided -- the exe lets several arms' temps fall to shared destruct tails while ours destructs every arm through the 0x4205b3 jmp thunk -- so the per-arm dtor counts stay out of the compared stream; arm selection is pinned by the compared fmt literal bytes).  lints RE004 x2 (L10743 sub_5EFCC0, L10788 sub_5EFB60): both functions are understood (this evidence, the emu case, the unit test; 0x5EFB60 is ported in the same file and gets its own emu row in this batch), but the Ghidra-side rename is out of this lane; precedents 47B150 and 4AB370 landed with the same accepted warning.  lints RE003 x12 (the (LPCSTR)FetchString(...) casts at the fprintf sites): LPCSTR is CString's char*-conversion operator -- the exact value the exe also passes (its `mov (%eax),%ecx` deref of the fetched temp, listing 0x5efd1d / 0x5efd4f), so the IntelliSense/Unicode trap the lint guards against does not apply; no CString is constructed from these pointers."
---

# 0x5EFCC0 CScreenCharacter::sub_5EFCC0

One item's line of the text character-sheet listing: static __cdecl
void return `(FILE* file, CItem* pItem, BYTE bEquipped, BYTE
bDescription)`.  `GetUsageCount(0)` and the identified flag bit select
one of eight fprintf arms; `bDescription` appends the description
block (0x5EFB60) and a `"\n\n\n"` fputs tail.

## Decompiled (Ghidra)

```c
void FUN_005efcc0(undefined4 param_1,int param_2,char param_3,char param_4)

{
  int iVar1;
  ushort uVar2;
  undefined4 uVar3;
  undefined4 *puVar4;
  undefined4 *puVar5;
  undefined1 local_14 [4];
  undefined1 local_10 [4];
  void *local_c;
  undefined1 *puStack_8;
  undefined4 local_4;
  
  iVar1 = param_2;
  local_4 = 0xffffffff;
  puStack_8 = &LAB_00827c30;
  local_c = ExceptionList;
  ExceptionList = &local_c;
  uVar2 = CItem::GetUsageCount(0);
  if (uVar2 < 2) {
    if ((*(byte *)(iVar1 + 0x20) & 1) == 0) {
      if (param_3 == '\0') {
        puVar4 = (undefined4 *)CBaldurEngine::FetchString(local_10,0x42d4);
        local_4 = 3;
        uVar3 = CItem::GetGenericName();
        puVar5 = (undefined4 *)CBaldurEngine::FetchString(local_14,uVar3);
        FUN_007e89c1(param_1,s_____s____s_008b31a8,*puVar5,*puVar4);
        CString_Destruct();
        local_4 = 0xffffffff;
      }
      else {
        puVar4 = (undefined4 *)CBaldurEngine::FetchString(&param_2,0x42d4);
        local_4 = 2;
        uVar3 = CItem::GetGenericName();
        puVar5 = (undefined4 *)CBaldurEngine::FetchString(&param_3,uVar3);
        FUN_007e89c1(param_1,s_____s____s___008b31b4,*puVar5,*puVar4);
        CString_Destruct();
        local_4 = 0xffffffff;
      }
    }
    else if (param_3 == '\0') {
      uVar3 = CItem::GetGenericName();
      puVar4 = (undefined4 *)CBaldurEngine::FetchString(&param_3,uVar3);
      FUN_007e89c1(param_1,s_____s_008b31c4,*puVar4);
    }
    else {
      uVar3 = CItem::GetGenericName();
      puVar4 = (undefined4 *)CBaldurEngine::FetchString(&param_3,uVar3);
      FUN_007e89c1(param_1,s_____s___008b31cc,*puVar4);
    }
  }
  else if ((*(byte *)(iVar1 + 0x20) & 1) == 0) {
    if (param_3 == '\0') {
      puVar4 = (undefined4 *)CBaldurEngine::FetchString(&param_2,0x42d4);
      local_4 = 1;
      uVar3 = CItem::GetGenericName();
      puVar5 = (undefined4 *)CBaldurEngine::FetchString(&param_3,uVar3);
      FUN_007e89c1(param_1,s_____s___d_____s_008b31d8,*puVar5,uVar2,*puVar4);
      CString_Destruct();
      local_4 = 0xffffffff;
    }
    else {
      puVar4 = (undefined4 *)CBaldurEngine::FetchString(&param_2,0x42d4);
      local_4 = 0;
      uVar3 = CItem::GetGenericName();
      puVar5 = (undefined4 *)CBaldurEngine::FetchString(&param_3,uVar3);
      FUN_007e89c1(param_1,s_____s___d_____s___008b31ec,*puVar5,uVar2,*puVar4);
      CString_Destruct();
      local_4 = 0xffffffff;
    }
  }
  else if (param_3 == '\0') {
    uVar3 = CItem::GetGenericName();
    puVar4 = (undefined4 *)CBaldurEngine::FetchString(&param_3,uVar3);
    FUN_007e89c1(param_1,s_____s___d__008b3200,*puVar4,uVar2);
  }
  else {
    uVar3 = CItem::GetGenericName();
    puVar4 = (undefined4 *)CBaldurEngine::FetchString(&param_3,uVar3);
    FUN_007e89c1(param_1,s_____s___d____008b320c,*puVar4,uVar2);
  }
  CString_Destruct();
  if (param_4 != '\0') {
    uVar3 = CItem::GetDescription();
    FUN_005efb60(param_1,uVar3);
    FUN_007e8973(&DAT_008b31a4,param_1);
  }
  ExceptionList = local_c;
  return;
}
```

## Binary (objdump)

- Entry 0x5efcc0: SEH frame (scope table 0x827c30, `mov %fs:0x0,%eax`
  / push / `mov %esp,%fs:0x0` 0x5efcc0-0x5efcce), `sub $0x8,%esp`,
  saves ebx/esi/edi; esi = pItem (`mov 0x24(%esp),%esi` 0x5efcda).
- Usage count: `push $0x0` 0x5efcdf + `mov %esi,%ecx` 0x5efce1 +
  call CItem::GetUsageCount 0x4e84b0 (0x5efce3); the WORD return is
  zero-extended into edi (`xor %edi,%edi` 0x5efce8, `mov %ax,%di`
  0x5efcea, `and $0xffff,%edi` 0x5efcf0).
- Branch ladder: flag byte `mov 0x20(%esi),%al` 0x5efced;
  `cmp $0x1,%edi` + `jle 0x5efe38` (uses < 2) 0x5efcf6-0x5efcf9;
  `test $0x1,%al` (identified bit) 0x5efcff; bEquipped reloaded
  per arm from the stack arg (e.g. `mov 0x2c(%esp),%al` 0x5efd01).
- u>=2 identified arms (0x5efd07 equipped / 0x5efd3f unequipped --
  the `jle` fall-through): GetGenericName 0x4e9b10, FetchString
  0x427b60 (0x5efd18 / 0x5efd4a), chars deref `mov (%eax),%ecx`
  0x5efd1d / `mov (%eax),%eax` 0x5efd4f, fprintf-helper 0x7e89c1
  with fmts 0x8b320c / 0x8b3200 (pushed 0x5efd28 / 0x5efd5a) plus
  the uses count (`push %edi` 0x5efd22 / 0x5efd54); each arm
  caller-pops its window (`add $0x10,%esp` 0x5efd33 / 0x5efd65) and
  jmps to the shared tail 0x5eff65.
- u<2 arms: the `jle` target 0x5efe38 re-tests the flag byte
  (`test $0x1,%al` 0x5efe38); the identified pair prints fmts
  0x8b31c4 / 0x8b31cc straight off one FetchString temp, the
  unidentified pair runs the NOTID fetch below.
- Unidentified arms fetch the NOTID strref constant: `push $0x42d4`
  0x5efd73 (uses<2) and 0x5efeaa, FetchString on a second stack temp,
  then fprintf-helper with fmt 0x8b31a8 / 0x8b31b4 / 0x8b31d8 /
  0x8b31ec (e.g. the shared tail at 0x5eff42-0x5eff48 pushes the
  NOTID chars, name chars, fmt 0x8b31a8, file); both CString temps
  are destructed by CString_Destruct 0x7fcc1a at 0x5eff54 / 0x5eff65
  (three further sites 0x5efdc3 / 0x5efe22 / 0x5efef9 serve the
  other unidentified arms).
- Description tail: bDescription `mov 0x30(%esp),%al` + `test %al`
  0x5eff6a/0x5eff6e; GetDescription 0x4e9fd0 (`mov %esi,%ecx` +
  call 0x5eff72-0x5eff74), sub_5EFB60 0x5efb60 (0x5eff7b), fputs
  helper 0x7e8973 with chars DAT_008b31a4 (`push $0x8b31a4`
  0x5eff81, call 0x5eff86), `add $0x10,%esp`.
- Epilogue: restore fs:0 (`mov 0x14(%esp),%ecx` 0x5eff8e, `mov
  %ecx,%fs:0x0` 0x5eff95), pop ebx/esi/edi, `add $0x14,%esp`, plain
  `ret` 0x5eff9f -- cdecl, the caller pops all four stack args.

## Callers

- 0x5EFFD0 FUN_005effd0 (call at 0x5F6196)
- 0x5EFFD0 FUN_005effd0 (call at 0x5F61B1)
- 0x5EFFD0 FUN_005effd0 (call at 0x5F61CD)
- 0x5EFFD0 FUN_005effd0 (call at 0x5F61E9)
- 0x5EFFD0 FUN_005effd0 (call at 0x5F6223)
- 0x5EFFD0 FUN_005effd0 (call at 0x5F624D)
- 0x5EFFD0 FUN_005effd0 (call at 0x5F6269)
- 0x5EFFD0 FUN_005effd0 (call at 0x5F6285)
- 0x5EFFD0 FUN_005effd0 (call at 0x5F62A1)
- 0x5EFFD0 FUN_005effd0 (call at 0x5F62BD)
- 0x5EFFD0 FUN_005effd0 (call at 0x5F6318)
- 0x5EFFD0 FUN_005effd0 (call at 0x5F638C)
- 0x5EFFD0 FUN_005effd0 (call at 0x5F63E4)
- 0x5EFFD0 FUN_005effd0 (call at 0x5F6442)

## Callees

- 0x427B60 CBaldurEngine::FetchString
- 0x4E84B0 CItem::GetUsageCount
- 0x4E9B10 CItem::GetGenericName
- 0x4E9FD0 CItem::GetDescription
- 0x5EFB60 FUN_005efb60
- 0x7E8973 FUN_007e8973
- 0x7E89C1 FUN_007e89c1
- 0x7FCC1A CString_Destruct

## Notes

`static void CScreenCharacter::sub_5EFCC0(FILE* file, CItem* pItem, BYTE
bEquipped, BYTE bDescription)` (__cdecl): an item's line of the text
character sheet. Uses below 2 (GetUsageCount(0)): "-- %s\n" / "-- %s *\n"
(equipped), unidentified (m_flags & 1 clear) "-- %s - %s" with string
17108 "NOT IDENTIFIED"; else "-- %s (%d)" with the uses. With
`bDescription` the description (0x5EFB60) and "\n\n\n".

Tests: tests/test_ui_misc.cpp "character screen: the text character
sheet's lines" (equipped, unidentified, a stack of ten bolts).

## Oracle

`python3 -I tools/oracle.py emu 0x5EFCC0 --build` -- case c5efcc0,
18 sets: the full arm matrix u{1,2} x identified{0,1} x
equipped{0,1} x description{0,1} plus the u=0 boundary below the <2
branch and u=3 above the >=2 boundary.  All 18 EQUAL (2026-12-12,
after a clean rebuild of ours).  The fprintf/fputs format-literal
slots compare the pointed-to bytes via the machine.py `arg_cstr`
deref -- raw pointer tokens live in each image's own data and can
never compare EQUAL (case waiver 1; all nine literal pairs
byte-verified ours-.rdata 0xc689c8..0xc68a48 vs exe-.data
0x8b31a4..0x8b320c).

## Emulation

- `u1-id0-eq0-d0`: EQUAL
- `u1-id0-eq0-d1`: EQUAL
- `u1-id0-eq1-d0`: EQUAL
- `u1-id0-eq1-d1`: EQUAL
- `u1-id1-eq0-d0`: EQUAL
- `u1-id1-eq0-d1`: EQUAL
- `u1-id1-eq1-d0`: EQUAL
- `u1-id1-eq1-d1`: EQUAL
- `u2-id0-eq0-d0`: EQUAL
- `u2-id0-eq0-d1`: EQUAL
- `u2-id0-eq1-d0`: EQUAL
- `u2-id0-eq1-d1`: EQUAL
- `u2-id1-eq0-d0`: EQUAL
- `u2-id1-eq0-d1`: EQUAL
- `u2-id1-eq1-d0`: EQUAL
- `u2-id1-eq1-d1`: EQUAL
- `u0-id0-eq0-d0`: EQUAL
- `u3-id1-eq1-d1`: EQUAL

Case module: tools/emu/cases/c5efcc0.py

