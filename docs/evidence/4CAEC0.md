---
address: 0x4CAEC0
name: CGameStatsSprite::CGameStatsSprite()
  Read against the local objdump disassembly of IWD2.exe at
  0x4CAEC0-0x4CB05A (69 instrs); ours is ??0CGameStatsSprite@@QAE@XZ
  (src/CGameStatsSprite.cpp), layout pinned by
  static_assert(sizeof(CGameStatsSprite)==0x94).
kind: trace
trace_source: emu c4caec0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:87192d673982cb359e32bdebb2de02f3ece60dad4bff0548a08845dfac7c541b at:25e7e17225f0 sets=3 equal=3
ghidra_version: 12.1.4
---

# 0x4CAEC0 CGameStatsSprite::CGameStatsSprite()

`CGameStatsSprite::CGameStatsSprite()`, thiscall, no stack args,
eax = this.

## Disassembly reading

- SEH frame; then the compiler-built ARRAY construction runs BEFORE
  the ctor body (the exe's construct_array with elemsize 0xE, count 4
  per array, elem ctor 0x4CAE30, dtor 0x78E730) - ours runs the
  statically linked CRT vector-constructor iterator equivalent, the
  same shape. Geometry: two arrays of 4 x 0xE = 0x38 bytes spanning
  +0x24..+0x5C and +0x5C..+0x94.
- Per element the elem ctor (0x4CAE30, see 0x4CAE30) writes: CResRef
  dests at +0x28/+0x36/+0x44/+0x52 and +0x60/+0x6E/+0x7C/+0x8A, words
  at +0x30/+0x3E/+0x4C/+0x5A and +0x68/+0x76/+0x84/+0x92 - 8 elements
  total.
- The scalar body stores the vptr (+0), +4, +0xC, +8, +10..+20 in
  that order - ours' compiled ctor order matches the exe EXACTLY
  (VC6-family codegen of the same source order).

No-stubs fully-native case (construct_array real on the exe, CRT
iterator native on ours; recorded call lists only include STUBBED
callees, so the exe's out-of-line CResRef::operator= 0x78AD40 with
the empty CString 0x8C5CF8 vs ours' inlined copy cannot DIFF the
call stream, Task 208 mechanism). vptr_norm=True zaps the vtable
stores; SEH/TIB writes dropped by the default keep().

All three sets are EQUAL(state) - final values identical; the write
sequence differs only inside the per-element re-init loops by the
granularity/order mechanism named at 0x4CAE30 (exe: CResRef default
ctor as two dwords then the vptr, then the operator= re-clear as two
dwords; ours: vptr first, each CResRef clear qword-fused), plus the
per-image vptr values zapped by vptr_norm. The scalar store ORDER
matches, so only the element lanes produce ordering/granularity
differences; mechanism named, accepted per the batch ruling.

## Callers

CGameSprite stat-block construction (Bart's lane consumers call this;
this row only constructs the stats object itself).

## Callees

0x4CAE30 (elem ctor, x8) via construct_array/CRT iterator, dtor
0x78E730 for exception cleanup, CResRef ops 0x78A960/0x78AD40 - all
native, no stubs.

## Notes

Case c4caec0 allocates a 0x94-byte this block and varies only the
preseed byte. All three sets EQUAL(state):

- `garbage-ff` - preseed 0xFF: every store visible as a change.
- `zero-seed` - preseed 0x00: stores coincide with the existing bytes.
- `pattern-5a` - preseed 0x5A: a third distinct pattern.

## Emulation

- `garbage-ff`: EQUAL(state)
- `zero-seed`: EQUAL(state)
- `pattern-5a`: EQUAL(state)

Case module: tools/emu/cases/c4caec0.py

