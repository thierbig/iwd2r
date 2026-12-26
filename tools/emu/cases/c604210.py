"""0x604210 CUIControlButtonConnectionSerialBaudRate::CUIControlButtonConnectionSerialBaudRate, in a made-up world (tools/emu/world.py).

10 sets, found by the search in that module; they reach 16 of the 18
basic blocks of the original.
No set reaches the assertion at 0x6042A2.
"""
import world

CASE = world.case(0x604210, 275, 'CUIControlButtonConnectionSerialBaudRate', 'CUIControlButtonConnectionSerialBaudRate::CUIControlButtonConnectionSerialBaudRate')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_nID': 7}},
    'draw-1': {'seed': 1, 'set': {'this.m_nID': 9}},
    'draw-2': {'seed': 3, 'set': {'this.m_nID': 10}},
    'draw-3': {'seed': 4, 'set': {'this.m_nID': 6}},
    'draw-4': {'seed': 9, 'set': {'this.m_nID': 8}},
    'draw-5': {'seed': 10, 'set': {'this.m_nID': 4}},
    'draw-6': {'seed': 13, 'set': {'this.m_nID': 5}},
    'draw-7': {'seed': 23, 'set': {'this.m_nID': 11}},
    'draw-8': {'seed': 2, 'set': {'this.m_nID': 9}},
    'draw-9': {'seed': 5, 'set': {'this.m_nID': 9}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
