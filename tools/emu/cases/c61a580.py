"""0x61A580 CUIControlScrollBarCharGenSkills::OnScroll, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 5 of the 9
basic blocks of the original.
No set reaches the assertions at 0x61A593, 0x61A5F0.
"""
import world

CASE = world.case(0x61A580, 167, 'CUIControlScrollBarCharGenSkills', 'CUIControlScrollBarCharGenSkills::OnScroll')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
