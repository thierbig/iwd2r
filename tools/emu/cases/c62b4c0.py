"""0x62B4C0 CScreenInventory::DrinkPotion, in a made-up world (tools/emu/world.py).

8 sets: 4 found by the search in that module and 4 written by hand. The four
search sets stop at the two GetItemType calls (the planted item is no potion)
and reach 11 of the 38 basic blocks of the original each.

The hand sets walk the potion arm, statement by statement:

* potion-9, potion-71: the item is a potion by the first GetItemType call
  (type 9, the je) and by the second one only (type 71, the je falls through
  and the jne does not). The arm builds CAIObjectType/CAIAction on the stack
  (4 calls of 0x40AE80, then 0x403A40, 0x403B40, 0x40B6E0), asks
  MapButtonIdToInventoryId, allocates the CMessageAddAction (0x62B6BC,
  226 bytes), fills it (0x403A40 + 0x405090) and hands it to
  CMessageHandler::AddMessage(0x4F7500, FALSE). Everything it writes into
  the new object is compared (action id 0x22, both character ids, the
  drinker's instance, m_specificID at +0xC2).
* portrait: GetCharacterId is inlined on both sides (0x62B58B..0x62B5AA):
  the selected portrait is below m_nCharacters, so the id comes from
  m_characterPortraits[n] (0x62B5A0) instead of INVALID_INDEX (0x62B598).
  m_specificID is the pinned answer of MapButtonIdToInventoryId.
* no-game: no game, the assert 4698 on both sides.

Together the sets reach 36 of the 38 basic blocks (potion-9 32, potion-71
34, portrait 31, a search set 11 each). Not tested: 0x62B506, the dead
add esp behind the noreturn assert, and 0x62B709, the NULL that operator
new never returns.
The CString at [esp+0x10] is written by the original only
(0x62B50F empty, 0x62B586 cResItem.CopyToString) and never read: the
original's dead store, ours has no such local.
"""
import world

CASE = world.case(0x62B4C0, 771, 'CScreenInventory', 'CScreenInventory::DrinkPotion')

SETS = {
    'draw-0': {'seed': 73},
    'draw-1': {'seed': 697},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 1},
    'potion-9': {'seed': 0, 'set': {'MapButtonIdToItemInfo#0.out1.GetItemType()': 9}},
    'potion-71': {'seed': 0, 'set': {'MapButtonIdToItemInfo#0.out1.GetItemType()': 71}},
    'portrait': {'seed': 0, 'set': {
        'MapButtonIdToItemInfo#0.out1.GetItemType()': 9,
        'chitin.m_pObjectGame.m_nCharacters': 3,
        'this.m_nSelectedCharacter': 1,
        'chitin.m_pObjectGame.m_characterPortraits[1]': 77,
        'MapButtonIdToInventoryId#0.ret': 1234,
    }},
    'no-game': {'seed': 0, 'set': {'chitin.m_pObjectGame': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
