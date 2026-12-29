"""0x60A4A0 CScreenCreateChar::ResetClericWizardSpecializationPanel, in a made-up world (tools/emu/world.py).

4 sets.  draw-0..3 are the search's seeds (wizard 11 / cleric 3);
they reach 14 of the 15 basic blocks of the original.  The one left,
0x60A580, is any other class: the exe hands out the address of the
sprite as a string number there, ours says 0 on purpose (DEVIATION in
the source), so no set runs it.
"""
import world

CASE = world.case(0x60A4A0, 279, 'CScreenCreateChar', 'CScreenCreateChar::ResetClericWizardSpecializationPanel')

SETS = {
    'draw-0': {'seed': 2, 'set': {'arg1.m_startTypeAI.m_nClass': 3}},
    'draw-1': {'seed': 0, 'set': {'arg1.m_startTypeAI.m_nClass': 11}},
    'draw-2': {'seed': 1, 'set': {'arg1.m_startTypeAI.m_nClass': 11}},
    'draw-3': {'seed': 3, 'set': {'arg1.m_startTypeAI.m_nClass': 3}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
