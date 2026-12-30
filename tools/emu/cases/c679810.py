"""0x679810 CScreenStore::BuyContainerBagItems, in a made-up world (tools/emu/world.py).

18 sets, found by the search in that module plus steered arms; they reach
122 of the 135 basic blocks of the original.  draw-17 turns the group guard
jl at 0x679ec7 (m_nTopGroupItem < 0 skips the group clamp) so the swap-sound
head 0x679f38 counts.  Uncountable/unreachable, proven same on both sides:
0x679e67/0x679ede (the SetTopStore/GroupItem window-save heads -- their
jg/jge pairs at 0x679e5a/0x679e61 and 0x679ed1/0x679ed8 compare the member
against its own saved copy and the stubbed Update* calls never mutate it,
so member == saved and neither jcc can ever turn), 0x679ea0/0x679f17 (the
SetTopStore/GroupItem assert arms need min(max(count-6,0), nTop) negative
or over the count, but the window-save assigns the member the >= 0 guard
already proved non-negative and the min result is always <= count),
0x67985f/0x679b7d/0x679d25/0x679d8e/0x679eb6/0x679f2d (dead add esp,0x10
tails behind the noreturn UtilAssert 0x780c00) and 0x679b0c/0x679bf9/0x679cb5
(the VC6 failed-new null-skip arms).
"""
import world

CASE = world.case(0x679810, 1898, 'CScreenStore', 'CScreenStore::BuyContainerBagItems')

SETS = {
    'draw-0': {'seed': 1, 'set': {
        'this.m_lStoreItems.n0.data.m_nCount': 65535,
        'RemoveItemExt#0.ret': 1,
        'RemoveItemExt#1.ret': 1,
        'FindEmptyItemPersonalInventory#2.ret': 65534,
    }, 'fix': {}},
    'draw-1': {'seed': 12, 'fix': {}},
    'draw-2': {'seed': 3, 'fix': {}},
    'draw-3': {'seed': 5, 'fix': {}},
    'draw-4': {'seed': 0, 'fix': {}},
    'draw-5': {'seed': 12, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-6': {'seed': 50, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    # m_pStore NULL: GetServerStore(m_pStore) receiver is NULL on both sides.
    'draw-7': {'seed': 12, 'set': {'this.m_pStore': None}, 'fix': {}},
    # Selected character + 3 store items + forced message-new failure arm.
    'draw-8': {'seed': 12, 'set': {
        'this.m_nSelectedCharacter': 1,
        'this.m_lStoreItems.count': 3,
        'new#2.0x18': 65534,
    }, 'fix': {}},
    # GetServerStore returning NULL on the second (store) call -> assert
    # pServerStore != NULL (0x679d10, id 0x168e).
    'draw-9': {'seed': 12, 'set': {'GetServerStore#1.ret': 0}, 'fix': {}},
    # GetServerStore returning NULL on the first (bag) call -> assert
    # pServerBag != NULL (0x679b68, id 0x1677).
    'draw-10': {'seed': 12, 'set': {'GetServerStore#0.ret': 0}, 'fix': {}},
    # pGame NULL -> assert pGame != NULL (0x67984a, id 0x1631).
    'draw-11': {'seed': 12, 'set': {'chitin.m_pObjectGame': 0},
                'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    # SetTopStoreItem clamp: count-6 >= 0 (0x679e8c) then falls through into
    # the nTop>=0 reload (0x679e90): window-save keeps nTop=5, min keeps 2.
    'draw-12': {'seed': 12, 'set': {'this.m_nTopStoreItem': 5,
                                    'this.m_lStoreItems.count': 8}, 'fix': {}},
    # nTop < max(count-6,0): the jl at 0x679e80 is taken, so 0x679e90 counts
    # as a TB start (min keeps 0, store-back keeps 0).
    'draw-13': {'seed': 12, 'set': {'this.m_nTopStoreItem': 0,
                                    'this.m_lStoreItems.count': 10}, 'fix': {}},
    # nTopStoreItem < 0: the guard jl at 0x679e50 is taken -> the store clamp
    # is skipped on both sides and the SetTopGroupItem twin counts (0x679ec1).
    'draw-14': {'seed': 12, 'set': {'this.m_nTopStoreItem': -5}, 'fix': {}},
    # Group twin min arm: count-6 >= 0 and nTop >= max(count-6,0) -> 0x679f03.
    'draw-15': {'seed': 12, 'set': {'this.m_nTopGroupItem': 5,
                                    'this.m_lGroupItems.count': 8}, 'fix': {}},
    # Group twin mirror of draw-13: nTop < max(count-6,0) -> jl at 0x679ef7
    # taken, 0x679f07 counts as a TB start.
    'draw-16': {'seed': 12, 'set': {'this.m_nTopGroupItem': 0,
                                    'this.m_lGroupItems.count': 10}, 'fix': {}},
    # nTopGroupItem < 0: the guard jl at 0x679ec7 is taken -> the group clamp
    # is skipped on both sides and the swap-sound head 0x679f38 counts as a
    # TB start (the store clamp above still runs).
    'draw-17': {'seed': 12, 'set': {'this.m_nTopGroupItem': -5}, 'fix': {}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
