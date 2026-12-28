"""0x6464E0 CUIControlButtonMapNoteFlagChoice::CUIControlButtonMapNoteFlagChoice, in a made-up world (tools/emu/world.py).

14 sets; they reach 39 of the 43 basic blocks of the original.
draw-0, draw-1, draw-2, draw-3, draw-4, draw-5 and resref-match were found
by the search in that module; the other seven are written by hand.

What the ctor does: the base ctor (0x4D59D0), the vtable 0x8568F0, then
CVidCell::SetResRef (0x58FC70) inlined with its two
CResHelper<T, N>::SetResRef bodies (CVidCell+0xAC for the cell,
CVidCell+0xB4 = m_header for the header), both against the temp
CResRef("FLAG1") made from the literal at 0x8A8580 by 0x78A990; then
m_bDoubleSize = manager+0xAA (this+0x128), and the unsigned BYTE test
nNumberSequences > m_nID - 4 (0x64670E/0x646710).
The side-by-side read of the listing against src/CScreenMap.cpp:2536,
src/CVidCell.cpp:4493 and src/CRes.h:93 found no difference.

resref-match and both-same pin this.m_cVidCell.cResRef (this+0xFE) to
b'FLAG1\0\0\0', so the first compare (0x646553/0x64655D) is equal and the
skip arm runs. both-same also pins the two resref dwords of the embedded
header helper (this+0x10E/0x112: 'this.m_cVidCell.m_header.0x8' and '.0xc',
little endian 'FLAG' and '1\0\0\0'), so the second compare
(0x646619/0x646621) is equal too and no resource is asked for at all.
header-same pins only the header dwords: the first helper runs its whole
body and the second one is skipped at 0x646627 (the block 0x646621 that the
old note called out of reach: the dwords of a CResRef leaf cannot be
pinned one by one, the bytes can).
draw-1 / draw-3: the first / the second GetResObject answers NULL.
loading-zero: both bLoading flags 0, so the two CancelRequest calls are
skipped (0x64658D and 0x64664F taken).
id-wrap-then, id-wrap-else, id-wrap-trunc: m_nID 2 makes nSequence 0xFE
(BYTE m_nID - 4, 0x6466FE/0x646706); the test is unsigned on the low byte,
so 0xFF takes the then arm and 0xFE takes the else arm, and 0x100 is cut to
0 and takes the else arm too. id-wrap-then plants the five frame members
and field_66E so all five frame stores (this+0x12C, 0x12E, 0x130, 0x666,
0x668) show; id-wrap-else plants field_66E 1 so the FALSE store to
this+0x66E shows. id-4-then: m_nID 4, one sequence, SequenceSet(0).

Not tested here:
- 0x6465AA/0x6465C5 and 0x64666C/0x646687, the empty-resref arms of the
  two helpers: dead by construction, they guard temp == "" (0x78ABB0) and
  the temp is CResRef("FLAG1"), never empty.
- the base ctor 0x4D59D0, CRes::CancelRequest 0x77E370, CDimm::GetResObject
  0x786DF0, CRes::Request, CVidCell::GetNumberSequences 0x7ADF40,
  CVidCell::SequenceSet 0x7AE290 and the CResRef functions 0x78A990,
  0x78AB40, 0x78ABB0, 0x78AC30, 0x78AD40 are stubs: the sets compare which
  of them runs with what arguments and what the ctor stores, not what they
  do (each has its own case).
- the CancelRequest blocks 0x64658F and 0x646651 (guards 0x64656B and
  0x64662D) run only because the search planted a pRes, a non-empty
  resref and bLoading 1 into the control. In the game the control is made
  with new (CUIControlFactory.cpp:2545) and has stored no resource before
  this ctor.
- m_bDoubleSize is 1 only in draw-5, 0 in the other sets.

Without the fix (commit 5f2457cc5) the sets draw-0, draw-1, draw-2, draw-3,
draw-4, draw-5 differ.
"""
import world

CASE = world.case(0x6464E0, 654, 'CUIControlButtonMapNoteFlagChoice', 'CUIControlButtonMapNoteFlagChoice::CUIControlButtonMapNoteFlagChoice')

T = {
    'GetResObject#0.ret:type': 'CResCell*',
    'GetResObject#1.ret:type': 'CResCell*',
    'GetResObject#2.ret:type': 'CResCell*',
}

SETS = {
    'draw-0': {'seed': 7, 'set': dict(T)},
    'draw-1': {'seed': 0, 'set': dict(T, **{'GetResObject#0.ret': 0})},
    'draw-2': {'seed': 8, 'set': dict(T)},
    'draw-3': {'seed': 0, 'set': dict(T, **{'GetResObject#1.ret': 0})},
    'draw-4': {'seed': 24, 'set': dict(T)},
    'draw-5': {'seed': 9, 'set': dict(T)},
    'resref-match': {'seed': 7, 'set': dict(T, **{'this.m_cVidCell.cResRef': b'FLAG1\x00\x00\x00'})},
    'both-same': {'seed': 7, 'set': dict(T, **{
        'this.m_cVidCell.cResRef': b'FLAG1\x00\x00\x00',
        'this.m_cVidCell.m_header.0x8': 0x47414C46,
        'this.m_cVidCell.m_header.0xc': 0x31,
    })},
    'header-same': {'seed': 7, 'set': dict(T, **{
        'this.m_cVidCell.m_header.0x8': 0x47414C46,
        'this.m_cVidCell.m_header.0xc': 0x31,
    })},
    'loading-zero': {'seed': 7, 'set': dict(T, **{
        'this.m_cVidCell.bLoading': 0,
        'this.m_cVidCell.m_header.0x0': 0,
    })},
    'id-wrap-then': {'seed': 7, 'set': dict(T, **{
        'this.field_66E': 1,
        'this.m_nNormalFrame': 5,
        'this.m_nPressedFrame': 9,
        'this.m_nDisabledFrame': 7,
        'this.m_nSelectedFrame': 8,
        'this.m_nNotSelectedFrame': 6,
        'this.m_nID': 2,
        'GetNumberSequences#0.ret': 255,
    })},
    'id-wrap-else': {'seed': 7, 'set': dict(T, **{
        'this.field_66E': 1,
        'this.m_nID': 2,
        'GetNumberSequences#0.ret': 254,
    })},
    'id-wrap-trunc': {'seed': 7, 'set': dict(T, **{
        'this.field_66E': 1,
        'this.m_nID': 2,
        'GetNumberSequences#0.ret': 256,
    })},
    'id-4-then': {'seed': 7, 'set': dict(T, **{
        'this.field_66E': 1,
        'this.m_nID': 4,
        'GetNumberSequences#0.ret': 1,
    })},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
