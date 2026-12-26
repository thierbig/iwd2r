"""0x5FFD20 CScreenConnection::UpdateTCPIPPanel, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 14 of the 20
basic blocks of the original.
No set reaches the assertions at 0x5FFD36, 0x5FFD76, 0x5FFDBF.
"""
import world

CASE = world.case(0x5FFD20, 203, 'CScreenConnection', 'CScreenConnection::UpdateTCPIPPanel')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
