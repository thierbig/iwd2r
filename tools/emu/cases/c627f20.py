"""0x627F20 CScreenInventory::ResetAbilitiesPanel, in a made-up world (tools/emu/world.py).

10 sets; they reach 42 of the 44 basic blocks of the original (was 40).
The gains:
- draw-6 pins GetDeny#0.ret=5 / #1.ret=0 so the SHARED/DENIED retry loop
  head 0x627FB7 fires (second GetDeny call on both sides) - EQUAL.
- draw-0/3/4/5 use weapon button ids (101..108) so the GetAbility type-4
  arm 0x62807C runs (abilityNum=-1) - EQUAL.
- list-3-nodes, deny-3-rounds, quick-item-real-tooltip (hand-written): the
  rounds after the first.  m_pAbilities is planted as a list of three
  nodes: the delete loop 0x62810D runs three rounds (n0, n1, n2 data, in
  that order) before RemoveAll 0x628125.  The GetDeny loop runs three
  rounds (SHARED 4, DENIED 5, SUCCESS 0; same nCharacterId each round).
  In the quick-item arm CheckToolTipItem 0x71B3B0 runs for real
  (CASE['real']): m_quickItems[2].m_abilityId.m_itemNum names equipment
  slot 7, whose item answers GetGenericName twice, and both answers land
  in m_name (+0x38A8) and m_abilityId.field_10 (+0x38CA).

Not reachable:
- 0x6280AC: the exe's switch byte table at 0x62818C routes only val
  5/6/7 to the quick-item handler 0x628088, whose assert guard
  `cmp bl,3` tests bl=val-5 and so always passes.
- 0x6280C2: `add esp,0x10` right after `call 0x780C00` (UtilAssert) -
  dead tail, the assert stub ends the set.
"""
import world

CASE = world.case(0x627F20, 607, 'CScreenInventory', 'CScreenInventory::ResetAbilitiesPanel')
CASE['real'] = ('CGameSprite::CheckToolTipItem',)

SETS = {
    'draw-0': {'seed': 6, 'set': {'this.m_nRequesterButtonId': 103}, 'fix': {}},
    'draw-1': {'seed': 1, 'set': {'this.m_pAbilities': 0, 'this.m_nRequesterButtonId': 6}, 'fix': {}},
    'draw-2': {'seed': 5, 'set': {'this.m_nRequesterButtonId': 9}, 'fix': {}},
    'draw-3': {'seed': 572, 'set': {'this.m_nRequesterButtonId': 104}, 'fix': {}},
    'draw-4': {'seed': 23, 'set': {
        'this.m_nRequesterButtonId': 104,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*', 'GetDeny#0.out2.m_shapeshifts.field_18': 'void*'}},
    'draw-6': {'seed': 7, 'set': {
        'this.m_nRequesterButtonId': 8, 'GetDeny#0.ret': 5, 'GetDeny#1.ret': 0,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-5': {'seed': 4, 'set': {
        'this.m_nRequesterButtonId': 103,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*', 'GetDeny#0.out2.m_shapeshifts.field_18': 'void*', 'GetDeny#0.out2.m_nWeaponSet': 'void*'}},
    'list-3-nodes': {'seed': 5, 'set': {'this.m_nRequesterButtonId': 9, 'this.m_pAbilities.count': 3},
                     'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'deny-3-rounds': {'seed': 7, 'set': {'this.m_nRequesterButtonId': 8, 'GetDeny#0.ret': 4, 'GetDeny#1.ret': 5,
                                         'GetDeny#2.ret': 0}, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'quick-item-real-tooltip': {'seed': 1, 'set': {'this.m_nRequesterButtonId': 7, 'this.m_pAbilities.count': 2},
                                'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
