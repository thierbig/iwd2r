"""0x683470 CUIControlButtonStoreRentRoomRoomPicture::OnLButtonClick, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 12 of the 16
basic blocks of the original.
No set reaches the assertion at 0x683483. No set reaches 0x68351C
(CScreenStore::UpdateMainPanel), 0x68352E.
"""
import world

CASE = world.case(0x683470, 195, 'CUIControlButtonStoreRentRoomRoomPicture', 'CUIControlButtonStoreRentRoomRoomPicture::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 6},
    'draw-3': {'seed': 12},
    'draw-4': {'seed': 0},
    'draw-5': {'seed': 5},
    'draw-6': {'seed': 7},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
