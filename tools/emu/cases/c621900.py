"""0x621900 CUIControlButtonMonkPaladinSpecializationSelection::GetHelp, in a made-up world (tools/emu/world.py).

15 sets: 13 found by the search in that module, 2 hand-added; together
they reach 46 of the 49 basic blocks of the original.
The switch at 0x621A07 dispatches on the copied typeAI.m_nClass byte
through the 11-entry jump table at 0x621CB0; the search's 13 draws
cover class values 1-7, 9-12 but never 8, and its seed-2 class-11 set
missed the wizard arm's head.  class-ranger adds CAIOBJECTTYPE_C_RANGER
(8, returns 9557, blocks 0x621B88/0x621B95/0x621BA6) and class-wizard
re-drives CAIOBJECTTYPE_C_WIZARD (11, returns 9563, blocks
0x621C2A/0x621C37/0x621C48) from seed 0.
The three remaining blocks 0x621C76/0x621C86/0x621C97 are unreachable:
they are the `add esp,0x10` and the two CString destructors behind the
noreturn UtilAssert 0x780C00 at 0x621C71 (the switch default, already
reached as EQUAL(assert)).
"""
import world

CASE = world.case(0x621900, 941, 'CUIControlButtonMonkPaladinSpecializationSelection', 'CUIControlButtonMonkPaladinSpecializationSelection::GetHelp')

SETS = {
    'draw-0': {'seed': 0, 'set': {'arg0.m_startTypeAI.m_nClass': 1, 'atol#0.ret': 0}},
    'draw-1': {'seed': 1, 'set': {'arg0.m_startTypeAI.m_nClass': 2, 'atol#0.ret': 0}},
    'draw-2': {'seed': 9, 'set': {'arg0.m_startTypeAI.m_nClass': 3, 'atol#0.ret': 0}},
    'draw-3': {'seed': 10, 'set': {'arg0.m_startTypeAI.m_nClass': 6, 'atol#0.ret': 0}},
    'draw-4': {'seed': 0, 'set': {'arg0.m_startTypeAI.m_nClass': 10, 'atol#0.ret': 0}},
    'draw-5': {'seed': 0, 'set': {'arg0.m_startTypeAI.m_nClass': 2, 'atol#0.ret': 0}},
    'draw-6': {'seed': 0, 'set': {'arg0.m_startTypeAI.m_nClass': 5, 'atol#0.ret': 0}},
    'draw-7': {'seed': 0, 'set': {'arg0.m_startTypeAI.m_nClass': 9, 'atol#0.ret': 0}},
    'draw-8': {'seed': 824, 'set': {'atol#0.ret': 0, 'arg0.m_startTypeAI.m_nClass': 7}},
    'draw-9': {'seed': 259, 'set': {'arg0.m_startTypeAI.m_nClass': 4, 'atol#0.ret': 0}},
    'draw-10': {'seed': 14, 'set': {'arg0.m_startTypeAI.m_nClass': 12, 'atol#0.ret': 0}},
    'draw-11': {'seed': 2, 'set': {'arg0.m_startTypeAI.m_nClass': 11, 'atol#0.ret': 0}},
    'draw-12': {'seed': 3, 'set': {'arg0.m_startTypeAI.m_nClass': 12, 'atol#0.ret': 0}},
    'class-ranger': {'seed': 0, 'set': {'arg0.m_startTypeAI.m_nClass': 8, 'atol#0.ret': 0}},
    'class-wizard': {'seed': 0, 'set': {'arg0.m_startTypeAI.m_nClass': 11, 'atol#0.ret': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
