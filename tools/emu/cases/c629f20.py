"""0x629F20 CScreenInventory::CheckEnableButtons, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 34 of the 34
basic blocks of the original.
"""
import world

CASE = world.case(0x629F20, 316, 'CScreenInventory', 'CScreenInventory::CheckEnableButtons')

SETS = {
    'draw-0': {'seed': 0, 'fix': {}},
    'draw-1': {'seed': 40, 'fix': {}},
    'draw-2': {'seed': 40, 'set': {'MapButtonIdToItemInfo#0.out1.GetItemType()': 58}, 'fix': {}},
    'draw-3': {'seed': 40, 'set': {'MapButtonIdToItemInfo#0.out1.GetItemType()': 71}, 'fix': {}},
    'draw-4': {'seed': 0, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-5': {'seed': 1, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    # gberry: type 9 AND cResRef == "gberry" -> SetUseButtonMode(2) at 0x629fea.
    'draw-6': {'seed': 40, 'set': {
        'MapButtonIdToItemInfo#0.out1.GetItemType()': 9,
        'MapButtonIdToItemInfo#0.out1.cResRef': b'gberry\x00\x00\x00',
    }, 'fix': {}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
