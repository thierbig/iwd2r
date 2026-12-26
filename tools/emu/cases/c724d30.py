"""0x724D30 CGameSprite::RemoveKnownSpell, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 10 of the 12
basic blocks of the original.
"""
import world

CASE = world.case(0x724D30, 193, 'CGameSprite', 'CGameSprite::RemoveKnownSpell')

SETS = {
    'draw-0': {'seed': 3},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 107},
    'draw-4': {'seed': 19},
    'draw-5': {'seed': 1, 'set': {'Find#0.ret': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
