"""0x5FB280 CScreenConnection::OnLButtonDblClk, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 4 of the 4
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x5FB280, 41, 'CScreenConnection', 'CScreenConnection::OnLButtonDblClk')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 7},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
