"""0x61CE20 CUIControlButtonClericWizardSpecializationSelection::OnLButtonClick, in a made-up world (tools/emu/world.py).

10 sets, found by the search in that module; they reach 40 of the 61
basic blocks of the original.
No set reaches 0x61CEE8, 0x61CF41, 0x61CF55, 0x61CF6A, 0x61CF74, 0x61CF99,
0x61CFA3, 0x61CFAD, 0x61CFF2, 0x61CFF9, 0x61D000, 0x61D007, 0x61D00E, 0x61D015
and 7 further blocks.
"""
import world

CASE = world.case(0x61CE20, 689, 'CUIControlButtonClericWizardSpecializationSelection', 'CUIControlButtonClericWizardSpecializationSelection::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0, 'set': {'GetSpecialization#0.ret': 64}},
    'draw-1': {'seed': 4, 'set': {'GetSpecialization#0.ret': 32769}},
    'draw-2': {'seed': 2, 'set': {'GetDeny#0.ret': 0}},
    'draw-3': {'seed': 994},
    'draw-4': {'seed': 4, 'set': {'GetDeny#0.out2.m_startTypeAI.m_nClass': 3}},
    'draw-5': {'seed': 0},
    'draw-6': {'seed': 994, 'set': {'GetSpecialization#0.ret': 32768}},
    'draw-7': {'seed': 2, 'set': {'GetDeny#0.ret': 5}},
    'draw-8': {'seed': 0, 'set': {
        'GetSpecialization#0.ret': 64,
        'GetDeny#0.out2.m_startTypeAI.m_nClassMask': 3,
        'GetDeny#0.out2.m_startTypeAI.m_nGeneral': 3,
    }},
    'draw-9': {'seed': 0, 'set': {
        'GetSpecialization#0.ret': 64,
        'GetDeny#0.out2.m_startTypeAI.m_nClassMask': 3,
        'GetDeny#0.out2.m_startTypeAI.m_nGeneral': 3,
        'GetDeny#0.out2.m_startTypeAI.m_nRace': 0,
        'GetDeny#0.out2.m_startTypeAI.m_nAvClass': 6,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
