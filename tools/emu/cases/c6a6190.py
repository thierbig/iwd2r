"""0x6A6190 CGameAnimationTypeAmbientStatic::~CGameAnimationTypeAmbientStatic, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 5 of the 5
basic blocks of the original.
"""
import world

CASE = world.case(0x6A6190, 131, 'CGameAnimationTypeAmbientStatic', 'CGameAnimationTypeAmbientStatic::~CGameAnimationTypeAmbientStatic', clean=True)

SETS = {
    'draw-0': {'seed': 2},
    'draw-1': {'seed': 15},
    'draw-2': {'seed': 12},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
