"""0x4D26C0 CUIControlBase::SetToolTipStrRef, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 5 of the 5
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x4D26C0, 129, 'CUIControlBase', 'CUIControlBase::SetToolTipStrRef')

SETS = {
    'draw-0': {'seed': 4},
    'draw-1': {'seed': 4, 'set': {'arg1': 0}},
    'draw-2': {'seed': 4, 'set': {'arg0': 4294967295, 'arg2': 3}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
