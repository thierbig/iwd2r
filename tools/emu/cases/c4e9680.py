"""0x4E9680 CItem::GetAbilityEffect, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 25 of the 28
basic blocks of the original.
"""
import world

CASE = world.case(0x4E9680, 337, 'CItem', 'CItem::GetAbilityEffect')

SETS = {
    'draw-0': {'seed': 7},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
    'draw-4': {'seed': 6},
    'draw-5': {'seed': 9},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
