"""0x5601E0 IcewindCGameEffectVisualSpellHit::ApplyEffect, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 14 of the 17
basic blocks of the original.
"""
import world

CASE = world.case(0x5601E0, 296, 'IcewindCGameEffectVisualSpellHit', 'IcewindCGameEffectVisualSpellHit::ApplyEffect', clean=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
