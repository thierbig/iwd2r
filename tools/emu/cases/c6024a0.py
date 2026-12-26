"""0x6024A0 CScreenConnection::OnLobbyExitButtonClick, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 8 of the 8
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x6024A0, 170, 'CScreenConnection', 'CScreenConnection::OnLobbyExitButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
