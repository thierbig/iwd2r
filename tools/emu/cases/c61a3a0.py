"""0x61A3A0 CUIControlScrollBarCharGenSkills::OnScrollDown, in a made-up world (tools/emu/world.py).

5 sets: 3 draws from the search, plus two for arms the draws cannot
reach.  wrap-max plants m_nTopSkill = 0x7fff so the plain 16-bit
increment (exe 0x61A3CB inc WORD [esi+0x15de], no clamp) wraps to 0x8000
and AdjustScrollBar 0x4E4C80 sees -32768 on both sides - ours' SHORT++
wraps the same way.  assert-null-engine plants m_pEngineCreateChar = 0
and drives the pCreateChar assert head 0x61A3B3 (EQUAL(assert)).
0x61A3E9 stays unreachable: the inlined UpdateScrollBar preamble
re-tests the same m_pEngineCreateChar after nothing writes it, so the
first assert at 0x61A3B3 always wins; 0x61A3C8/0x61A3FE are dead
add-esp tails behind the noreturn UtilAssert 0x780C00.
"""
import world

CASE = world.case(0x61A3A0, 129, 'CUIControlScrollBarCharGenSkills', 'CUIControlScrollBarCharGenSkills::OnScrollDown')

SETS = {
    'draw-0': {'seed': 0, 'set': {'chitin.m_pEngineCreateChar.m_nTopSkill': 2}},
    'draw-1': {'seed': 1, 'set': {'chitin.m_pEngineCreateChar.m_nTopSkill': 30}},
    'draw-2': {'seed': 2, 'set': {'chitin.m_pEngineCreateChar.m_nTopSkill': 1}},
    'wrap-max': {'seed': 0, 'set': {'chitin.m_pEngineCreateChar.m_nTopSkill': 0x7fff}},
    'assert-null-engine': {'seed': 40, 'set': {'chitin.m_pEngineCreateChar': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
