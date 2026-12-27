"""0x61FAE0 CUIControlScrollBarCharGenHatedRace::OnScroll, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 10 of the 16
basic blocks of the original.
engine-null / pgame-null / clamp-assert steer the engine-NULL, game-NULL and out-of-range paths.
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
    'engine-null': {'seed': 0, 'set': {
        'chitin.m_pEngineCreateChar': 0,
    }},
    'pgame-null': {'seed': 0, 'set': {
        'this.field_142': 5,
        'this.field_144': 3,
        'chitin.m_pEngineCreateChar.m_nTopHatedRace': 5,
        'chitin.m_pObjectGame': 0,
    }},
    'clamp-assert': {'seed': 0, 'set': {
        'this.field_142': 5,
        'this.field_144': 3,
        'chitin.m_pEngineCreateChar.m_nTopHatedRace': -1,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
