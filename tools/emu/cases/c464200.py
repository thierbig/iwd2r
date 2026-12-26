"""0x464200 CGameAIBase::TakeItemListParty, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 30 of the 126
basic blocks of the original.
"""
import world

CASE = world.case(0x464200, 1866, 'CGameAIBase', 'CGameAIBase::TakeItemListParty')

SETS = {
    'draw-0': {'seed': 5},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 22},
    'draw-3': {'seed': 1},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
