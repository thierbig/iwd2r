"""0x684690 CUIControlButtonStoreRequesterPlusMinus::AdjustValue, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 16 of the 19
basic blocks of the original.
"""
import world

CASE = world.case(0x684690, 281, 'CUIControlButtonStoreRequesterPlusMinus', 'CUIControlButtonStoreRequesterPlusMinus::AdjustValue')

SETS = {
    'draw-0': {'seed': 8},
    'draw-1': {'seed': 0, 'set': {'this.m_nID': 4, 'chitin.m_pEngineStore.field_14DE': 3}},
    'draw-2': {'seed': 9},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 8, 'set': {'chitin.m_pEngineStore.field_14E2': 8}},
    'draw-5': {'seed': 8, 'set': {'GetGroupItem#0.ret': 3}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
