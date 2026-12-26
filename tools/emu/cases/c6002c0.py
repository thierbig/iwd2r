"""0x6002C0 CScreenConnection::ResetTCPIPPanel, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 10 of the 16
basic blocks of the original.
No set reaches the assertions at 0x6002D5, 0x6002FC, 0x600323.
"""
import world

CASE = world.case(0x6002C0, 161, 'CScreenConnection', 'CScreenConnection::ResetTCPIPPanel')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
