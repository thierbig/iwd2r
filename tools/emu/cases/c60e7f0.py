"""0x60E7F0 CScreenCreateChar::UpdateAbilitiesPanel, in a made-up world (tools/emu/world.py).

10 sets reach 57 of the 58 basic blocks of the original.

'done-button-null' pins arg0.GetControl(0x0) to 0 (PURE receiver-path
pin, recipe 6103A0/607A90) so the pButton != NULL assert at 0x60EB27
(exe __LINE__ 0x1166 = 4454) fires both sides -> EQUAL(assert).
0x60EB3C is the dead add esp,0x10 behind the noreturn UtilAssert
0x780C00, structurally dark.
"""
import world

CASE = world.case(0x60E7F0, 870, 'CScreenCreateChar', 'CScreenCreateChar::UpdateAbilitiesPanel')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 5},
    'draw-4': {'seed': 12},
    'draw-5': {'seed': 16},
    'draw-6': {'seed': 26},
    'draw-7': {'seed': 3},
    'draw-8': {'seed': 4},
    'done-button-null': {'seed': 0, 'set': {'arg0.GetControl(0x0)': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
