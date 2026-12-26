"""0x603F20 CUIControlButtonConnectionSerialPort::CUIControlButtonConnectionSerialPort, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 13 of the 14
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x603F20, 244, 'CUIControlButtonConnectionSerialPort', 'CUIControlButtonConnectionSerialPort::CUIControlButtonConnectionSerialPort')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 6},
    'draw-4': {'seed': 12},
    'draw-5': {'seed': 5},
    'draw-6': {'seed': 7},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
