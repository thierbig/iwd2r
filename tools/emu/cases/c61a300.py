"""0x61A300 CUIControlScrollBarCharGenSkills::OnScrollUp, in a made-up world (tools/emu/world.py).

5 sets; the search's draws reach 5 of the 9 basic blocks.
neg-1 plants m_nTopSkill = -1: the exe zero-extends before the dec/clamp
(0x61A32D..0x61A33D), so it wraps to 0xFFFE where ours clamped to 0 -
that DIFF drove the src fix (zero-extend max() in CScreenCreateChar.cpp)
and reads EQUAL since.
createchar-null drives the pCreateChar assert head 0x61A313
(EQUAL(assert)); its add-esp tail 0x61A328 stays dark behind noreturn
UtilAssert 0x780C00.  0x61A35D (the re-fetch assert in the inlined
UpdateScrollBar) is out of reach: nulling the global between the two
reads would need a writer inside the InvalidateItems stub; 0x61A372 is
its dead tail.
"""
import world

CASE = world.case(0x61A300, 148, 'CUIControlScrollBarCharGenSkills', 'CUIControlScrollBarCharGenSkills::OnScrollUp')

SETS = {
    'draw-0': {'seed': 0, 'set': {'chitin.m_pEngineCreateChar.m_nTopSkill': 30}},
    'draw-1': {'seed': 1, 'set': {'chitin.m_pEngineCreateChar.m_nTopSkill': 0}},
    'draw-2': {'seed': 2, 'set': {'chitin.m_pEngineCreateChar.m_nTopSkill': 5}},
    'neg-1': {'seed': 0, 'set': {'chitin.m_pEngineCreateChar.m_nTopSkill': -1}},
    'createchar-null': {'seed': 0, 'set': {'chitin.m_pEngineCreateChar': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
