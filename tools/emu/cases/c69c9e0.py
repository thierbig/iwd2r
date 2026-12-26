"""0x69C9E0 CScreenWorldMap::StopWorldMap, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 26 of the 28
basic blocks of the original.
No set reaches the assertion at 0x69CA78.
"""
import world

CASE = world.case(0x69C9E0, 347, 'CScreenWorldMap', 'CScreenWorldMap::StopWorldMap', skip=('m_delete',))

SETS = {
    'draw-0': {'seed': 6},
    'draw-1': {'seed': 0, 'set': {'this.m_bInControl': 1}},
    'draw-2': {'seed': 21},
    'draw-3': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
