"""0x6F5330 CGameSprite::sub_6F5330, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 97 of the 179
basic blocks of the original.
"""
import world

CASE = world.case(0x6F5330, 3259, 'CGameSprite', 'CGameSprite::sub_6F5330', clean=True)

SETS = {
    'draw-0': {'seed': 4},
    'draw-1': {'seed': 5},
    'draw-2': {'seed': 6},
    'draw-3': {'seed': 12},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
