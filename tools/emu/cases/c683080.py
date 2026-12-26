"""0x683080 CUIControlButtonStoreRentRoomRoomSelect::CUIControlButtonStoreRentRoomRoomSelect, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 12 of the 15
basic blocks of the original.
No set reaches 0x683127, 0x68312E.
"""
import world

CASE = world.case(0x683080, 298, 'CUIControlButtonStoreRentRoomRoomSelect', 'CUIControlButtonStoreRentRoomRoomSelect::CUIControlButtonStoreRentRoomRoomSelect')

SETS = {
    'draw-0': {'seed': 25},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 515},
    'draw-3': {'seed': 25, 'set': {'Fetch#0.ret': 1, 'CSound#0.ret': 4294967291, 'SetText#0.ret': 4}},
    'draw-4': {'seed': 25, 'set': {'~CSound#0.ret': 7}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
