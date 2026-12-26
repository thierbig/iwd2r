"""0x67C570 CScreenStore::OnRentRoomButtonClick, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 23 of the 26
basic blocks of the original.
"""
import world

CASE = world.case(0x67C570, 388, 'CScreenStore', 'CScreenStore::OnRentRoomButtonClick')

SETS = {
    'draw-0': {'seed': 14},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 5},
    'draw-5': {'seed': 1, 'set': {'this.m_dwRoomType': 2, 'chitin.m_pObjectGame.m_gameSave.m_nPartyGold': 4}},
    'draw-6': {'seed': 2},
    'draw-7': {'seed': 12},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
