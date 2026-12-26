"""0x69A920 CScreenWorldMap::OnMapMouseMove, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 14 of the 14
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x69A920, 170, 'CScreenWorldMap', 'CScreenWorldMap::OnMapMouseMove')

SETS = {
    'draw-0': {'seed': 6},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 7},
    'draw-3': {'seed': 10},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
