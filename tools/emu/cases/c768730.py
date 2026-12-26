"""0x768730 CSpawnFile::Execute, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 10 of the 11
basic blocks of the original.
"""
import world

CASE = world.case(0x768730, 104, 'CSpawnFile', 'CSpawnFile::Execute')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 0, 'set': {'chitin.cNetwork.m_nServiceProvider': 0, 'chitin.cNetwork.m_bIsHost': 0}},
    'draw-3': {'seed': 0, 'set': {'chitin.cNetwork.m_bIsHost': 1, 'chitin.cNetwork.m_nServiceProvider': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
