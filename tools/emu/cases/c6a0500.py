"""0x6A0500 CUIControlButtonWorldMapDone::~CUIControlButtonWorldMapDone, in a made-up world (tools/emu/world.py).

4 sets; they reach all 8 basic blocks of the original.
0x6A0554 (the CVidFont::~CVidFont call at this+0x13e) is the je 0x6a0533 target
behind the m_pText (CString* at this+0x13a) null-check; with m_pText non-null
the block only runs as mid-TB fallthrough (never counts).  text-null pins it
NULL so the je is taken and the delete is skipped on both sides.
"""
import world

CASE = world.case(0x6A0500, 151, 'CUIControlButtonWorldMapDone', 'CUIControlButtonWorldMapDone::~CUIControlButtonWorldMapDone')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    # 0x6A0554: je 0x6a0533 target behind the m_pText (this+0x13a) null-check.
    'text-null': {'seed': 0, 'set': {'this.m_pText': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
