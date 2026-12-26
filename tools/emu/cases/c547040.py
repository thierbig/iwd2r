"""0x547040 CRuleTables::GetSaveAdjustmentForSourceSprite, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 14 of the 18
basic blocks of the original.
"""
import world

CASE = world.case(0x547040, 195, 'CRuleTables', 'CRuleTables::GetSaveAdjustmentForSourceSprite')

SETS = {
    'draw-0': {'seed': 13},
    'draw-1': {'seed': 19},
    'draw-2': {'seed': 22},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 1},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
