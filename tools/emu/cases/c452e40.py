"""0x452E40 CGameEffect::ApplyEffect, in a made-up world (tools/emu/world.py).

1 sets, found by the search in that module; they reach 1 of the 2
basic blocks of the original.
"""
import world

CASE = world.case(0x452E40, 33, 'CGameEffect', 'CGameEffect::ApplyEffect', clean=True)

SETS = {
    'draw-0': {'seed': 0},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
