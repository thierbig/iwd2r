"""0x63A7A0 CScreenKeymaps::sub_63A7A0, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 32 of the 32
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x63A7A0, 368, 'CScreenKeymaps', 'CScreenKeymaps::sub_63A7A0')

SETS = {
    'draw-0': {'seed': 27},
    'draw-1': {'seed': 230},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 27, 'set': {'this.m_nPage': 1}},
    'draw-4': {'seed': 19},
    'draw-5': {'seed': 24},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
