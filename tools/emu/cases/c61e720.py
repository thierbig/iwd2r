"""0x61E720 CUIControlButtonCharGenColorChoice::CUIControlButtonCharGenColorChoice, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 18 of the 22
basic blocks of the original.
No set reaches the assertion at 0x61E867. No set reaches 0x61E854.
"""
import world

CASE = world.case(0x61E720, 396, 'CUIControlButtonCharGenColorChoice', 'CUIControlButtonCharGenColorChoice::CUIControlButtonCharGenColorChoice')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 8},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 9},
    'draw-4': {'seed': 24},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
