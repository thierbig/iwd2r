"""0x60FC60 CScreenCreateChar::UpdateClassPanel, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 33 of the 34
basic blocks of the original.  The miss 0x60fce1 is the add esp,0x10
that follows the noreturn CUtil::UtilAssert (0x780c00) of the m_nID
default arm -- dead in the exe too, never runs on either side.  The
assert arm itself is driven (draw-2 pins GetControl(9).m_nID=1) and
compares EQUAL(assert).
"""
import world

CASE = world.case(0x60FC60, 261, 'CScreenCreateChar', 'CScreenCreateChar::UpdateClassPanel')

SETS = {
    'draw-0': {'seed': 6},
    'draw-1': {'seed': 9},
    'draw-2': {'seed': 0, 'set': {'arg0.GetControl(0x9).m_nID': 1}},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 1},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
