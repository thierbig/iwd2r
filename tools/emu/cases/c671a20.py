"""0x671A20 CScreenStore::EngineActivated, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 43 of the 55
basic blocks of the original.
"""
import world

CASE = world.case(0x671A20, 660, 'CScreenStore', 'CScreenStore::EngineActivated')

SETS = {
    'draw-0': {'seed': 4},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 6},
    'draw-4': {'seed': 2, 'set': {'CUIControlButton->SetToolTipStrRef#0.ret': 2}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
