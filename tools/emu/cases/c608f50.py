"""0x608F50 CScreenCreateChar::ResetMonkPaladinSpecializationPanel, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 23 of the 24
basic blocks of the original.  The miss 0x60908b is the add esp,0x10
that follows the noreturn CUtil::UtilAssert (0x780c00, id 0x75f) of
the m_nClass default arm -- dead in the exe too.  The assert arm
itself is driven (class pins outside MONK/PALADIN) and compares
EQUAL(assert).
"""
import world

CASE = world.case(0x608F50, 356, 'CScreenCreateChar', 'CScreenCreateChar::ResetMonkPaladinSpecializationPanel')

SETS = {
    'draw-0': {'seed': 1, 'set': {'arg1.m_startTypeAI.m_nClass': 6}},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 14},
    'draw-4': {'seed': 20},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
