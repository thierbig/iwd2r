"""0x69CF90 CScreenWorldMap::InvalidateArea, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 10 of the 11
basic blocks of the original.
No set reaches 0x69D0D5 (CUIPanel::InvalidateRect).
"""
import world

CASE = world.case(0x69CF90, 352, 'CScreenWorldMap', 'CScreenWorldMap::InvalidateArea')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
