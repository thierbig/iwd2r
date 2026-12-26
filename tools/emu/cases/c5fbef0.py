"""0x5FBEF0 CScreenConnection::TimerSynchronousUpdate, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 31 of the 33
basic blocks of the original.
No set reaches 0x5FC065, 0x5FC06B.
"""
import world

CASE = world.case(0x5FBEF0, 396, 'CScreenConnection', 'CScreenConnection::TimerSynchronousUpdate')

SETS = {
    'draw-0': {'seed': 14},
    'draw-1': {'seed': 36},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 2},
    'draw-4': {'seed': 9},
    'draw-5': {'seed': 39},
    'draw-6': {'seed': 31},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
