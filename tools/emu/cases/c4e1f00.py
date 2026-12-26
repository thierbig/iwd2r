"""0x4E1F00 CUIControlTextDisplay::CopyDisplay, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 30 of the 43
basic blocks of the original.
No set reaches the assertion at 0x4E1F53. No set reaches 0x4E1FA9, 0x4E1FB4,
0x4E1FCD, 0x4E1FCF, 0x4E1FDC, 0x4E1FE4, 0x4E1FF6, 0x4E2001, 0x4E201A, 0x4E2032,
0x4E2097.
No set reaches the assertion at 0x4E1F53. No set reaches 0x4E1FA9, 0x4E1FB4,
0x4E1FCD, 0x4E1FCF, 0x4E1FDC, 0x4E1FE4, 0x4E1FF6, 0x4E2001, 0x4E201A, 0x4E2032,
0x4E2097.
"""
import world

CASE = world.case(0x4E1F00, 491, 'CUIControlTextDisplay', 'CUIControlTextDisplay::CopyDisplay')

SETS = {
    'draw-0': {'seed': 38, 'set': {
        'GetControl():type': 'CUIControlScrollBar*',
        'this.m_size.cy': 50,
        'arg0.m_size.cy': 50,
        'this.m_nMaxDisplayLines': 3,
    }},
    'draw-1': {'seed': 26, 'set': {
        'GetControl():type': 'CUIControlScrollBar*',
        'this.m_size.cy': 50,
        'arg0.m_size.cy': 50,
        'this.m_nMaxDisplayLines': 3,
    }},
    'draw-2': {'seed': 437, 'set': {
        'GetControl():type': 'CUIControlScrollBar*',
        'this.m_size.cy': 90,
        'arg0.m_size.cy': 50,
        'this.m_nMaxDisplayLines': 9,
    }},
    'draw-3': {'seed': 0, 'set': {
        'GetControl():type': 'CUIControlScrollBar*',
        'this.m_size.cy': 90,
        'arg0.m_size.cy': 90,
        'this.m_nMaxDisplayLines': 3,
    }},
    'draw-4': {'seed': 18, 'set': {
        'GetControl():type': 'CUIControlScrollBar*',
        'this.m_size.cy': 90,
        'arg0.m_size.cy': 50,
        'this.m_nMaxDisplayLines': 9,
    }},
    'draw-5': {'seed': 25, 'set': {
        'GetControl():type': 'CUIControlScrollBar*',
        'this.m_size.cy': 50,
        'arg0.m_size.cy': 50,
        'this.m_nMaxDisplayLines': 9,
    }},
    'draw-6': {'seed': 53, 'set': {
        'GetControl():type': 'CUIControlScrollBar*',
        'this.m_size.cy': 90,
        'arg0.m_size.cy': 50,
        'this.m_nMaxDisplayLines': 9,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
