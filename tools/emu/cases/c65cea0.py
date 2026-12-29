"""0x65CEA0 CScreenSave::EnableMainPanel, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 16 of the 17
basic blocks of the original.
The 1 miss (0x65CECD) is the dead add esp,0x10 behind noreturn
UtilAssert 0x780c00.
'assert-null' pins the pure GetPanel(0) lookup (receiver this+0x30, exe
reads [ebp+0x30] and calls 0x4d4000 at 0x65cea9) to 0, so both sides
fire the pPanel != NULL assert at 0x65ceb8 (id 0x72a = 1834, line 1834
"pPanel != NULL").
"""
import world

CASE = world.case(0x65CEA0, 198, 'CScreenSave', 'CScreenSave::EnableMainPanel')

SETS = {
    'draw-0': {'seed': 2},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 13},
    'assert-null': {'seed': 0, 'set': {'this+0x30.GetPanel(0x0)': 0}},  # pPanel != NULL
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
