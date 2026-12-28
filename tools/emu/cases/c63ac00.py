"""0x63AC00 CUIControlButtonKeymap::~CUIControlButtonKeymap, in a made-up world (tools/emu/world.py).

4 sets; they reach all 8 basic blocks of the original.
0x63AC54 (the ~CVidFont tail) is the je 0x63ac33 target behind the
m_pText (CString array, this+0x13A) null-check: when the array exists the
block only runs as mid-TB fallthrough behind __ehvec_dtor + operator
delete[] (never counts).  text-null pins m_pText NULL so the je is taken
and the array arm is skipped on both sides.
"""
import world

CASE = world.case(0x63AC00, 151, 'CUIControlButtonKeymap', 'CUIControlButtonKeymap::~CUIControlButtonKeymap')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    # 0x63AC54: je 0x63ac33 target behind the m_pText null-check
    # mov eax,[esi+0x13a]; test eax,eax; je 63ac54.
    'text-null': {'seed': 0, 'set': {'this.m_pText': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
