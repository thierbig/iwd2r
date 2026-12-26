"""0x604210 CUIControlButtonConnectionSerialBaudRate::CUIControlButtonConnectionSerialBaudRate, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 13 of the 18
basic blocks of the original.
No set reaches 0x60426A, 0x604271, 0x60428D, 0x604294.
"""
import world

CASE = world.case(0x604210, 275, 'CUIControlButtonConnectionSerialBaudRate', 'CUIControlButtonConnectionSerialBaudRate::CUIControlButtonConnectionSerialBaudRate')

SETS = {
    'draw-0': {'seed': 4},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 8},
    'draw-3': {'seed': 11},
    'draw-4': {'seed': 8, 'set': {'this.m_nID': 6}},
    'draw-5': {'seed': 14},
    'draw-6': {'seed': 4, 'set': {'CUIControlButton3State#0.ret': 6}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
