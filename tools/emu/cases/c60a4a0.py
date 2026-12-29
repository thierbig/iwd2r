"""0x60A4A0 CScreenCreateChar::ResetClericWizardSpecializationPanel, in a made-up world (tools/emu/world.py).

5 sets.  draw-0..3 are the search's seeds (wizard 11 / cleric 3);
they reach 14 of the 15 basic blocks of the original.  'else-arm'
(added by hand) pins m_nClass to 1 so the fall-through path - exe
0x60A580 mov edi,[esp+0x5c], strDescription's spill slot overlaid
on arg2's home - runs and counts as a block; ours used to pass 0
there (src fix fc36dc8e9 seeds the local with (STRREF)pSprite).
"""
import world

CASE = world.case(0x60A4A0, 279, 'CScreenCreateChar', 'CScreenCreateChar::ResetClericWizardSpecializationPanel')

SETS = {
    'draw-0': {'seed': 2, 'set': {'arg1.m_startTypeAI.m_nClass': 3}},
    'draw-1': {'seed': 0, 'set': {'arg1.m_startTypeAI.m_nClass': 11}},
    'draw-2': {'seed': 1, 'set': {'arg1.m_startTypeAI.m_nClass': 11}},
    'draw-3': {'seed': 3, 'set': {'arg1.m_startTypeAI.m_nClass': 3}},
    'else-arm': {'seed': 0, 'set': {'arg1.m_startTypeAI.m_nClass': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
