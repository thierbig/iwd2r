"""0x435110 CInfGame::SetCurrentChapter, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 6 of the 6
basic blocks of the original.
"""
import world

CASE = world.case(0x435110, 51, 'CInfGame', 'CInfGame::SetCurrentChapter', self='chitin.m_pObjectGame', clean=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 0, 'set': {'CVariableHash->FindKey#0.ret': 0}},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
