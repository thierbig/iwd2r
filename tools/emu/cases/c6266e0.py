"""0x6266E0 CScreenInventory::UpdatePersonalItemStatus, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 17 of the 22
basic blocks of the original.
"""
import world

CASE = world.case(0x6266E0, 159, 'CScreenInventory', 'CScreenInventory::UpdatePersonalItemStatus')

SETS = {
    'draw-0': {'seed': 11},
    'draw-1': {'seed': 36},
    'draw-2': {'seed': 1, 'set': {'chitin.m_pObjectGame.m_characterPortraits[1]': 3}},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 1},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
