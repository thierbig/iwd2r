"""0x6A0940 CUIControlButtonWorldMapWorldMap::OnLButtonUp, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 9 of the 11
basic blocks of the original.
No set reaches the assertion at 0x6A097C.
"""
import world

CASE = world.case(0x6A0940, 100, 'CUIControlButtonWorldMapWorldMap', 'CUIControlButtonWorldMapWorldMap::OnLButtonUp')

SETS = {
    'draw-0': {'seed': 5},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 5, 'set': {'this.m_pPanel.m_pManager.m_pFocusedControl': 0}},
    'draw-3': {'seed': 13},
    'draw-4': {'seed': 1, 'set': {'this.m_nMouseButtons': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
