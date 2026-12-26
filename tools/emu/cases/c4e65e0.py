"""0x4E65E0 CUIControlButtonPlusMinus::TimerAsynchronousUpdate, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 7 of the 7
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x4E65E0, 50, 'CUIControlButtonPlusMinus', 'CUIControlButtonPlusMinus::TimerAsynchronousUpdate')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_nAUCounter': 20}},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 8},
    'draw-3': {'seed': 0, 'set': {
        'this.m_nAUCounter': 20,
        'CUIControlButtonPlusMinus->AdjustValue#0.ret': 0,
        'TimerAsynchronousUpdate#0.ret': 20,
        'arg0': 0,
    }},
    'draw-4': {'seed': 0, 'set': {
        'this.m_nAUCounter': 20,
        'CUIControlButtonPlusMinus->AdjustValue#0.ret': 2,
        'arg0': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
