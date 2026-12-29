"""0x620140 CUIControlButtonCharGenCancel::~CUIControlButtonCharGenCancel, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 8 of the 8
basic blocks of the original.

draw-3 pins m_pText = 0: the exe's `je 0x620194` (0x620173) is the NULL
guard of `delete[] m_pText` (our base dtor CUIControlButton::~CUIControlButton
does `delete[] m_pText;`). With m_pText non-NULL the free block
(0x620175 vector-delete 0x7e78de + operator delete 0x7fc984) FALLS THROUGH
into the 0x620194 tail (~CVidFont 0x792d10 +0x13e -> ~CVidCell 0x7ad0f0
+0x52 -> vtable 0x84c8a0 -> base ~CString 0x7fcc1a +0x4e), so 0x620194 runs
mid-TB and never counts; it counts only when the je is taken, i.e. when
m_pText == 0.
"""
import world

CASE = world.case(0x620140, 151, 'CUIControlButtonCharGenCancel', 'CUIControlButtonCharGenCancel::~CUIControlButtonCharGenCancel')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    # je 0x620194 taken: m_pText == 0 (delete[] NULL guard)
    'draw-3': {'seed': 0, 'set': {'this.m_pText': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
