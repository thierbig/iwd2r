"""0x6AF3D0 CGameAnimationTypeMonsterOld::~CGameAnimationTypeMonsterOld, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 9 of the 9
basic blocks of the original.
"""
import world

CASE = world.case(0x6AF3D0, 195, 'CGameAnimationTypeMonsterOld', 'CGameAnimationTypeMonsterOld::~CGameAnimationTypeMonsterOld', clean=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
