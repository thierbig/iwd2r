"""0x607A90 CScreenCreateChar::EnableMainPanel, in a made-up world (tools/emu/world.py).

5 sets reaching 26 of the 27 basic blocks of the original.
panel-null plants GetPanel(0) NULL (PURE receiver-path pin keyed by the
exact call tag) to drive the pPanel != NULL assert 0x607AA8
(EQUAL(assert)).  0x607ABD stays dark: the dead add esp,0x10 behind the
noreturn UtilAssert 0x780C00.  Side-by-side clean; ours keeps the four
iwd2r NULL guards on the border panels where the exe calls unguarded.
"""
import world

CASE = world.case(0x607A90, 276, 'CScreenCreateChar', 'CScreenCreateChar::EnableMainPanel')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 4},
    'draw-3': {'seed': 7},
    'panel-null': {'seed': 0, 'set': {'this+0x30.GetPanel(0x0)': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
