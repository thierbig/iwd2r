"""0x7337D0 CGameSprite::ClearAI, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 18 of the 19
basic blocks of the original.
"""
import world

CASE = world.case(0x7337D0, 271, 'CGameSprite', 'CGameSprite::ClearAI', clean=True)

SETS = {
    'draw-0': {'seed': 2},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 16},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
