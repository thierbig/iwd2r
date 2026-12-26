"""0x602170 CScreenConnection::OnLobbyNewGameButtonClick, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 25 of the 27
basic blocks of the original.
No set reaches 0x6022DB, 0x6022F3.

Left out: starting a network game (the direct play parts are not in ours).
"""
import world

CASE = world.case(0x602170, 482, 'CScreenConnection', 'CScreenConnection::OnLobbyNewGameButtonClick')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 5},
    'draw-2': {'seed': 7},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
