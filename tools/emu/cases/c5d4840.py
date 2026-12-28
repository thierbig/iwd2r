"""0x5D4840 CScreenChapter::OnMixerInitialize, in a made-up world (tools/emu/world.py).

4 sets; they reach all 7 basic blocks of the original.
0x5D489B is the je 0x5d484b target behind the m_pTextList (CList<STRREF>* at
this+0x144) null-check; with the list present the block only runs as mid-TB
fallthrough (never counts).  textlist-null pins it NULL so the je is taken and
both sides return without touching the voice sound or text control.
"""
import world

CASE = world.case(0x5D4840, 93, 'CScreenChapter', 'CScreenChapter::OnMixerInitialize')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    # 0x5D489B: je 0x5d484b target behind the m_pTextList (this+0x144) null-check.
    'textlist-null': {'seed': 0, 'set': {'this.m_pTextList': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
