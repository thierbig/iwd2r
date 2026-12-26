"""0x5C09C0 CInfGame::GetDirSaveRoot, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 8 of the 8
basic blocks of the original.
"""
import world

CASE = world.case(0x5C09C0, 192, 'CInfGame', 'CInfGame::GetDirSaveRoot', self='chitin.m_pObjectGame', clean=True)

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 5},
    'draw-2': {'seed': 6},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
