"""0x558310 CSnowStorm::Render, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 15 of the 16
basic blocks of the original.
"""
import world

CASE = world.case(0x558310, 347, 'CSnowStorm', 'CSnowStorm::Render', clean=True)

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 13},
    'draw-2': {'seed': 8},
    'draw-3': {'seed': 0, 'set': {'this.m_nCurrentDensity': 256, 'BKUnlock#0.ret': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
