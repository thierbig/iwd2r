"""0x712370 CCreatureFile::CCreatureFile() - differential emu case.

Exe shape (capstone 0x712370-0x7123a6, 16 instrs, no SEH frame):
  sub esp,8; esi = this; edi = this+8
  mov ecx,edi; call 0x78A960 CResRef::CResRef() default ctor at this+8
  push 0x8C5CF8; lea eax,[esp+0xC]; push eax; mov ecx,edi;
    mov dword [esi+4],0;
    call 0x78AD40 CResRef::operator=(const char*) - SRET-thiscall
    (Task 203): hidden ret-temp is stack arg 0 (&scratch), the
    empty CResRef global at 0x8C5CF8 is the single real argument
  pop edi; mov dword [esi],0; eax = this; add esp,8; ret
  (thiscall, no stack args; NO vptr store - CCreatureFile has no
  virtual functions, grep of src/CCreatureFile.h confirms)

Ours (src/CCreatureFile.cpp:3, empty ctor body - all init happens
in the CResHelper<CResCRE,1009> base ctor, which MSVC7.1 inlines):
  0x4a8430 cookie frame; edi = this
  lea ecx,[edi+8]; call 0x40e593 -> jmp ??0CResRef@@QAE@XZ (0x6f3420)
  push 0xc5150b ("" literal); lea eax,[ebp-0xC];
    mov dword [edi+4],0; push eax; lea ecx,[edi+8];
    call 0x4073f6 -> jmp ??4CResRef@@QAE?AV0@PBD@Z (0x6f3520)
  mov dword [edi],0; eax = edi; cookie check; ret
Identical store order to the exe: CResRef memset, pRes=0,
operator= memset, bLoading=0.  CResHelper layout (src/CRes.h):
BOOL bLoading@0, T* pRes@4, CResRef cResRef@8 -> this_size 0x10
(RESREF = BYTE[8], RESREF_SIZE 8, no vtable).

Callee names per the CALLEE NAMES rule: src/CResRef.cpp:3 pins
0x78A960, src/CResRef.cpp:185 pins 0x78AD40 (also corroborated by
src/CtrlAltDelete.cpp:382); ours' map symbols ??0CResRef@@QAE@XZ /
??4CResRef@@QAE?AV0@PBD@Z are the same overloads the exe calls.

Fixture: no stubs at all - both sides run native (Task 214
CGameStatsRes ctor precedent).  The exe's out-of-line operator=
reads the empty global in its own image (mapped verbatim) and ours
reads its own "" literal; recorded call lists only include STUBBED
callees, so the call-shape identity cannot DIFF (Task 208
mechanism) and the comparison is the write stream + final state.

The three sets vary the preseed byte so every ctor store flips a
known value (garbage-ff), coincides with the written value
(zero-seed), or takes a third pattern (pattern-5a).
"""

CASE = {
    'name': 'CCreatureFile::CCreatureFile()',
    'short': 'CCreatureFile ctor: CResRef@8 empty + pRes/bLoading zero',
    'exe': 0x712370,
    'ours': ('map', '??0CCreatureFile@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CCreatureFile',
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'extra': {},
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    res = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', res, CASE['this_size'], [])

    seed = inp.get('seed', 0xFF)
    m.set_this(0, bytes([seed]) * CASE['this_size'])
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))
    return m


SETS = {
    # All-0xFF preseed: every ctor store flips a byte (sensitivity).
    'garbage-ff': dict(),
    # Zero preseed: stores that coincide with the preseed must still
    # appear in the write stream.
    'zero-seed':  dict(seed=0x00),
    # Third distinct pattern.
    'pattern-5a': dict(seed=0x5A),
}
