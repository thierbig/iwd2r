"""0x61A4E0 CUIControlScrollBarCharGenSkills::OnPageDown, in a made-up world (tools/emu/world.py).

6 sets: 4 found by the search in that module, plus wrap-max which plants
m_nTopSkill = 0x7FF8 and pins arg0 = 9 to prove the plain 16-bit add
(0x61A519 add WORD PTR [esi+0x15DE],ax - no zero-extend, no clamp, like
sibling OnPageDown 0x622DE0), and assert-null-engine which plants
m_pEngineCreateChar = 0 and drives the assert at 0x61A4F3 (EQUAL(assert)).
They reach 8 of the 11 basic blocks of the original.
0x61A537 stays unreachable: the inlined UpdateScrollBar preamble re-tests
the same m_pEngineCreateChar after nothing writes it, so the first assert
at 0x61A4F3 always wins (0x61A508/0x61A54C are dead add-esp tails behind
the noreturn UtilAssert 0x780C00).
"""
import world

CASE = world.case(0x61A4E0, 145, 'CUIControlScrollBarCharGenSkills', 'CUIControlScrollBarCharGenSkills::OnPageDown')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
    'wrap-max': {'seed': 0, 'set': {'chitin.m_pEngineCreateChar.m_nTopSkill': 32760, 'arg0': 9}},
    'assert-null-engine': {'seed': 40, 'set': {'chitin.m_pEngineCreateChar': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
