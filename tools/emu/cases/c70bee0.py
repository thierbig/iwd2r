"""0x70BEE0 CGameSprite::Marshal, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 56 of the 68
basic blocks of the original.
"""
import world

CASE = world.case(0x70BEE0, 1291, 'CGameSprite', 'CGameSprite::Marshal', ours=('map', '?Marshal@CGameSprite@@QAEXAAVCSavedGamePartyCreature@@E@Z'), clean=True, plain=True)

SETS = {
    'draw-0': {'seed': 1, 'set': {
        'this.m_baseStats.m_name': 4294967295,
        'this.m_bSelected': 0,
        'this.m_bGlobal': 1,
        'this.m_id': 2,
        'GetCharacterSlot#0.ret': 1,
        'GetCharacterSlot#1.ret': 5,
    }},
    'draw-1': {'seed': 3, 'set': {
        'this.m_baseStats.m_name': 3,
        'this.m_bSelected': 0,
        'this.m_bGlobal': 1,
        'this.m_id': 2,
        'GetCharacterSlot#0.ret': 1,
        'GetCharacterSlot#1.ret': 2,
        'this.m_pArea': 0,
    }},
    'draw-2': {'seed': 0, 'set': {
        'this.m_baseStats.m_name': 3,
        'this.m_bSelected': 1,
        'this.m_bGlobal': 1,
        'this.m_id': 1,
        'GetCharacterSlot#0.ret': 5,
        'GetCharacterSlot#1.ret': 2,
    }},
    'draw-3': {'seed': 5, 'set': {
        'this.m_baseStats.m_name': 4294967295,
        'this.m_bSelected': 1,
        'this.m_bGlobal': 1,
        'this.m_id': 2,
        'GetCharacterSlot#0.ret': 1,
        'GetCharacterSlot#1.ret': 5,
    }},
    'draw-4': {'seed': 13, 'set': {
        'this.m_baseStats.m_name': 4294967295,
        'this.m_bSelected': 0,
        'this.m_bGlobal': 1,
        'this.m_id': 2,
        'GetCharacterSlot#0.ret': 5,
        'GetCharacterSlot#1.ret': 1,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
