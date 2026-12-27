"""0x5EE5F0 CUIControlScrollBarCharacterHatedRace::OnScroll, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 10 of the 16
basic blocks of the original.
engine-null / pgame-null / clamp-assert steer the engine-NULL, game-NULL and out-of-range paths.
"""
import world

CASE = world.case(0x5EE5F0, 215, 'CUIControlScrollBarCharacterHatedRace', 'CUIControlScrollBarCharacterHatedRace::OnScroll')

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'this.field_142': 10,
        'this.field_144': 3,
        'chitin.m_pEngineCharacter.m_nTopHatedRace': 2,
    }},
    'draw-1': {'seed': 1, 'set': {
        'this.field_142': 5,
        'this.field_144': 3,
        'chitin.m_pEngineCharacter.m_nTopHatedRace': 0,
    }},
    'draw-2': {'seed': 2, 'set': {
        'this.field_142': 10,
        'this.field_144': 3,
        'chitin.m_pEngineCharacter.m_nTopHatedRace': 30,
    }},
    'engine-null': {'seed': 0, 'set': {
        'chitin.m_pEngineCharacter': 0,
    }},
    'pgame-null': {'seed': 0, 'set': {
        'this.field_142': 10,
        'this.field_144': 3,
        'chitin.m_pEngineCharacter.m_nTopHatedRace': 2,
        'chitin.m_pObjectGame': 0,
    }},
    'clamp-assert': {'seed': 0, 'set': {
        'this.field_142': 10,
        'this.field_144': 3,
        'chitin.m_pEngineCharacter.m_nTopHatedRace': -1,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
