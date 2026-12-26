"""0x60D280 CScreenCreateChar::UpdateMonkPaladinSpecializationPanel, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 113 of the 135
basic blocks of the original.
"""
import world

CASE = world.case(0x60D280, 1682, 'CScreenCreateChar', 'CScreenCreateChar::UpdateMonkPaladinSpecializationPanel')

SETS = {
    'draw-0': {'seed': 14},
    'draw-1': {'seed': 18},
    'draw-2': {'seed': 345},
    'draw-3': {'seed': 594},
    'draw-4': {'seed': 14, 'set': {'CUIControlButton3State->SetInactiveRender#16.ret': 0}},
    'draw-5': {'seed': 14, 'set': {'SetEnabled#8.ret': 6}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
