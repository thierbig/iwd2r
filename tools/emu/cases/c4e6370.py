"""0x4E6370 CUIControlButtonScrollBar::TimerAsynchronousUpdate, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 10 of the 13
basic blocks of the original.
No set reaches 0x4E63B3, 0x4E63BA, 0x4E63C5.
"""
import world

CASE = world.case(0x4E6370, 116, 'CUIControlButtonScrollBar', 'CUIControlButtonScrollBar::TimerAsynchronousUpdate')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_nAUCounter': 20}},
    'draw-1': {'seed': 0, 'set': {'this.m_nAUCounter': 20, 'this.m_nDirection': 1}},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 8},
    'draw-4': {'seed': 0, 'set': {
        'arg0': 0,
        'this.m_nAUCounter': 20,
        'TimerAsynchronousUpdate#0.ret': 19,
        'this.m_nDirection': 1,
    }},
    'draw-5': {'seed': 0, 'set': {
        'arg0': 1,
        'this.m_nAUCounter': 20,
        'TimerAsynchronousUpdate#0.ret': 19,
        'this.m_nDirection': 1,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
