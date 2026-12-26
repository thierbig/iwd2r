"""0x603AF0 CUIControlButtonConnectionProtocolProtocol::CUIControlButtonConnectionProtocolProtocol, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 15 of the 18
basic blocks of the original.
No set reaches 0x603B92, 0x603BB4.
"""
import world

CASE = world.case(0x603AF0, 343, 'CUIControlButtonConnectionProtocolProtocol', 'CUIControlButtonConnectionProtocolProtocol::CUIControlButtonConnectionProtocolProtocol')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 6},
    'draw-4': {'seed': 12},
    'draw-5': {'seed': 12, 'set': {'this.m_nID': 3}},
    'draw-6': {'seed': 5},
    'draw-7': {'seed': 7},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
