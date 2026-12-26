"""0x7950A0 CVideo::~CVideo, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 9 of the 9
basic blocks of the original.
"""
import world

CASE = world.case(0x7950A0, 77, 'CVideo', 'CVideo::~CVideo')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_pVidModes[3]': 0}},
    'draw-1': {'seed': 0, 'set': {'this.m_doubleSizeData': 0}},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 1},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
