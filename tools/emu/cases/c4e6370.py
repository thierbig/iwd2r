"""0x4E6370 CUIControlButtonScrollBar::TimerAsynchronousUpdate, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 12 of the 13
basic blocks of the original (draw-6 pins DIRECTION_DOWN, driving the
m_nDirection==2 arm 0x4E63BA/0x4E63C5: both sides call
CUIControlScrollBar->OnScrollDown on &this.m_pScrollBar, records identical).
The one miss, 0x4E63B3, is the dead `add esp,0x10; pop esi; ret 4` tail behind
the noreturn UtilAssert 0x780C00 (id 0x2441, ChUIControls.cpp:9281) -- the
default direction arm; no run can reach it on either side.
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
    'draw-6': {'seed': 0, 'set': {
        'this.m_nAUCounter': 20,
        'this.m_nDirection': 2,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
