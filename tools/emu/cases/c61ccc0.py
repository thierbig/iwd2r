"""0x61CCC0 CUIControlButtonClericWizardSpecializationSelection::GetSpecialization, in a made-up world (tools/emu/world.py).

18 sets, found by the search in that module; they reach 22 of the 29
basic blocks of the original.
No set reaches 0x61CD02, 0x61CD12, 0x61CD1A, 0x61CD38, 0x61CD56, 0x61CD76.

Without the fix (0x61CDBC, Evoker is button 6 and Illusionist 7) the set draw-7
differs.
"""
import world

CASE = world.case(0x61CCC0, 252, 'CUIControlButtonClericWizardSpecializationSelection', 'CUIControlButtonClericWizardSpecializationSelection::GetSpecialization')

SETS = {
    'draw-0': {'seed': 14},
    'draw-1': {'seed': 24},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 33},
    'draw-4': {'seed': 14, 'set': {'this.m_nID': 2}},
    'draw-5': {'seed': 14, 'set': {'arg0': 11}},
    'draw-6': {'seed': 15, 'set': {'this.m_nID': 3}},
    'draw-7': {'seed': 15, 'set': {'this.m_nID': 6}},
    'draw-8': {'seed': 24, 'set': {'this.m_nID': 4}},
    'draw-9': {'seed': 24, 'set': {'this.m_nID': 5}},
    'draw-10': {'seed': 14, 'set': {'this.m_nID': 3}},
    'draw-11': {'seed': 14, 'set': {'this.m_nID': 4}},
    'draw-12': {'seed': 24, 'set': {'this.m_nID': 2}},
    'draw-13': {'seed': 14, 'set': {'this.m_nID': 7}},
    'draw-14': {'seed': 14, 'set': {'this.m_nID': 9}},
    'draw-15': {'seed': 15, 'set': {'this.m_nID': 6, 'arg0': 3}},
    'draw-16': {'seed': 1},
    'draw-17': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
