"""0x6328C0 CUIControlButtonInventoryColorChoice::Render, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 24 of the 26
basic blocks of the original.
No set reaches the assertion at 0x632A44.
"""
import world

CASE = world.case(0x6328C0, 426, 'CUIControlButtonInventoryColorChoice', 'CUIControlButtonInventoryColorChoice::Render')

SETS = {
    'draw-0': {'seed': 5},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 372},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 4},
    'draw-5': {'seed': 7},
    'draw-6': {'seed': 20},
    'draw-7': {'seed': 22},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
