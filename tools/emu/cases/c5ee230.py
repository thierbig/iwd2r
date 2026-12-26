"""0x5EE230 CUIControlScrollBarCharacterHatedRace::OnScrollUp, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 10 of the 17
basic blocks of the original.
No set reaches the assertions at 0x5EE244, 0x5EE2B7, 0x5EE2DF.
"""
import world

CASE = world.case(0x5EE230, 222, 'CUIControlScrollBarCharacterHatedRace', 'CUIControlScrollBarCharacterHatedRace::OnScrollUp')

SETS = {
    'draw-0': {'seed': 0, 'set': {'chitin.m_pEngineCharacter.m_nTopHatedRace': 1}},
    'draw-1': {'seed': 2, 'set': {'chitin.m_pEngineCharacter.m_nTopHatedRace': 30}},
    'draw-2': {'seed': 1, 'set': {'chitin.m_pEngineCharacter.m_nTopHatedRace': 2}},
    'draw-3': {'seed': 3, 'set': {'chitin.m_pEngineCharacter.m_nTopHatedRace': 2}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
