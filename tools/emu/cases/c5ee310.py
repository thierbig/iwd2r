"""0x5EE310 CUIControlScrollBarCharacterHatedRace::OnScrollDown, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 11 of the 19
basic blocks of the original.
engine-null / pgame-null / clamp-assert steer the engine-NULL, game-NULL and out-of-range paths.
"""
import world

CASE = world.case(0x5EE310, 221, 'CUIControlScrollBarCharacterHatedRace', 'CUIControlScrollBarCharacterHatedRace::OnScrollDown')

SETS = {
    'draw-0': {'seed': 0, 'set': {'chitin.m_pEngineCharacter.m_nTopHatedRace': 0}},
    'draw-1': {'seed': 6, 'set': {'chitin.m_pEngineCharacter.m_nTopHatedRace': 30}},
    'draw-2': {'seed': 1, 'set': {'chitin.m_pEngineCharacter.m_nTopHatedRace': 1}},
    'draw-3': {'seed': 2, 'set': {'chitin.m_pEngineCharacter.m_nTopHatedRace': 0}},
    'engine-null': {'seed': 0, 'set': {
        'chitin.m_pEngineCharacter': 0,
    }},
    'pgame-null': {'seed': 0, 'set': {
        'chitin.m_pEngineCharacter.m_nTopHatedRace': 0,
        'chitin.m_pObjectGame': 0,
    }},
    'clamp-assert': {'seed': 0, 'set': {
        'chitin.m_pEngineCharacter.m_nTopHatedRace': -1,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
