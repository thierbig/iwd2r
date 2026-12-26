"""0x6312D0 CScreenInventory::SwapWithWeaponSet, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 39 of the 47
basic blocks of the original.
The weapon set keeps to 0..3, the four buttons there are.
"""
import world

CASE = world.case(0x6312D0, 535, 'CScreenInventory', 'CScreenInventory::SwapWithWeaponSet')

SETS = {
    'draw-0': {'seed': 0, 'set': {'arg0': 2}},
    'draw-1': {'seed': 5, 'set': {'arg0': 2}},
    'draw-2': {'seed': 1, 'set': {'arg0': 2}},
    'draw-3': {'seed': 5, 'set': {'arg0': 2, 'GetShare#0.out2.m_equipment.m_items[42]': 0}},
    'draw-4': {'seed': 7, 'set': {'arg0': 2}},
    'draw-5': {'seed': 8, 'set': {'arg0': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
