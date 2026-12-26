"""0x75EC50 CGameSprite::ChangeAnimation, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 37 of the 90
basic blocks of the original.
"""
import world

CASE = world.case(0x75EC50, 1508, 'CGameSprite', 'CGameSprite::ChangeAnimation', clean=True)

SETS = {
    'draw-0': {'seed': 3},
    'draw-1': {'seed': 3, 'set': {'GetResObject#0.ret': 0}},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 7},
    'draw-4': {'seed': 6},
    'draw-5': {'seed': 10},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
