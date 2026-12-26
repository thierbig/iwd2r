---
address: 0x5FBEC0
name: CChitin::GetStartUpGameSpyLocation
kind: trace
trace_source: emu c5fbec0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:51b491fa672f0257c504beba049c0e9874d87348fbf99842c8b94c29bcb949d1 at:9f6070e80bad sets=3 equal=3
ghidra_version: 12.1.4
---

# 0x5FBEC0 CChitin::GetStartUpGameSpyLocation

## Decompiled (Ghidra)

```c
CString * CChitin::GetStartUpGameSpyLocation(CString *sret)

{
  CString::CString(sret,(CString *)((int)in_ECX + 0x132));
  return sret;
}
```

Disassembly (0x5FBEC0..0x5FBEDE, ret 4): `push ecx / push esi`;
`mov esi,[esp+0xc]` (sret); `add ecx,0x132` (exe frozen member offset,
src/CChitin.h `/* 0132 */` + static_assert); `push ecx` (src CString&);
`mov ecx,esi` (copy-ctor receiver = sret); `mov dword [esp+8],0` (dead
saved-ecx slot, popped into ecx unused); `call 0x7fc98f`
(CString::CString(const CString&)); `mov eax,esi` (return sret);
`pop esi / pop ecx / ret 4`.

Ours (src/CChitin.cpp GetStartUpGameSpyLocation) is `return
m_sStartUpGameSpyLocation;` and compiles to the same sret-thiscall
shape.

## Notes

- Emu case tools/emu/cases/c5fbec0.py.  The only callee is the VC6
  CString copy ctor 0x7FC98F, paired with ours'
  `??0CString@@QAE@ABV0@@Z` (assign_ecx stub on both sides: it lands
  the member's m_pchData buffer pointer in the sret cell).  The real
  copy-ctor bodies are per-image refcount engine code and are not
  compared -- that is the one stubbed lane here.
- The member's data pointer is planted at BOTH the exe frozen 0x132
  and ours' live nested_offset(pdb, 'CChitin',
  ('m_sStartUpGameSpyLocation',)) -- union plant (c792fb0 pattern) --
  so either side's read sees the same pointer.  The copy-ctor arg (the
  member address) is a per-image lane and is masked 0 in the stub.
- Compared evidence per set: the 'arg:sret' region (the buffer pointer
  landing in the caller's cell) plus the 'ptr' return (eax == sret
  address on both sides), and the per-set pointer split.
- Sets: gs-populated (populated member), gs-populated-2 (second
  populated buffer, per-set pointer split), gs-empty-null (NULL data
  pointer copies through unchanged).  Expected EQUAL on every set.

## Emulation

- `gs-populated`: EQUAL
- `gs-populated-2`: EQUAL
- `gs-empty-null`: EQUAL

Case module: tools/emu/cases/c5fbec0.py
