"""0x6A09B0 CUIControlButtonWorldMapWorldMap::OnLButtonDown, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 8 of the 10
basic blocks of the original.
No set reaches the assertion at 0x6A0A0D.
"""
import world

CASE = world.case(0x6A09B0, 138, 'CUIControlButtonWorldMapWorldMap', 'CUIControlButtonWorldMapWorldMap::OnLButtonDown')

SETS = {
    'draw-0': {'seed': 5},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 13},
    'draw-4': {'seed': 1, 'set': {'this.m_nMouseButtons': 3, 'this.m_bActive': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
