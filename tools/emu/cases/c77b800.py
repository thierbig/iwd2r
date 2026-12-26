"""0x77B800 CUIControlButton85C434::TimerAsynchronousUpdate, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 8 of the 8
basic blocks of the original.
Every block is reached.

Without the fix (commit fa26d04c9) the sets draw-0, draw-1, draw-2, draw-3,
draw-4 differ.
"""
import world

CASE = world.case(0x77B800, 67, 'CUIControlButton85C434', 'CUIControlButton85C434::TimerAsynchronousUpdate')

SETS = {
    'draw-0': {'seed': 0, 'set': {'GetControl(0x3):type': 'CUIControlTextDisplay*', 'this.m_nAUCounter': 20}},
    'draw-1': {'seed': 1, 'set': {'GetControl(0x3):type': 'CUIControlTextDisplay*', 'this.m_nAUCounter': 19}},
    'draw-2': {'seed': 4, 'set': {'GetControl(0x3):type': 'CUIControlTextDisplay*', 'this.m_nAUCounter': 0}},
    'draw-3': {'seed': 5, 'set': {'GetControl(0x3):type': 'CUIControlTextDisplay*', 'this.m_nAUCounter': 20}},
    'draw-4': {'seed': 17, 'set': {
        'GetControl(0x3):type': 'CUIControlTextDisplay*',
        'this.m_nAUCounter': 20,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
