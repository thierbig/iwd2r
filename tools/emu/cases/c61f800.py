"""0x61F800 CUIControlScrollBarCharGenHatedRace::OnScrollDown, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 11 of the 19
basic blocks of the original.
No set reaches the assertions at 0x61F814, 0x61F850, 0x61F886, 0x61F8AE.
"""
import world

CASE = world.case(0x61F800, 221, 'CUIControlScrollBarCharGenHatedRace', 'CUIControlScrollBarCharGenHatedRace::OnScrollDown')

SETS = {
    'draw-0': {'seed': 1, 'set': {'chitin.m_pEngineCreateChar.m_nTopHatedRace': 2}},
    'draw-1': {'seed': 0, 'set': {'chitin.m_pEngineCreateChar.m_nTopHatedRace': 5}},
    'draw-2': {'seed': 2, 'set': {'chitin.m_pEngineCreateChar.m_nTopHatedRace': 0}},
    'draw-3': {'seed': 3, 'set': {'chitin.m_pEngineCreateChar.m_nTopHatedRace': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
