"""0x66FE20 CScreenStart::ResetErrorPanel, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 33 of the 38
basic blocks of the original.
The GetControl pins fire the asserts at 0x66FF15 (control 0 NULL) and
0x66FF7D (loop control NULL).
Unreachable, both sides: 0x66FE65/0x66FF2A/0x66FF92 are dead add esp,0x10
tails behind noreturn UtilAssert 0x780C00 (the switch default and the two
control asserts never return), and 0x66FF9E (+tail 0x66FFB4) is the loop
index range assert - m_nID only ever maps to 0..2 at 0x66FE7B..0x66FE93, so
the index stays in [0,3].
"""
import world

CASE = world.case(0x66FE20, 548, 'CScreenStart', 'CScreenStart::ResetErrorPanel')

SETS = {
    'draw-0': {'seed': 7},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 0, 'set': {'arg0.m_nID': 2}},
    'draw-4': {'seed': 0, 'set': {'arg0.m_nID': 3}},
    'draw-5': {'seed': 7, 'set': {'CUIControlButton->SetText#1.ret': 5}},
    'assert-667': {'seed': 7, 'set': {'arg0.GetControl(0x0)': 0}},
    'assert-670': {'seed': 0, 'set': {'arg0.m_nID': 2, 'arg0.GetControl(0x1)': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
