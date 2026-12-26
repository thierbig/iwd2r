"""0x697D80 CUIControlButtonClock::TimerAsynchronousUpdate, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 11 of the 11
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x697D80, 192, 'CUIControlButtonClock', 'CUIControlButtonClock::TimerAsynchronousUpdate')

SETS = {
    'draw-0': {'seed': 409},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 3},
    'draw-4': {'seed': 4},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
