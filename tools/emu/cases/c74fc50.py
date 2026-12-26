"""0x74FC50 CGameSprite::GroupAttack, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 33 of the 33
basic blocks of the original.
"""
import world

CASE = world.case(0x74FC50, 700, 'CGameSprite', 'CGameSprite::GroupAttack')

SETS = {
    'draw-0': {'seed': 5},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 4},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
