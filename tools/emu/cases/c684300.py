"""0x684300 CUIControlButtonStoreRequesterDone::~CUIControlButtonStoreRequesterDone, in a made-up world (tools/emu/world.py).

4 sets: the 3 search sets reach 7 of the 8 basic blocks; null-text pins
m_pText (+0x13A) to 0 so the `test eax,eax / je 0x684354` at 0x684333 takes
the jump - the exe then skips the CString-array delete (0x7E78DE helper +
0x7FC984 operator delete, absent from the --one trace) and enters 0x684354
as a TB start; the search sets reach it only by FALLTHROUGH from the
not-taken je, which never counts.  0x684354 is the CVidFont-family dtor
call site (0x792D10, member at +0x13E), not a separate unreachable dtor.
Ours' empty dtor body plus the implicit member dtors and the base
~CUIControlButton `delete[] m_pText` (src/CUIControlButton.cpp:105) guard
the NULL the same way.
"""
import world

CASE = world.case(0x684300, 151, 'CUIControlButtonStoreRequesterDone', 'CUIControlButtonStoreRequesterDone::~CUIControlButtonStoreRequesterDone')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'null-text': {'seed': 0, 'set': {'this.m_pText': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
