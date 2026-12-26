"""0x600370 CScreenConnection::ResetCreateGamePanel, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 13 of the 17
basic blocks of the original.
No set reaches the assertions at 0x600387, 0x6003AE.
"""
import world

CASE = world.case(0x600370, 203, 'CScreenConnection', 'CScreenConnection::ResetCreateGamePanel')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
