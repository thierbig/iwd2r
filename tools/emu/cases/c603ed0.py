"""0x603ED0 CUIControlTextDisplayConnectionModems::OnItemSelected, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 3 of the 5
basic blocks of the original.
No set reaches the assertion at 0x603EE3.
"""
import world

CASE = world.case(0x603ED0, 72, 'CUIControlTextDisplayConnectionModems', 'CUIControlTextDisplayConnectionModems::OnItemSelected')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
