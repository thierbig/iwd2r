"""0x698860 CScreenWorldMap::CScreenWorldMap, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 107 of the 107
basic blocks of the original.
Every block is reached.

Without the fix (0x699506, the Caps Lock state) the sets draw-0, draw-1 differ.
"""
import world

CASE = world.case(0x698860, 3391, 'CScreenWorldMap', 'CScreenWorldMap::CScreenWorldMap', real=('CKeyInfo::CKeyInfo',), skip=('this+0x100e',))

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
