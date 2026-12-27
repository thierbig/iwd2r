"""0x60A5C0 CScreenCreateChar::ResetArcaneSpellsPanel, in a made-up world (tools/emu/world.py).

9 sets; they reach 55 of the 56 basic blocks of the original.

'sorcerer' opens the CLASSMASK_SORCERER arm (0x60a699..0x60a6d5): the
inlined C2DArray::GetAt(CPoint(m_nSpellLevel-1, nClassLevel-1)) bounds
dance over m_tKnownSpellsSorcerer (exe sizes at pObjectGame+0x594/+0x596,
data +0x58c, empty-string fallback +0x590).  Needs the BARD bit clear
(test al,0x2 at 0x60a61a -> je 0x60a694) and the SORCERER bit set
(test ah,0x2 at 0x60a694, ah = 0x200; note CAIObjectType::Set 0x40b6e0
re-derives a ZERO mask from m_nClass, so the pin must be nonzero),
sizes 8x8, and GetClassLevel 3 so level-1/classLevel-1 stay in bounds.
'sorcerer-oob' pins GetClassLevel 30 so the classLevel index misses the
table and lands in the bounds-fail tail 0x60a6e5 (empty-CString fallback
at pObjectGame+0x590).  'ctrl2-null' fires the button assert
(GetControl(0x2) -> 0, UTIL_ASSERT at InfScreenCreateChar.cpp line 2528,
block 0x60a7f4 -> UtilAssert 0x780c00, both sides terminate there:
EQUAL(assert)).  Missed: 0x60a809 only, the add esp,0x10 behind the
noreturn assert — structurally unreachable.
"""
import world

CASE = world.case(0x60A5C0, 855, 'CScreenCreateChar', 'CScreenCreateChar::ResetArcaneSpellsPanel')

SETS = {
    'draw-0': {'seed': 7},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
    'draw-4': {'seed': 4},
    'draw-5': {'seed': 5},
    'sorcerer': {'seed': 3,
                 'set': {'arg1.m_startTypeAI.m_nClassMask': 0x200,
                         'chitin.m_pObjectGame.m_ruleTables.m_tKnownSpellsSorcerer.m_nSizeX': 8,
                         'chitin.m_pObjectGame.m_ruleTables.m_tKnownSpellsSorcerer.m_nSizeY': 8,
                         'GetClassLevel#0.ret': 3}},
    'sorcerer-oob': {'seed': 3,
                     'set': {'arg1.m_startTypeAI.m_nClassMask': 0x200,
                             'chitin.m_pObjectGame.m_ruleTables.m_tKnownSpellsSorcerer.m_nSizeX': 8,
                             'chitin.m_pObjectGame.m_ruleTables.m_tKnownSpellsSorcerer.m_nSizeY': 8,
                             'GetClassLevel#0.ret': 30}},
    'ctrl2-null': {'seed': 6, 'set': {'arg0.GetControl(0x2)': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
