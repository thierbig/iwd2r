"""0x607A40 CScreenCreateChar::TimerSynchronousUpdate, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 8 of the 8
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x607A40, 76, 'CScreenCreateChar', 'CScreenCreateChar::TimerSynchronousUpdate')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 8},
    'draw-2': {'seed': 1, 'set': {'Render#0.ret': 7, 'CVidMode->Flip#0.ret': 3, 'this.pVidMode': None}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
