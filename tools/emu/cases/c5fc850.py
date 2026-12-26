"""0x5FC850 CScreenConnection::DismissPopup, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 33 of the 42
basic blocks of the original.
No set reaches the assertions at 0x5FC887, 0x5FC8FA, 0x5FC960. No set reaches
0x5FC86E, 0x5FC9C9 (CImm::sub_7C2E10), 0x5FC9DB.

Without the fix (a covered pop-up is disabled, EnablePopupPanel hands on its
flag) the sets draw-0, draw-2 differ.
"""
import world

CASE = world.case(0x5FC850, 418, 'CScreenConnection', 'CScreenConnection::DismissPopup')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 7},
    'draw-3': {'seed': 9},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
