"""0x70BEE0 CGameSprite::Marshal, in a made-up world (tools/emu/world.py).

7 sets: 5 found by the search in that module plus 2 steering sets; they
reach 59 of the 68 basic blocks of the original.  The new sets take the
m_currentArea arm (m_pArea NULL with m_id in no character slot --
0x70bfe3/0x70c022) and fire the m_bGlobal assert (0x70bef1, EQUAL
(assert), ObjCreature.cpp:12226).  The 9 blocks still missed are
structural: 0x70bf07 is the add esp after the assert dialog, which never
returns, and the other 8 (0x70c26f 0x70c282 0x70c295 0x70c2a8 0x70c2f8
0x70c30b 0x70c31e 0x70c331) are the release build's dead loop-bound
assert tails (ObjCreature.cpp lines 105/106/108) -- the loop index is
provably below the bound at every check, and ours has no assert there
at all.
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
    # 0x70bfb4 `jne 0x70bfe3` with no slot match, then `je 0x70c022`:
    # m_pArea NULL and m_id in no character slot -> the m_currentArea
    # arm (GetResRef from [esi+0x4c4a], view pos 0/0) instead of the
    # NO_AREA arm every other NULL-area set takes.  All six slots are
    # pinned so the loop cannot fluke a match on stub defaults.
    'area-null-no-slot': {'seed': 21, 'set': {
        'this.m_baseStats.m_name': 4294967295,
        'this.m_bSelected': 0,
        'this.m_bGlobal': 1,
        'this.m_id': 2,
        'this.m_pArea': 0,
        'GetCharacterSlot#0.ret': 1,
        'GetCharacterSlot#1.ret': 3,
        'GetCharacterSlot#2.ret': 4,
        'GetCharacterSlot#3.ret': 5,
        'GetCharacterSlot#4.ret': 6,
        'GetCharacterSlot#5.ret': 7,
    }},
    # 0x70bee6 `jne 0x70bf0a` falls into the assert tail (0x70bef1,
    # dialog 0x780c00, ObjCreature.cpp:12226) when m_bGlobal == 0.
    'assert-not-global': {'seed': 22, 'set': {
        'this.m_baseStats.m_name': 4294967295,
        'this.m_bSelected': 0,
        'this.m_bGlobal': 0,
        'this.m_id': 2,
        'GetCharacterSlot#0.ret': 1,
        'GetCharacterSlot#1.ret': 5,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
