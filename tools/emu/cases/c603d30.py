"""0x603D30 CUIControlButtonConnectionProtocolProtocol::OnLButtonClick, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 19 of the 22
basic blocks of the original.
No set reaches the assertion at 0x603D5B.
"""
import world

CASE = world.case(0x603D30, 324, 'CUIControlButtonConnectionProtocolProtocol', 'CUIControlButtonConnectionProtocolProtocol::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 2},
    'draw-1': {'seed': 6},
    'draw-2': {'seed': 8},
    'draw-3': {'seed': 12},
    'draw-4': {'seed': 0},
    'draw-5': {'seed': 2, 'set': {'this.m_nID': 3}},
    'draw-6': {'seed': 5},
    'draw-7': {'seed': 7},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
