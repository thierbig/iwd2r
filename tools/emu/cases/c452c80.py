"""0x452C80 CGameEffect::CGameEffect, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 12 of the 12
basic blocks of the original.
"""
import world

CASE = world.case(0x452C80, 411, 'CGameEffect', 'CGameEffect::CGameEffect', ours=('map', '??0CGameEffect@@QAE@XZ'), clean=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
