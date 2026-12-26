"""0x75C980 CGameSprite::RemoveSpell, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 29 of the 29
basic blocks of the original.
"""
import world

CASE = world.case(0x75C980, 575, 'CGameSprite', 'CGameSprite::RemoveSpell', clean=True)

SETS = {
    'draw-0': {'seed': 19},
    'draw-1': {'seed': 17},
    'draw-2': {'seed': 4},
    'draw-3': {'seed': 6},
    'draw-4': {'seed': 0},
    'draw-5': {'seed': 22},
    'draw-6': {'seed': 37},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
