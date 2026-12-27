"""0x61CCC0 CUIControlButtonClericWizardSpecializationSelection::GetSpecialization, in a made-up world (tools/emu/world.py).

19 sets, found by the search in that module; they reach 23 of the 29
basic blocks of the original (26 with the three id sets below).
id13-wizard (arg0=0xb) hits table 0x61cdbc entry id=13 -> 0x61CD1A
(0x4000); id13-cleric and id7-cleric (arg0=3) hit table 0x61cdec
entries id=13 -> 0x61CD56 (0x8000) and id=7 -> 0x61CD7E (0x100000).
Still missed: 0x61CD38 and 0x61CDB7 -- dead add esp,0x10 tails behind
the noreturn UtilAssert 0x780c00 of the out-of-range asserts
(0x33d9 / 0x33fe); no jump-table entry targets them.

Without the fix (0x61CDBC, Evoker is button 6 and Illusionist 7) the sets
draw-8, draw-16 differ.
"""
import world

CASE = world.case(0x61CCC0, 252, 'CUIControlButtonClericWizardSpecializationSelection', 'CUIControlButtonClericWizardSpecializationSelection::GetSpecialization')

SETS = {
    'draw-0': {'seed': 2, 'set': {'arg0': 3, 'this.m_nID': 5}},
    'draw-1': {'seed': 0, 'set': {'arg0': 11, 'this.m_nID': 5}},
    'draw-2': {'seed': 1, 'set': {'arg0': 11, 'this.m_nID': 10}},
    'draw-3': {'seed': 3, 'set': {'arg0': 3, 'this.m_nID': 9}},
    'draw-4': {'seed': 4, 'set': {'arg0': 3, 'this.m_nID': 8}},
    'draw-5': {'seed': 7, 'set': {'arg0': 11, 'this.m_nID': 9}},
    'draw-6': {'seed': 10, 'set': {'arg0': 3, 'this.m_nID': 11}},
    'draw-7': {'seed': 11, 'set': {'arg0': 11, 'this.m_nID': 3}},
    'draw-8': {'seed': 16, 'set': {'arg0': 11, 'this.m_nID': 6}},
    'draw-9': {'seed': 20, 'set': {'arg0': 11, 'this.m_nID': 8}},
    'draw-10': {'seed': 21, 'set': {'arg0': 3, 'this.m_nID': 6}},
    'draw-11': {'seed': 0, 'set': {'arg0': 11, 'this.m_nID': 2}},
    'draw-12': {'seed': 0, 'set': {'arg0': 11, 'this.m_nID': 4}},
    'draw-13': {'seed': 0, 'set': {'arg0': 3, 'this.m_nID': 2}},
    'draw-14': {'seed': 0, 'set': {'arg0': 3, 'this.m_nID': 3}},
    'draw-15': {'seed': 2, 'set': {'arg0': 3, 'this.m_nID': 4}},
    'draw-16': {'seed': 3, 'set': {'arg0': 11, 'this.m_nID': 7}},
    'draw-17': {'seed': 5, 'set': {'arg0': 3, 'this.m_nID': 5}},
    'draw-18': {'seed': 8, 'set': {'arg0': 11, 'this.m_nID': 9}},
    'id13-wizard': {'seed': 2, 'set': {'arg0': 11, 'this.m_nID': 13}},
    'id13-cleric': {'seed': 2, 'set': {'arg0': 3, 'this.m_nID': 13}},
    'id7-cleric': {'seed': 2, 'set': {'arg0': 3, 'this.m_nID': 7}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
