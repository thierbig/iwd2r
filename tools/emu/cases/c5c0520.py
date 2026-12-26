"""0x5C0520 CInfGame::GetSaveGames, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 15 of the 38
basic blocks of the original.
"""
import world

CASE = world.case(0x5C0520, 527, 'CInfGame', 'CInfGame::GetSaveGames', clean=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
