"""0x724E00 CGameSprite::RemoveDomainSpell, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 10 of the 11
basic blocks of the original.
"""
import world

CASE = world.case(0x724E00, 153, 'CGameSprite', 'CGameSprite::RemoveDomainSpell', clean=True)

SETS = {
    'draw-0': {'seed': 3, 'set': {'arg2.0x0': 255}},
    'draw-1': {'seed': 0, 'set': {'arg2.0x0': 1}},
    'draw-2': {'seed': 1, 'set': {'arg2.0x0': 255}},
    'draw-3': {'seed': 2, 'set': {'arg2.0x0': 0}},
    'draw-4': {'seed': 21, 'set': {'arg2.0x0': 255}},
    'draw-5': {'seed': 31, 'set': {'arg2.0x0': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
