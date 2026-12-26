"""0x604410 CUIControlButtonConnectionSerialBaudRate::OnLButtonClick, in a made-up world (tools/emu/world.py).

10 sets, found by the search in that module; they reach 20 of the 25
basic blocks of the original.
No set reaches the assertion at 0x60443B. No set reaches 0x6044C2, 0x6044F9.
"""
import world

CASE = world.case(0x604410, 291, 'CUIControlButtonConnectionSerialBaudRate', 'CUIControlButtonConnectionSerialBaudRate::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 1, 'set': {'this.m_nID': 4}},
    'draw-1': {'seed': 2, 'set': {'this.m_nID': 3}},
    'draw-2': {'seed': 3, 'set': {'this.m_nID': 7}},
    'draw-3': {'seed': 6, 'set': {'this.m_nID': 6}},
    'draw-4': {'seed': 8, 'set': {'this.m_nID': 9}},
    'draw-5': {'seed': 12, 'set': {'this.m_nID': 10}},
    'draw-6': {'seed': 23, 'set': {'this.m_nID': 8}},
    'draw-7': {'seed': 31, 'set': {'this.m_nID': 5}},
    'draw-8': {'seed': 5, 'set': {'this.m_nID': 4}},
    'draw-9': {'seed': 7, 'set': {'this.m_nID': 4}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
