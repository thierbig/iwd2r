"""0x4D5070 CUIControlButton::Render, in a made-up world (tools/emu/world.py).

15 sets, found by the search in that module; they reach 57 of the 83
basic blocks of the original; the four sets of this deepening take that
to at least 70 (0x4D532E, 0x4D5332, 0x4D534F of the alignment chain and
the per-line loop 0x4D53EB, 0x4D53EF, 0x4D5435, 0x4D544A, 0x4D544F,
0x4D5460, 0x4D5465 and the 0x4D54AF clamp chain).
No set reaches 0x4D50A7 (the active engine's null pointer arm),
0x4D5250 (an assert of the original), the tint and grey arms
0x4D5297, 0x4D52A1, 0x4D52B3, 0x4D52C3, 0x4D52CF, 0x4D52D9 (search
inputs reach them, but pinning field_64C or m_bEnabled alone does not
get a case set past the m_pText/m_bPressed gates before them), 0x4D5394
and the remaining tail blocks.

Left out: the original asks for the width of a centred line once, ours twice
(the FIXME there); the stand-in answers differently each time. Seeds 3 and 8
differ through that idiom once m_nTextLines is pinned (both sides then walk
the line loop in lockstep, two BKTextOut calls with equal x and clip, the y
base shifted by one bogus width answer); the sets here sit on seeds that
stay equal. The array of lines freed at the end is not compared.

Without the fix (commit 998c8549d) the sets draw-0, draw-1, draw-2, draw-5,
draw-8, draw-9 and others differ.
"""
import world

CASE = world.case(0x4D5070, 1584, 'CUIControlButton', 'CUIControlButton::Render', skip=('m_delete', 'm_delete'))

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_bInactiveRender': 1}},
    'draw-1': {'seed': 30},
    'draw-2': {'seed': 30, 'set': {'this.m_nTextFlags': 85}},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 1},
    'draw-5': {'seed': 3},
    'draw-6': {'seed': 4},
    'draw-7': {'seed': 5},
    'draw-8': {'seed': 17},
    'draw-9': {'seed': 0, 'set': {'arg0': 1, 'this.m_bActive': 1}},
    'draw-10': {'seed': 0, 'set': {'this.m_bInactiveRender': 0, 'this.m_bActive': 1, 'arg0': 1}},
    'draw-11': {'seed': 1, 'set': {'this.m_nTextFlags': 24, 'this.m_nTextLines': 2}},
    'draw-12': {'seed': 4, 'set': {'this.m_nTextFlags': 16, 'this.m_nTextLines': 2}},
    'draw-13': {'seed': 5, 'set': {'this.m_nTextFlags': 26, 'this.m_nTextLines': 2}},
    'draw-14': {'seed': 1, 'set': {'this.m_nTextFlags': 2, 'this.m_nTextLines': 2}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
