"""0x628200 CScreenInventory::SelectItemAbility, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 35 of the 54
basic blocks of the original.
No set reaches the assertions at 0x628279, 0x62835C, 0x628441. No set reaches
0x6282F7, 0x628319 (CGameSprite::sub_726810), 0x628321, 0x6283AA, 0x6283B8,
0x6283CA, 0x628428, 0x62845A (CResRef::operator=), 0x628485
(CResRef::operator=), 0x62849E (CAbilityId::operator=), 0x6284BB, 0x6284D3.
"""
import world

CASE = world.case(0x628200, 827, 'CScreenInventory', 'CScreenInventory::SelectItemAbility')

SETS = {
    'draw-0': {'seed': 5},
    'draw-1': {'seed': 16},
    'draw-2': {'seed': 6},
    'draw-3': {'seed': 8},
    'draw-4': {'seed': 5, 'set': {'GetItemUsages#0.ret.n0.data.m_abilityId.field_18': 3}},
    'draw-5': {'seed': 13},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
