"""0x605570 CUIControlButtonConnection605570::CUIControlButtonConnection605570, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 12 of the 13
basic blocks of the original.
No set reaches 0x6055F6.
"""
import world

CASE = world.case(0x605570, 237, 'CUIControlButtonConnection605570', 'CUIControlButtonConnection605570::CUIControlButtonConnection605570')

SETS = {
    'draw-0': {'seed': 12},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 6},
    'draw-3': {'seed': 15},
    'draw-4': {'seed': 0, 'set': {'this.m_nID': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
