"""0x683640 CUIControlButtonStoreRentRoomRent::~CUIControlButtonStoreRentRoomRent, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 7 of the 8
basic blocks of the original.
No set reaches 0x683694 (CVidFont::~CVidFont).
"""
import world

CASE = world.case(0x683640, 151, 'CUIControlButtonStoreRentRoomRent', 'CUIControlButtonStoreRentRoomRent::~CUIControlButtonStoreRentRoomRent')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
