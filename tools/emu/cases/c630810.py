"""0x630810 CScreenInventory::FindFreePersonalSlot, in a made-up world (tools/emu/world.py).

6 sets: 5 found by the search, 1 written by hand; together they reach 20 of the 21
basic blocks of the original.
draw-0..4 (search): the icon empty or not, the quick slots 0x65..0x6C compared with
GetNumQuickWeaponSlots 0x5BACE0, MapButtonIdToInventoryId 0x630BD0 and
InventoryInfoPersonal 0x5BB600; draw-0 runs two rounds (ids 1 and 0x65), draw-1 one
round (id 0, empty icon), draw-2 none (the first id is above the last: it returns
the last id).
no-game (hand): chitin.m_pObjectGame is NULL and the loop runs (first 1, last 3, step 1):
the assert 0x21C6 (line 8638) fires on both sides (UtilAssert 0x780C00 at 0x63086B).
No set reaches 0x630870: the dead `add esp, 10h` behind the assert, which does not return.
"""


import world

CASE = world.case(0x630810, 284, 'CScreenInventory', 'CScreenInventory::FindFreePersonalSlot')

SETS = {
    'draw-0': {'seed': 3},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 15},
    'draw-4': {'seed': 27},
    'no-game': {'seed': 0, 'set': {'chitin.m_pObjectGame': 0, 'arg0': 1, 'arg1': 3, 'arg2': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
