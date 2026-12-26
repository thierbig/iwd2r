"""0x724A40 CGameSprite::AddDomainSpell, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 11 of the 14
basic blocks of the original.
"""
import world

CASE = world.case(0x724A40, 195, 'CGameSprite', 'CGameSprite::AddDomainSpell')

SETS = {
    'draw-0': {'seed': 3},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 4},
    'draw-4': {'seed': 19},
    'draw-5': {'seed': 21},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
