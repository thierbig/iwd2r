"""0x5C0A80 CInfGame::GetDirSave, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 6 of the 6
basic blocks of the original.
"""
import world

CASE = world.case(0x5C0A80, 167, 'CInfGame', 'CInfGame::GetDirSave')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
