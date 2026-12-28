"""0x5F6930 CUIControlScrollBarCharacterFeats::OnScrollUp, in a made-up world (tools/emu/world.py).

5 sets: the 3 draw seeds, negative-top (m_nTopFeat = -1: the exe
zero-extends the WORD read at 0x5f695d before the dec/signed-max and
wraps to 0xFFFE where our sign-extended max clamped to 0 -- the DIFF
that drove the src fix), and engine-null (fires the 0x5F6943 assert).
They reach 6 of the 9 basic blocks; 0x5f6958/0x5f69a2 are dead behind
the noreturn UtilAsserts and 0x5f698d (the second assert) is only
entered if the global reads NULL at the second read, which no world
can arrange.
"""
import world

CASE = world.case(0x5F6930, 148, 'CUIControlScrollBarCharacterFeats', 'CUIControlScrollBarCharacterFeats::OnScrollUp')

SETS = {
    'draw-0': {'seed': 0, 'set': {'chitin.m_pEngineCharacter.m_nTopFeat': 1}},
    'draw-1': {'seed': 1, 'set': {'chitin.m_pEngineCharacter.m_nTopFeat': 1}},
    'draw-2': {'seed': 2, 'set': {'chitin.m_pEngineCharacter.m_nTopFeat': 1}},
    'negative-top': {'seed': 0, 'set': {'chitin.m_pEngineCharacter.m_nTopFeat': -1}},
    'engine-null': {'seed': 0, 'set': {'chitin.m_pEngineCharacter': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
