"""0x6052A0 CUIControlButtonConnection6052A0::CUIControlButtonConnection6052A0, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 14 of the 15
basic blocks of the original.
No set reaches 0x60532B.
"""
import world

CASE = world.case(0x6052A0, 267, 'CUIControlButtonConnection6052A0', 'CUIControlButtonConnection6052A0::CUIControlButtonConnection6052A0')

SETS = {
    'draw-0': {'seed': 278},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 3},
    'draw-4': {'seed': 8},
    'draw-5': {'seed': 9},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
