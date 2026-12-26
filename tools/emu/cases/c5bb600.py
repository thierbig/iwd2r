"""0x5BB600 CInfGame::InventoryInfoPersonal, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 41 of the 42
basic blocks of the original.
"""
import world

CASE = world.case(0x5BB600, 510, 'CInfGame', 'CInfGame::InventoryInfoPersonal', self='chitin.m_pObjectGame', clean=True)

SETS = {
    'draw-0': {'seed': 15, 'set': {'GetShare#0.out2.m_equipment.m_items[45]': 0}},
    'draw-1': {'seed': 9},
    'draw-2': {'seed': 15, 'set': {
        'GetShare#0.out2.m_equipment.m_items[45]': 0,
        'GetShare#0.out2.m_equipment.m_items[46]': 0,
        'arg0': 0,
    }},
    'draw-3': {'seed': 13},
    'draw-4': {'seed': 15, 'set': {
        'GetShare#0.out2.m_equipment.m_items[45]': 0,
        'GetShare#0.out2.m_equipment.m_items[46]': 0,
        'arg0': 0,
        'GetShare#0.out2.m_nWeaponSet': 1,
    }},
    'draw-5': {'seed': 34},
    'draw-6': {'seed': 36},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
