"""0x6853E0 CUIControlButtonStoreOpenBag::OnLButtonClick, in a made-up world (tools/emu/world.py).

7 sets; they reach 27 of the 35 basic blocks of the original, all EQUAL
(assert-terminated EQUALs included).  Steered: 0x68540B UTIL_ASSERT(pStore
!= NULL) (exe line 13847, ours 8594) via store-null (chitin.m_pEngineStore
pinned to 0); 0x68542E UTIL_ASSERT(pItem != NULL) (exe line 13851, ours
8600) via item-null (exe loads field_5A4 at [store+0x5a4] and tests it
before OpenBag).
Missed by construction: 0x685420/0x685443/0x6854b3/0x68551d are the
add esp,0x10 tails behind the noreturn UtilAssert 0x780C00 calls;
0x6854D4/0x68553E (the cost-walk bodies, [esi+0x4f0]+=[ecx+0x18]) - the
inlined SelectAll*(FALSE) clear loops (0x68547f, 0x6854ea) zero every
list node's m_bSelected (+0xc) immediately before the cost walks re-test
[ecx+0xc], so the nonzero branches are dead (same family as row
0x673D20).
Missed emu-model blocked: 0x68549E (SetTopStoreItem, exe line 3414) and
0x685508 (SetTopGroupItem, exe line 3360) test `0 <= n <= GetNum*Items()`
with n=0, i.e. only a NEGATIVE list count can fire them (exe reads the
count fields at [esi+0x474]/[esi+0x454]).  The emu cannot plant that: a
'.count' pin is settle vocabulary (it plants nodes; the count field is
the planted node count and is never negative - pinning it -1 replants
the store and dies reading [esi+0x5a4] at icount=15), and raw-offset
pins (chitin.m_pEngineStore+0x474) are not parsed (silently ignored, set
then completes normally).
"""
import world

CASE = world.case(0x6853E0, 424, 'CUIControlButtonStoreOpenBag', 'CUIControlButtonStoreOpenBag::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    # 0x68540B: UTIL_ASSERT(pStore != NULL) (exe line 13847, ours 8594) -
    # null the chitin+0x1c8c singleton pointer.
    'store-null': {'seed': 0, 'set': {
        'chitin.m_pEngineStore': 0,
    }},
    # 0x68542E: UTIL_ASSERT(pItem != NULL) (exe line 13851, ours 8600) -
    # exe loads [store+0x5a4] (field_5A4) and tests it before OpenBag.
    'item-null': {'seed': 0, 'set': {
        'chitin.m_pEngineStore.field_5A4': 0,
    }},
    # 0x68549E: inlined SetTopStoreItem(0) asserts n <= GetNumStoreItems()
    # (exe line 3414, ours 2297) - exe reads the list count at [esi+0x474] (pin by raw offset -
    # a '.count' pin is settle vocabulary and replants the list).
    'store-count-neg': {'seed': 0, 'set': {
        'chitin.m_pEngineStore+0x474': -1,
    }},
    # 0x685508: inlined SetTopGroupItem(0), same shape with the group list count
    # at [esi+0x454] (exe line 3360, ours 2265).
    'group-count-neg': {'seed': 0, 'set': {
        'chitin.m_pEngineStore+0x454': -1,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
