"""0x4BDCD0 CGameEffectResistanceToMagic::ApplyEffect, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 24 of the 24
basic blocks of the original.
"""
import world

CASE = world.case(0x4BDCD0, 267, 'CGameEffectResistanceToMagic', 'CGameEffectResistanceToMagic::ApplyEffect', clean=True)

SETS = {
    'draw-0': {'seed': 4},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 13},
    'draw-3': {'seed': 846},
    'draw-4': {'seed': 94},
    'draw-5': {'seed': 0},
    'draw-6': {'seed': 5},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
