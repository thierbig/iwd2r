"""0x4E2B50 CUIControlTextDisplay::RemoveAll, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 14 of the 15
basic blocks of the original.
No set reaches 0x4E2BCB.
No set reaches 0x4E2BCB.
"""
import world

CASE = world.case(0x4E2B50, 266, 'CUIControlTextDisplay', 'CUIControlTextDisplay::RemoveAll')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 10},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
