"""0x5D9970 CScreenCharacter::ResetSpellsPanel, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach 107 of the 133
basic blocks of the original.
No set reaches the assertions at 0x5D99B1, 0x5D9C0B, 0x5D9C67, 0x5D9C85,
0x5D9CA2, 0x5D9CF4, 0x5D9E0D. No set reaches 0x5D9DF5, 0x5D9F5D
(CDimm::ReleaseResObject), 0x5DA046 (CGameSprite::sub_725330), 0x5DA066,
0x5DA06A, 0x5DA073 (CUIControlButton::SetEnabled), 0x5DA089, 0x5DA0C3
(CDimm::ReleaseResObject).
"""
import world

CASE = world.case(0x5D9970, 1964, 'CScreenCharacter', 'CScreenCharacter::ResetSpellsPanel')

SETS = {
    'draw-0': {'seed': 2, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
        'chitin.m_pObjectGame.m_ruleTables.m_tKnownSpellsSorcerer.m_nSizeY': 64,
        'this.m_nSpellLevel': 1,
        'chitin.m_pObjectGame.GetSpellcasterIndex(0xa)': 1,
        'GetSpellsAtLevel#0.ret.m_List.count': 1,
        'chitin.m_pObjectGame.m_spells.m_nCount': 1,
    }},
    'draw-1': {'seed': 0, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
        'this.m_nClass': 2,
        'GetClassLevel#0.ret': 3,
    }},
    'draw-2': {'seed': 10, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
    }},
    'draw-3': {'seed': 2, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
    }},
    'draw-4': {'seed': 24, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
    }},
    'draw-5': {'seed': 1, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
        'this.m_nClass': 2,
    }},
    'draw-6': {'seed': 0, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
    }},
    'draw-7': {'seed': 38, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
    }},
    'draw-8': {'seed': 8, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
