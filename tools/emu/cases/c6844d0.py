"""0x6844D0 CUIControlButtonStoreRequesterCancel::~CUIControlButtonStoreRequesterCancel, in a made-up world (tools/emu/world.py).

4 sets: the 3 search sets reach 7 of the 8 basic blocks; null-text pins
m_pText (+0x13A) to 0 so the `test eax,eax / je 0x684524` at 0x684503 takes
the jump - the exe then skips the CString-array delete (0x7E78DE helper +
0x7FC984 operator delete, absent from the --one trace) and enters 0x684524
as a TB start; the search sets reach it only by FALLTHROUGH from the
not-taken je, which never counts.  Ours' empty dtor body plus the implicit
member dtors and the base ~CUIControlButton `delete[] m_pText`
(src/CUIControlButton.cpp:105) guard the NULL the same way.
"""
import world

CASE = world.case(0x6844D0, 151, 'CUIControlButtonStoreRequesterCancel', 'CUIControlButtonStoreRequesterCancel::~CUIControlButtonStoreRequesterCancel')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'null-text': {'seed': 0, 'set': {'this.m_pText': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
