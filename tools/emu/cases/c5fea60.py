"""0x5FEA60 CScreenConnection::OnJoinGameButtonClick, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 16 of the 17
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x5FEA60, 258, 'CScreenConnection', 'CScreenConnection::OnJoinGameButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 672},
    'draw-3': {'seed': 5},
    'draw-4': {'seed': 7},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
