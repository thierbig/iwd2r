"""0x61B750 CUIControlButtonCharGenKnownArcaneSpellSelection::Render, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 21 of the 21
basic blocks of the original.
"""
import world

CASE = world.case(0x61B750, 371, 'CUIControlButtonCharGenKnownArcaneSpellSelection', 'CUIControlButtonCharGenKnownArcaneSpellSelection::Render')

SETS = {
    'draw-0': {'seed': 5},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 4},
    'draw-4': {'seed': 7},
    'draw-5': {'seed': 18},
    'draw-6': {'seed': 13},
    'draw-7': {'seed': 17},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
