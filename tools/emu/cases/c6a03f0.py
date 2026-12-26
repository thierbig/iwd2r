"""0x6A03F0 CUIControlButtonWorldMapScroll::AdjustValue, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 10 of the 13
basic blocks of the original.
No set reaches the assertion at 0x6A0406. No set reaches 0x6A043D.
"""
import world

CASE = world.case(0x6A03F0, 188, 'CUIControlButtonWorldMapScroll', 'CUIControlButtonWorldMapScroll::AdjustValue')

SETS = {
    'draw-0': {'seed': 12},
    'draw-1': {'seed': 775},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 6, 'set': {'chitin.m_pEngineWorldMap.m_bMapDragging': 0, 'this.m_nID': 2}},
    'draw-4': {'seed': 12, 'set': {'chitin.m_pEngineWorldMap.m_bMapDragging': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
