"""0x67C570 CScreenStore::OnRentRoomButtonClick, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach 24 of the 26
basic blocks of the original.
'no-game' pins m_pObjectGame to 0 so both sides fire the pGame assert
(0x67C59D / ours line 7233).
Still unreachable: 0x67C5B2 / 0x67C60F, dead add-esp tails behind the
noreturn assert.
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
    'no-game': {'seed': 0, 'set': {'chitin.m_pObjectGame': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
