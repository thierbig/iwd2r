"""0x5FE930 CScreenConnection::OnCancelButtonClick, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 13 of the 14
basic blocks of the original.
No set reaches 0x5FE99E.
"""
import world

CASE = world.case(0x5FE930, 198, 'CScreenConnection', 'CScreenConnection::OnCancelButtonClick')

SETS = {
    'draw-0': {'seed': 3},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 3, 'set': {'DismissPopup#0.ret': 2387}},
    'draw-3': {'seed': 3, 'set': {'DismissPopup#0.ret': 2386}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
