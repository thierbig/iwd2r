"""0x480C00 CGameContainer::MarshalMessage, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 56 of the 69
basic blocks of the original.
"""
import world

CASE = world.case(0x480C00, 1372, 'CGameContainer', 'CGameContainer::MarshalMessage', clean=True)

SETS = {
    'draw-0': {'seed': 15},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 13},
    'draw-4': {'seed': 22},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
