"""0x61FAE0 CUIControlScrollBarCharGenHatedRace::OnScroll, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 8 of the 16
basic blocks of the original.
No set reaches the assertions at 0x61FAF4, 0x61FB2B, 0x61FB61, 0x61FB88.
"""
import world

CASE = world.case(0x61FAE0, 215, 'CUIControlScrollBarCharGenHatedRace', 'CUIControlScrollBarCharGenHatedRace::OnScroll')

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'chitin.m_pEngineCreateChar.m_nTopHatedRace': 5,
        'this.field_142': 5,
        'this.field_144': 3,
    }},
    'draw-1': {'seed': 1, 'set': {
        'chitin.m_pEngineCreateChar.m_nTopHatedRace': 1,
        'this.field_142': 10,
        'this.field_144': 0,
    }},
    'draw-2': {'seed': 2, 'set': {
        'chitin.m_pEngineCreateChar.m_nTopHatedRace': 5,
        'this.field_142': 10,
        'this.field_144': 3,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
