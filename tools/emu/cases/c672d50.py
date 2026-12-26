"""0x672D50 CScreenStore::TimerSynchronousUpdate, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 21 of the 21
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x672D50, 201, 'CScreenStore', 'CScreenStore::TimerSynchronousUpdate')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 1, 'set': {'CVidMode->Flip#0.ret': 0}},
    'draw-3': {'seed': 1, 'set': {'CVidMode->Flip#0.ret': 1, 'this.field_5A8': 3}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
