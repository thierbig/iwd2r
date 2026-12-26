"""0x607980 CScreenCreateChar::TimerAsynchronousUpdate, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 11 of the 11
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x607980, 188, 'CScreenCreateChar', 'CScreenCreateChar::TimerAsynchronousUpdate')

SETS = {
    'draw-0': {'seed': 5},
    'draw-1': {'seed': 9},
    'draw-2': {'seed': 16},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
