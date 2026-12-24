"""0x4CAE30 CGameStatsRes::CGameStatsRes() - differential emu case.

Exe shape (objdump 0x4CAE30-0x4CAE7D, 28 instrs):
  SEH frame (push -1; push 0x813DD8; fs:[0]); esi = this; edi = this+4
  call 0x78A960 CResRef::CResRef() default ctor at this+4
  [esi] = 0x84C688 (vptr)
  push 0x8C5CF8; lea eax,[esp+0x10]; push eax; mov ecx,edi;
    call 0x78AD40 CResRef::operator=  - SRET-thiscall (Task 203):
    hidden ret-temp is stack arg 0, the empty CString at 0x8C5CF8
    is the single real argument
  word [esi+0xC] = 0 (m_nTimesUsed)
  eax = this; ret (thiscall, no stack args)

Ours (src/CGameStatsSprite.cpp:6): m_cResRef = "" (operator=
inlined by MSVC, Task 191 precedent) + m_nTimesUsed = 0.  Layout is
pinned by static_assert(sizeof(CGameStatsRes)==0xE) with #pragma
pack(push, 2): vptr@0, CResRef@4, SHORT m_nTimesUsed@0xC.

Fixture: no stubs at all - both sides run native.  The exe's
out-of-line operator= reads the empty CString in its own image
(0x8C5CF8 -> pchData inside .data, mapped verbatim) and ours
inlines the same zero-fill; recorded call lists only include
STUBBED callees, so the out-of-line-vs-inline call-shape
difference cannot DIFF the call stream (Task 208 mechanism).
vptr_norm=True zaps the vtable stores (exe 0x84C688 vs ours'
own vtable, Task 184 precedent); SEH/TIB writes are dropped by
the default keep().

The three sets vary the preseed byte so every ctor store flips a
known value (garbage-ff), coincides with the written value
(zero-seed), or takes a third pattern (pattern-5a).
"""

CASE = {
    'name': 'CGameStatsRes::CGameStatsRes()',
    'short': 'CGameStatsRes ctor: vptr + empty CResRef + zero word',
    'exe': 0x4CAE30,
    'ours': ('map', '??0CGameStatsRes@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CGameStatsRes',
    'this_size': 0xE,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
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
