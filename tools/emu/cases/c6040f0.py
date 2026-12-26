"""0x6040F0 CUIControlButtonConnectionSerialPort::OnLButtonClick, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 17 of the 21
basic blocks of the original.
No set reaches the assertion at 0x60411B. No set reaches 0x6041BA.
"""
import world

CASE = world.case(0x6040F0, 260, 'CUIControlButtonConnectionSerialPort', 'CUIControlButtonConnectionSerialPort::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 5},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 6},
    'draw-3': {'seed': 8},
    'draw-4': {'seed': 12},
    'draw-5': {'seed': 7},
    'draw-6': {'seed': 5, 'set': {
        'UpdatePopupPanel#0.ret': 1,
        'this.m_nID': 0,
        'chitin.m_pEngineConnection.m_lPopupStack.n0.data.m_nID': 53,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
