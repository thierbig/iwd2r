"""0x694BD0 CScreenWorld::SetDialogTokens, in a made-up world (tools/emu/world.py).

10 draws, found by the search in that module, plus 6 race plants; together
they reach all 127 basic blocks of the original.

The race switch reads GetAIType()'s result, a stub whose return is never
filled for class types (fill() has no branch for plain classes) - so the
race byte was stack garbage in every draw. GetAIType now runs natively
(CASE['real']) and the m_nRace plants flow through the real body into the
exe's jump table at 0x695548 (index = race-1): 2->695016 ELF, 3->69501d
HALF_ELF, 4->69502b DWARF, 5->695032 HALFLING, 6->695024 GNOME, 7->695039
HALF_ORC (table bytes verified raw; arms sit in non-ascending address
order, so address order alone mislabels them).
"""
import world

CASE = world.case(0x694BD0, 2423, 'CScreenWorld', 'CScreenWorld::SetDialogTokens')
CASE['real'] = ('CGameObject::GetAIType',)

SETS = {
    'draw-0': {'seed': 6},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 4},
    'draw-4': {'seed': 7},
    'draw-5': {'seed': 9},
    'draw-6': {'seed': 427},
    'draw-7': {'seed': 359},
    'draw-8': {'seed': 5},
    'draw-9': {'seed': 12},
    'race-elf': {'seed': 0, 'set': {'arg0.m_typeAI.m_nRace': 2}},
    'race-half-elf': {'seed': 0, 'set': {'arg0.m_typeAI.m_nRace': 3}},
    'race-dwarf': {'seed': 0, 'set': {'arg0.m_typeAI.m_nRace': 4}},
    'race-halfling': {'seed': 0, 'set': {'arg0.m_typeAI.m_nRace': 5}},
    'race-gnome': {'seed': 0, 'set': {'arg0.m_typeAI.m_nRace': 6}},
    'race-half-orc': {'seed': 0, 'set': {'arg0.m_typeAI.m_nRace': 7}},
    # m_typeAI.m_nGender == 2 (exe const at 0x847cf3, 695083/69508c) unlocks the
    # female-token chain 695092..6951b3; gender != 2 takes 6952d7.
    'gender-f': {'seed': 0, 'set': {'arg0.m_typeAI.m_nGender': 2}},
    'gender-f-dwarf': {'seed': 0,
                       'set': {'arg0.m_typeAI.m_nRace': 4, 'arg0.m_typeAI.m_nGender': 2}},
}

def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
