"""0x6095E0 CScreenCreateChar::UpdatePortraitList, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 20 of the 25
basic blocks of the original.
No set reaches the assertions at 0x609634, 0x60965E.
"""
import world

CASE = world.case(0x6095E0, 353, 'CScreenCreateChar', 'CScreenCreateChar::UpdatePortraitList')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 2, 'set': {'this.m_pPortraits': 0}},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 5},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
