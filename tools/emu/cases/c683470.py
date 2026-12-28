"""0x683470 CUIControlButtonStoreRentRoomRoomPicture::OnLButtonClick, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 13 of the 16
basic blocks of the original.
'no-store' pins m_pEngineStore to 0 so the pStore assertion at
0x683483 fires on both sides (EQUAL(assert)).
Still unreachable: 0x683498, 0x68351C, 0x68352E, dead add-esp tails
behind the noreturn asserts.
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
    'no-store': {'seed': 0, 'set': {'chitin.m_pEngineStore': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
