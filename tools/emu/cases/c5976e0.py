"""0x5976E0 CInfCursor::SetToolTip, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 6 of the 6
basic blocks of the original.
"""
import world

CASE = world.case(0x5976E0, 86, 'CInfCursor', 'CInfCursor::SetToolTip', ours='?SetToolTip@CInfCursor@@QAEXABIPAVCUIControlBase@@ABVCString@@@Z')

SETS = {
    'draw-0': {'seed': 14},
    'draw-1': {'seed': 323},
    'draw-2': {'seed': 15},
    'draw-3': {'seed': 22},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
