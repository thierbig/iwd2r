"""0x62B0B0 CScreenInventory::CopySpell, in a made-up world (tools/emu/world.py).

7 sets: the 5 found by the search in that module plus two steer sets that
drive the spell-level chain CSpell::Demand (62b33f) -> CSpellResRefList::Find
(62b379) -> CInfGame::GetSpellLevel (62b3a8) -> second Find (62b403); they
reach 55 of the 62 basic blocks of the original.
steer-find walks the whole chain (Find#0 == 1 at 62b37e, GetSpellLevel(0xb)
< 9 at 62b3ad, Find#1 nonzero at 62b408 -> the 62b424 stores); steer-find2
makes that second Find return 0, firing the 0x163f assert at 0x62B40C
(EQUAL(assert)).
Still unreached: 0x62B0E1/0x62B0F6 (asserts near the top), 0x62B2D1 (NULL
message path), 0x62B3CC (dead: level < 9 makes level+1 <= 9 unsigned always
true at 62b3ca), 0x62B3E1/0x62B421 (assert call/tail machinery), 0x62B47D
(needs CSpell field [esp+0x58] zero while [esp+0x5c] nonzero).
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
    # steer the spell-level chain behind the first CSpellResRefList::Find
    # (0x5ca160): it passes only when Find#0 returns 1 (cmp al,1 at 62b37e),
    # then CInfGame::GetSpellLevel(0xb) (0x5cac30) must be < 9 (62b3ad) and
    # level+1 <= 9 unsigned (62b3ca — always true for level<9, so the 0x163a
    # assert at 62b3cc is dead), then the second Find must return nonzero
    # (62b408). steer-find2 makes that second Find return 0 instead, firing
    # the 0x163f assert at 62b40c. ret-pin keys use the callee's SHORT name.
    'steer-find': {'seed': 7, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
        'GetAbilityEffect#0.ret.m_effectID': 147,
        'Find#0.ret': 1,
        'Find#1.ret': 1,
        'GetSpellLevel#0.ret': 0,
    }},
    'steer-find2': {'seed': 7, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
        'GetAbilityEffect#0.ret.m_effectID': 147,
        'Find#0.ret': 1,
        'Find#1.ret': 0,
        'GetSpellLevel#0.ret': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
