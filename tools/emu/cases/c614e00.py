"""0x614E00 CScreenCreateChar::IsNameOnExportList, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 13 of the 14
basic blocks of the original.  The miss 0x614e41 is the add esp,0x10
that follows the noreturn CUtil::UtilAssert (0x780c00, id 0x20b1) of
the m_pCharacters != NULL guard -- dead in the exe too.  The assert
arm itself is driven (draw-2 pins this.m_pCharacters=0) and compares
EQUAL(assert).
"""
import world

CASE = world.case(0x614E00, 238, 'CScreenCreateChar', 'CScreenCreateChar::IsNameOnExportList')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 8},
    'draw-2': {'seed': 0, 'set': {'this.m_pCharacters': 0}},
    'draw-3': {'seed': 15},
    'draw-4': {'seed': 16},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
