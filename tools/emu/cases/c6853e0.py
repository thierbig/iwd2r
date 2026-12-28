"""0x6853E0 CUIControlButtonStoreOpenBag::OnLButtonClick, in a made-up world (tools/emu/world.py).

8 sets; they reach 29 of the 35 basic blocks of the original, all EQUAL
(assert-terminated EQUALs included).  Steered: 0x68540B UTIL_ASSERT(pStore
!= NULL) (exe line 13847, ours 8594) via store-null (chitin.m_pEngineStore
pinned to 0); 0x68542E UTIL_ASSERT(pItem != NULL) (exe line 13851, ours
8600) via item-null (exe loads field_5A4 at [store+0x5a4] and tests it
before OpenBag); 0x68549E (inlined SetTopStoreItem, exe line 3414, ours
2303) and 0x685508 (inlined SetTopGroupItem, exe line 3360, ours 2271)
via store-count-neg / group-count-neg: those asserts only fire on a
NEGATIVE list count (signed `jge` on [esi+0x474]/[esi+0x454]), and a
raw-cell fix pin (chitin.m_pEngineStore.0x474 = 0x80000000 = INT_MIN,
packed by content()'s fix loop after the list pack) plants it; observed
assert ids 0xd56 (exe 3414) / ours __LINE__ 2303, group exe 3360 / ours
2271.  A plain
'.count' pin cannot do this: list_head() packs the count with '<I' and
struct.pack raises for negatives, aborting the whole store plant (both
sides then die reading [esi+0x5a4] at icount=15).
Missed by construction: 0x685420/0x685443/0x6854b3/0x68551d are the
add esp,0x10 tails behind the noreturn UtilAssert 0x780C00 calls;
0x6854D4/0x68553E (the cost-walk bodies, [esi+0x4f0]+=[ecx+0x18]) - the
inlined SelectAll*(FALSE) clear loops (0x68547f, 0x6854ea) zero every
list node's m_bSelected (+0xc) immediately before the cost walks re-test
[ecx+0xc] with no calls in between, so the nonzero branches are dead
(same family as row 0x673D20).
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
    # (exe line 3414, ours 2297) - exe reads the list count at [esi+0x474]
    # with a signed `jge`, so only a NEGATIVE count reaches it.  A '.count'
    # pin cannot go negative: list_head() packs the count with '<I' and
    # struct.pack raises for negatives, which aborts the whole store plant
    # (both sides then die reading [esi+0x5a4] at icount=15).  The raw cell
    # works: content()'s fix loop packs it after the list pack, and
    # 0x80000000 reads as INT_MIN.
    'store-count-neg': {'seed': 0, 'set': {
        'chitin.m_pEngineStore.0x474': 0x80000000,
    }, 'fix': {'chitin.m_pEngineStore.0x474': 'int'}},
    # 0x685508: inlined SetTopGroupItem(0), same shape with the group list
    # count at [esi+0x454] (exe line 3360, ours 2265).
    'group-count-neg': {'seed': 0, 'set': {
        'chitin.m_pEngineStore.0x454': 0x80000000,
    }, 'fix': {'chitin.m_pEngineStore.0x454': 'int'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
