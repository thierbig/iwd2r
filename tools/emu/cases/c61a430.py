"""0x61A430 CUIControlScrollBarCharGenSkills::OnPageUp, in a made-up world (tools/emu/world.py).

neg-wrap plants m_nTopSkill=-32768: the exe zero-extends the member before
the subtract (0x61a46b) so it stores 0x7ff7; ours used to clamp to 0
(fixed, see 7292c168a for the same idiom at 0x61A300). clamp-arg proves
nStep=min(arg0,9). assert-null-engine lights the entry assert 0x61a443
(id 11362); the tail assert 0x61a4a3 (id 11289, the inlined
UpdateScrollBar re-assert) only runs past a successful first set, and the
noreturn assert in the null set stops there - not reached.
"""
import world

CASE = world.case(0x61A430, 172, 'CUIControlScrollBarCharGenSkills', 'CUIControlScrollBarCharGenSkills::OnPageUp')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
    'neg-wrap': {'seed': 0, 'set': {'chitin.m_pEngineCreateChar.m_nTopSkill': -32768, 'arg0': 9}},
    'clamp-arg': {'seed': 0, 'set': {'chitin.m_pEngineCreateChar.m_nTopSkill': 30, 'arg0': 10}},
    'assert-null-engine': {'seed': 40, 'set': {'chitin.m_pEngineCreateChar': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
