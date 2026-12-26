"""0x69A430 CScreenWorldMap::TimerAsynchronousUpdate, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 9 of the 10
basic blocks of the original.
No set reaches 0x69A45C.
"""
import world

CASE = world.case(0x69A430, 122, 'CScreenWorldMap', 'CScreenWorldMap::TimerAsynchronousUpdate')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 4},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
