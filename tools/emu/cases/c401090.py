"""0x401090 CResWED::CResWED -- plain ctor: base call, zero 7, vtable.

Vanilla (iwd2.exe):
  0x401090  push esi / mov esi,ecx
  0x401093  call 0x77E250 (CRes::CRes)
  0x40109A-CF  dword zero stores: [esi+0x68] (m_bParsed) first, then
            +0x50 +0x54 +0x58 +0x60 +0x64 +0x5c (m_pHeader, m_pLayers,
            m_pPolyHeader, m_pPolyList, m_pPolyPoints,
            m_pScreenSectionList -- note 0x5c LAST)
  0x4010AF  mov [esi],0x8475b0 (vtable, stored LAST)
  0x4010B5  mov eax,esi / pop esi / ret  (returns this)

Ours (src/CResWED.cpp ??0CResWED@@QAE@XZ at 0x6f44c0, iwd2r.map):
same body -- EH cookie spill, call base via ILT 0x418dbd ->
??0CRes@@QAE@XZ, the same seven zero stores at the SAME offsets
(no CRes packing drift for this class: the built binary reads
m_bParsed at [edi+0x68] and m_pHeader at +0x50, unlike
CResArea/CResCHR where our CRes compiles 0x14 larger -- precedents
c4022e0/c402530), then the vtable store.  KNOWN SHAPE DIFFERENCE
(Task-184 vptr_norm doctrine): ours stores the vtable FIRST (before
the zero stores), the exe stores it LAST, so the write sequences
differ in order only -> EQUAL(state).

Both sides call exactly one callee: the CRes base ctor.  It is
stubbed on BOTH sides (same name 'CRes::CRes') -- the exe body runs
an SEH frame, an inline zero helper 0x7e6c5e and an IAT call
0x8472d4 that has no bound import in the emu image, and absorbing it
also drops the base-class internals from the comparison (this case
is about the CResWED member init, not CRes's own fields).

Callees' member offsets are identical on both sides, so this_size
0x6c covers the whole object and every store lands inside the state
snapshot.
"""

import struct

CASE = {
    'name': 'CResWED::CResWED',
    'short': 'base ctor call; zero m_bParsed + 6 ptrs; vtable last (exe) '
             'vs first (ours)',
    'exe': 0x401090,
    'ours': ('map', '??0CResWED@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CResWED',
    'this_size': 0x6c,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'cresctor_orig': 0x77E250,
        'cresctor_ours': ('map', '??0CRes@@QAE@XZ'),
    },
    'returns': 'ptr',
}

SETS = {
    'plain-aa': dict(fill=0xAA),
    'plain-5a': dict(fill=0x5A),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x6c)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])

    # Dirty the whole object first so the zero stores are seen writing
    # over non-zero memory (the snapshot itself stays zero on both
    # sides, so the compare is store-sequence + final state).
    m.uc.mem_write(this, bytes([inp['fill']]) * CASE['this_size'])

    stub_common = {'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                   'arg_masks': [0]}
    m.add_stub(dict({'name': 'CRes::CRes', 'addr': addrs['cresctor_orig'],
                     'default': {'ret': 0}}, **stub_common))
    m.add_stub(dict({'name': 'CRes::CRes', 'addr': addrs['cresctor_ours'],
                     'default': {'ret': 0}}, **stub_common))
    return m
