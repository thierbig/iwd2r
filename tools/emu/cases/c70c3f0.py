"""0x70C3F0 CGameSprite::MarshalMessage, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 16 of the 21
basic blocks of the original.
"""
import world

CASE = world.case(0x70C3F0, 527, 'CGameSprite', 'CGameSprite::MarshalMessage', clean=True)

SETS = {
    'draw-0': {'seed': 2},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 4},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
