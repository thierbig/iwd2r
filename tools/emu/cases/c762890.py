"""0x762890 CGameSprite::SetFeatValue, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach 16 of the 113
basic blocks of the original.
"""
import world

CASE = world.case(0x762890, 1236, 'CGameSprite', 'CGameSprite::SetFeatValue', clean=True)

SETS = {
    'draw-0': {'seed': 17},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 785},
    'draw-3': {'seed': 1, 'set': {'arg1': 2, 'arg0': 3}},
    'draw-4': {'seed': 4},
    'draw-5': {'seed': 17, 'set': {'arg1': 76}},
    'draw-6': {'seed': 1, 'set': {'arg1': 74, 'arg0': 3}},
    'draw-7': {'seed': 0},
    'draw-8': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
