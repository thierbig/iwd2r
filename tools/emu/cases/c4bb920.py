"""0x4BB920 CGameEffectRemoveCurse::ApplyEffect, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 47 of the 49
basic blocks of the original.
"""
import world

CASE = world.case(0x4BB920, 614, 'CGameEffectRemoveCurse', 'CGameEffectRemoveCurse::ApplyEffect', clean=True)

SETS = {
    'draw-0': {'seed': 45},
    'draw-1': {'seed': 213},
    'draw-2': {'seed': 22},
    'draw-3': {'seed': 11},
    'draw-4': {'seed': 25},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
