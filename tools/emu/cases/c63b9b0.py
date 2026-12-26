"""0x63B9B0 CScreenLoad::TimerAsynchronousUpdate, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 14 of the 14
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x63B9B0, 230, 'CScreenLoad', 'CScreenLoad::TimerAsynchronousUpdate')

SETS = {
    'draw-0': {'seed': 17},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 23},
    'draw-3': {'seed': 21},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
