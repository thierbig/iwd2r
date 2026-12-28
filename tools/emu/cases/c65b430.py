"""0x65B430 CScreenSave::OnDeleteButtonClick, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 17 of the 21
basic blocks of the original.
0x65B492 is dead: the compiler re-checks the arg0 range it just
asserted noreturn at 0x65B470; 0x65B486/0x65B4A8/0x65B501 are the dead
add esp tails behind those noreturn asserts.
"""
import world

CASE = world.case(0x65B430, 321, 'CScreenSave', 'CScreenSave::OnDeleteButtonClick')

SETS = {
    'draw-0': {'seed': 3},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 11},
    'draw-3': {'seed': 12},
    # GetPanel(0) == NULL -> "panel != NULL" assert (65b4ec)
    'assert-panel': {'seed': 3, 'set': {'this+0x30.GetPanel(0x0)': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
