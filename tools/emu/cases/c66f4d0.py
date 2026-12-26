"""0x66F4D0 CScreenStart::TimerSynchronousUpdate, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 6 of the 6
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x66F4D0, 58, 'CScreenStart', 'CScreenStart::TimerSynchronousUpdate')

SETS = {
    'draw-0': {'seed': 2},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 4},
    'draw-3': {'seed': 5},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
