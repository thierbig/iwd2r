"""0x4C0650 CGameEffectProtectionCircle::ApplyEffect, in a made-up world (tools/emu/world.py).

1 sets, found by the search in that module; they reach 1 of the 2
basic blocks of the original.
"""
import world

CASE = world.case(0x4C0650, 36, 'CGameEffectProtectionCircle', 'CGameEffectProtectionCircle::ApplyEffect', clean=True)

SETS = {
    'draw-0': {'seed': 0},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
