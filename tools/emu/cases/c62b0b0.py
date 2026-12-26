"""0x62B0B0 CScreenInventory::CopySpell, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 48 of the 62
basic blocks of the original.
No set reaches the assertions at 0x62B0E1, 0x62B3CC, 0x62B40C. No set reaches
0x62B2D1, 0x62B386 (CInfGame::GetSpellLevel), 0x62B3AD, 0x62B3B6, 0x62B3E4
(CSpellResRefList::Find), 0x62B408, 0x62B424, 0x62B47D
(CDimm::ReleaseResObject).
"""
import world

CASE = world.case(0x62B0B0, 1030, 'CScreenInventory', 'CScreenInventory::CopySpell')

SETS = {
    'draw-0': {'seed': 7, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
        'GetAbilityEffect#0.ret.m_effectID': 147,
    }},
    'draw-1': {'seed': 7, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
    }},
    'draw-2': {'seed': 7, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
        'GetAbilityEffect#0.ret.m_effectID': 147,
        'this.m_nSelectedCharacter': 0,
    }},
    'draw-3': {'seed': 31, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
    }},
    'draw-4': {'seed': 33, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
