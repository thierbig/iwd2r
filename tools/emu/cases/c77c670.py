"""0x77C670 CUIControlEncumbrance::Render, in a made-up world (tools/emu/world.py).

10 sets; they reach 84 of the 91 basic blocks of the original.
draw-* sweep digit/weight shapes; draw-5 pins this.m_cVidCell.pRes=0.
active-engine-null / vidmode-null steer the head assert pair at
0x77c758 (line 7938: g_pChitin->pActiveEngine / ->pVidMode NULL, both
sides terminate with an empty assert()); the search itself found seeds
reaching the in-body bResult asserts (7969/8008/8017/8038/8047).
The seven misses (77c76e 77c791 77c886 77ca7d 77cb17 77cc50 77ccec)
are all `add esp,0x10` tails split off behind the noreturn UtilAssert
0x780c00 calls for lines 7938 7939 7969 8008 8017 8038 8047 — dead by
construction (nothing runs after a noreturn call).
"""
import world

CASE = world.case(0x77C670, 1728, 'CUIControlEncumbrance', 'CUIControlEncumbrance::Render')

SETS = {
    'draw-0': {'seed': 20},
    'draw-1': {'seed': 8},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 2},
    'draw-4': {'seed': 1},
    'draw-5': {'seed': 2, 'set': {'this.m_cVidCell.pRes': 0}},
    'draw-6': {'seed': 3},
    'draw-7': {'seed': 22},
    'active-engine-null': {'seed': 20, 'set': {'chitin.pActiveEngine': 0}},
    'vidmode-null': {'seed': 20, 'set': {'chitin.pActiveEngine.pVidMode': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
