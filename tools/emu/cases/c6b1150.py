"""0x6B1150 CGameAnimationTypeMonsterLarge::~CGameAnimationTypeMonsterLarge, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 10 of the 10
basic blocks of the original.
"""
import world

CASE = world.case(0x6B1150, 211, 'CGameAnimationTypeMonsterLarge', 'CGameAnimationTypeMonsterLarge::~CGameAnimationTypeMonsterLarge', clean=True)

SETS = {
    'draw-0': {'seed': 2},
    'draw-1': {'seed': 15},
    'draw-2': {'seed': 12},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
