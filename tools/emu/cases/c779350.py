"""0x779350 CUIControlButtonCharGenAppearancePortrait::~CUIControlButtonCharGenAppearancePortrait, in a made-up world (tools/emu/world.py).

3 seeds run with the planted m_pText CString array, so they take the
array-delete arm (element dtor 0x7fcc1a via helper 0x7e78de, count from
[ptr-4], block freed by 0x7fc984); draw-3 pins m_pText == NULL so both
machines skip the delete at the je -> 0x7793A4. Together they cover all 8
basic blocks. The member dtors afterwards (~CVidFont on this+0x13e via
0x792d10, ~CVidCell on this+0x52 via 0x7ad0f0, and the ~CString on
this+0x4e after the vptr switches to 0x84c8a0) run in every set.
The dtor body is byte-identical to 0x647DB0's (VC6 emitted the same
sequence for every empty CUIControlButton subclass).
"""
import world

CASE = world.case(0x779350, 151, 'CUIControlButtonCharGenAppearancePortrait', 'CUIControlButtonCharGenAppearancePortrait::~CUIControlButtonCharGenAppearancePortrait')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 0, 'set': {'this.m_pText': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
