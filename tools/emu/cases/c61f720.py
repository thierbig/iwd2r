"""0x61F720 CUIControlScrollBarCharGenHatedRace::OnScrollUp, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 10 of the 17
basic blocks of the original.
No set reaches the assertions at 0x61F734, 0x61F7A7, 0x61F7CF.
"""
import world

CASE = world.case(0x61F720, 222, 'CUIControlScrollBarCharGenHatedRace', 'CUIControlScrollBarCharGenHatedRace::OnScrollUp')

SETS = {
    'draw-0': {'seed': 0, 'set': {'chitin.m_pEngineCreateChar.m_nTopHatedRace': 2}},
    'draw-1': {'seed': 4, 'set': {'chitin.m_pEngineCreateChar.m_nTopHatedRace': 30}},
    'draw-2': {'seed': 1, 'set': {'chitin.m_pEngineCreateChar.m_nTopHatedRace': 1}},
    'draw-3': {'seed': 2, 'set': {'chitin.m_pEngineCreateChar.m_nTopHatedRace': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
