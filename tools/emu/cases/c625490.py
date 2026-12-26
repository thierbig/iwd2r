"""0x625490 CScreenInventory::EngineGameInit, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 42 of the 53
basic blocks of the original.
No set reaches the assertions at 0x6256A2, 0x6256CE, 0x62570C, 0x625748. No set
reaches 0x62555B, 0x62556C (CUIManager::AddPanel), 0x62559B
(CUIManager::GetPanel), 0x6256E3, 0x625721.
"""
import world

CASE = world.case(0x625490, 806, 'CScreenInventory', 'CScreenInventory::EngineGameInit')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
