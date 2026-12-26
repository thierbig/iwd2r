"""0x5667C0 IcewindCGameEffectRangerTracking::ApplyEffect, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 10 of the 10
basic blocks of the original.
"""
import world

CASE = world.case(0x5667C0, 301, 'IcewindCGameEffectRangerTracking', 'IcewindCGameEffectRangerTracking::ApplyEffect', real=('RuleTables_GetTrackingString5466F0',), clean=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 10},
    'draw-2': {'seed': 20},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
