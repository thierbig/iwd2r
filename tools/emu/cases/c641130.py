"""0x641130 CScreenMap::OnPortraitLDblClick, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 13 of the 18
basic blocks of the original.
No set reaches the assertion at 0x641146. No set reaches 0x6411E6, 0x6411F9,
0x641225 (CUIControlButtonMapAreaMap::CenterViewPort).
"""
import world

CASE = world.case(0x641130, 311, 'CScreenMap', 'CScreenMap::OnPortraitLDblClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 5},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
