"""0x4BD050 CGameEffectReplaceSelf::ApplyEffect, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 59 of the 74
basic blocks of the original.
"""
import world

CASE = world.case(0x4BD050, 1249, 'CGameEffectReplaceSelf', 'CGameEffectReplaceSelf::ApplyEffect', real=('CGameAnimationType::GetEllipseRect',), clean=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 14},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 7},
    'draw-4': {'seed': 4},
    'draw-5': {'seed': 8},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
