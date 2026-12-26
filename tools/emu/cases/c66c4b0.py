"""0x66C4B0 CScreenSpellbook::GetRemainingSpellSlots, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 42 of the 49
basic blocks of the original.
"""
import world

CASE = world.case(0x66C4B0, 724, 'CScreenSpellbook', 'CScreenSpellbook::GetRemainingSpellSlots')

SETS = {
    'draw-0': {'seed': 9},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 15},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 10},
    'draw-5': {'seed': 3},
    'draw-6': {'seed': 4},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
