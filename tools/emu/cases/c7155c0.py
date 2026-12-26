"""0x7155C0 CGameSprite::GetDomainQuickButtons, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 65 of the 116
basic blocks of the original.
"""
import world

CASE = world.case(0x7155C0, 1542, 'CGameSprite', 'CGameSprite::GetDomainQuickButtons', clean=True)

SETS = {
    'draw-0': {'seed': 209},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 38},
    'draw-3': {'seed': 2},
    'draw-4': {'seed': 8},
    'draw-5': {'seed': 3},
    'draw-6': {'seed': 4},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
