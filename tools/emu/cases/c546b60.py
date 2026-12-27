"""0x546B60 CRuleTables::sub_546B60, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach 117 of the 124
basic blocks of the original. 0x546B84 dead behind the noreturn assert 0x780C00; 0x546FBE is the exe's own unchecked ability read (crash, no contract)
"""
import world

CASE = world.case(0x546B60, 1203, 'CRuleTables', 'CRuleTables::sub_546B60')

SETS = {
    'draw-0': {'seed': 22, 'fix': {}},
    'draw-1': {'seed': 26, 'fix': {}},
    'draw-2': {'seed': 16, 'fix': {}},
    'draw-3': {'seed': 9, 'set': {
        'CGameSprite->GetAIType#0.ret.m_nClassMask': 32,
        'arg0.m_equipment.m_selectedWeapon': 10,
        'arg0.m_equipment.m_items[1]': 0,
    }, 'fix': {}},
    'draw-4': {'seed': 9, 'set': {
        'this.m_tBAATFGT.m_nSizeX': 64,
        'GetClassLevel#2.ret': 2,
        'CGameSprite->GetAIType#0.ret.m_nClassMask': 127,
    }, 'fix': {}},
    'draw-5': {'seed': 12, 'fix': {}},
    'draw-6': {'seed': 9, 'set': {'arg0': 0}, 'fix': {}},
    'draw-7': {'seed': 16, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-8': {'seed': 22, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
