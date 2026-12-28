"""0x683080 CUIControlButtonStoreRentRoomRoomSelect::CUIControlButtonStoreRentRoomRoomSelect, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 14 of the 15
basic blocks of the original.
'id-5' / 'id-6' pin m_nID so the 0x37D7 / 0x37D8 jump-table arms run
(0x683127 / 0x68312E; the exe Fetches 14295 "Merchant" / 14296 "Noble").
Still unreachable: 0x683152, dead add-esp tail behind the noreturn assert.
"""
import world

CASE = world.case(0x683080, 298, 'CUIControlButtonStoreRentRoomRoomSelect', 'CUIControlButtonStoreRentRoomRoomSelect::CUIControlButtonStoreRentRoomRoomSelect')

SETS = {
    'draw-0': {'seed': 25},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 515},
    'draw-3': {'seed': 25, 'set': {'Fetch#0.ret': 1, 'CSound#0.ret': 4294967291, 'SetText#0.ret': 4}},
    'draw-4': {'seed': 25, 'set': {'~CSound#0.ret': 7}},
    'id-5': {'seed': 0, 'set': {'this.m_nID': 5}},
    'id-6': {'seed': 0, 'set': {'this.m_nID': 6}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
