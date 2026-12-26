"""0x4DB0C0 CUIControlEditMultiLine::OnRButtonDown, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 13 of the 14
basic blocks of the original.
No set reaches 0x4DB106.
"""
import world

CASE = world.case(0x4DB0C0, 152, 'CUIControlEditMultiLine', 'CUIControlEditMultiLine::OnRButtonDown')

SETS = {
    'draw-0': {'seed': 5},
    'draw-1': {'seed': 34},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 7},
    'draw-4': {'seed': 9},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
