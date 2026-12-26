"""0x61CE20 CUIControlButtonClericWizardSpecializationSelection::OnLButtonClick, in a made-up world (tools/emu/world.py).

18 sets, found by the search in that module; they reach 56 of the 61
basic blocks of the original.
No set reaches the assertion at 0x61D031. No set reaches 0x61CE64
(CGameObjectArray::GetDeny), 0x61D000, 0x61D015, 0x61D047.
"""
import world

CASE = world.case(0x61CE20, 689, 'CUIControlButtonClericWizardSpecializationSelection', 'CUIControlButtonClericWizardSpecializationSelection::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 9, 'set': {
        'GetDeny#0.ret': 0,
        'this.m_nID': 10,
        'GetDeny#0.out2.m_startTypeAI.m_nClass': 3,
        'GetSpecialization#0.ret': 128,
    }},
    'draw-1': {'seed': 4, 'set': {
        'GetDeny#0.ret': 0,
        'this.m_nID': 9,
        'GetDeny#0.out2.m_startTypeAI.m_nClass': 11,
        'GetSpecialization#0.ret': 131072,
    }},
    'draw-2': {'seed': 3, 'set': {
        'GetDeny#0.ret': 0,
        'this.m_nID': 6,
        'GetDeny#0.out2.m_startTypeAI.m_nClass': 3,
        'GetSpecialization#0.ret': 4096,
    }},
    'draw-3': {'seed': 10, 'set': {
        'GetDeny#0.ret': 0,
        'this.m_nID': 2,
        'GetDeny#0.out2.m_startTypeAI.m_nClass': 11,
        'GetSpecialization#0.ret': 8388608,
    }},
    'draw-4': {'seed': 6, 'set': {
        'GetDeny#0.ret': 0,
        'this.m_nID': 8,
        'GetDeny#0.out2.m_startTypeAI.m_nClass': 3,
        'GetSpecialization#0.ret': 16384,
    }},
    'draw-5': {'seed': 8, 'set': {
        'GetDeny#0.ret': 0,
        'this.m_nID': 3,
        'GetDeny#0.out2.m_startTypeAI.m_nClass': 11,
        'GetSpecialization#0.ret': 512,
    }},
    'draw-6': {'seed': 21, 'set': {
        'GetDeny#0.ret': 0,
        'this.m_nID': 4,
        'GetDeny#0.out2.m_startTypeAI.m_nClass': 11,
        'GetSpecialization#0.ret': 524288,
    }},
    'draw-7': {'seed': 0, 'set': {
        'GetDeny#0.ret': 0,
        'this.m_nID': 11,
        'GetDeny#0.out2.m_startTypeAI.m_nClass': 11,
        'GetSpecialization#0.ret': 2097152,
    }},
    'draw-8': {'seed': 1, 'set': {
        'GetDeny#0.ret': 0,
        'this.m_nID': 6,
        'GetDeny#0.out2.m_startTypeAI.m_nClass': 3,
        'GetSpecialization#0.ret': 4194304,
    }},
    'draw-9': {'seed': 5, 'set': {
        'GetDeny#0.ret': 0,
        'this.m_nID': 10,
        'GetDeny#0.out2.m_startTypeAI.m_nClass': 3,
        'GetSpecialization#0.ret': 8192,
    }},
    'draw-10': {'seed': 7, 'set': {
        'GetDeny#0.ret': 0,
        'this.m_nID': 3,
        'GetDeny#0.out2.m_startTypeAI.m_nClass': 11,
        'GetSpecialization#0.ret': 1024,
    }},
    'draw-11': {'seed': 13, 'set': {
        'GetDeny#0.ret': 0,
        'this.m_nID': 4,
        'GetDeny#0.out2.m_startTypeAI.m_nClass': 3,
        'GetSpecialization#0.ret': 256,
    }},
    'draw-12': {'seed': 15, 'set': {
        'GetDeny#0.ret': 0,
        'this.m_nID': 9,
        'GetDeny#0.out2.m_startTypeAI.m_nClass': 11,
        'GetSpecialization#0.ret': 65536,
    }},
    'draw-13': {'seed': 19, 'set': {
        'GetDeny#0.ret': 0,
        'this.m_nID': 9,
        'GetDeny#0.out2.m_startTypeAI.m_nClass': 11,
        'GetSpecialization#0.ret': 2048,
    }},
    'draw-14': {'seed': 22, 'set': {
        'GetDeny#0.ret': 0,
        'this.m_nID': 1,
        'GetDeny#0.out2.m_startTypeAI.m_nClass': 11,
        'GetSpecialization#0.ret': 64,
    }},
    'draw-15': {'seed': 3, 'set': {
        'GetDeny#0.ret': 0,
        'this.m_nID': 6,
        'GetDeny#0.out2.m_startTypeAI.m_nClass': 3,
        'GetSpecialization#0.ret': 32768,
    }},
    'draw-16': {'seed': 2, 'set': {
        'GetDeny#0.ret': 0,
        'this.m_nID': 5,
        'GetDeny#0.out2.m_startTypeAI.m_nClass': 11,
        'GetSpecialization#0.ret': 4194304,
    }},
    'draw-17': {'seed': 11, 'set': {
        'GetDeny#0.ret': 0,
        'this.m_nID': 4,
        'GetDeny#0.out2.m_startTypeAI.m_nClass': 3,
        'GetSpecialization#0.ret': 8192,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
