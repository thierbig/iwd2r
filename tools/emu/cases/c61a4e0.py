"""0x61A4E0 CUIControlScrollBarCharGenSkills::OnPageDown, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 7 of the 11
basic blocks of the original.
No set reaches the assertions at 0x61A4F3, 0x61A537.
"""
import world

CASE = world.case(0x61A4E0, 145, 'CUIControlScrollBarCharGenSkills', 'CUIControlScrollBarCharGenSkills::OnPageDown')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
