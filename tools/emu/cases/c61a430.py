"""0x61A430 CUIControlScrollBarCharGenSkills::OnPageUp, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 7 of the 11
basic blocks of the original.
No set reaches the assertions at 0x61A443, 0x61A4A3.
"""
import world

CASE = world.case(0x61A430, 172, 'CUIControlScrollBarCharGenSkills', 'CUIControlScrollBarCharGenSkills::OnPageUp')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
