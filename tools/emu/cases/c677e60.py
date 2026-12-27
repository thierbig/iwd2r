"""0x677E60 CScreenStore::IsBuyItemButtonClickable, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 35 of the 39
basic blocks of the original.
The tail past `if (m_pBag != NULL) return TRUE` needs m_pBag 0 AND a
selected store item (nSlots > 0): draw-0/2/3/5/6.  draw-2 pins
GetShare#0.ret 5 (rc != SUCCESS -> UtilAssert 0x13A7 at 0x678007,
line 5031).  pgame-null plants chitin.m_pObjectGame 0 -> UtilAssert
0x139C at 0x677F66 (line 5020).
Unreached: 0x677F6B/0x67800C dead add esp,0x10 tails after the two
noreturn asserts; 0x677F78/0x677F8D assert arm+tail behind
`lea ecx,[edi+0x422C]` -- edi (pGame) is non-NULL there, so the lea
result is never 0.
"""
import world

CASE = world.case(0x677E60, 481, 'CScreenStore', 'CScreenStore::IsBuyItemButtonClickable', ret='truth')

SETS = {
    'draw-0': {'seed': 12, 'set': {'this.m_pBag': 0, 'this.m_lStoreItems.n1.data.m_bSelected': 1}, 'fix': {}},
    'draw-1': {'seed': 0, 'set': {
        'this.m_pBag': None,
        'this.m_lStoreItems.n1.data.m_bSelected': 1,
        'this.m_lStoreItems.count': 2,
        'this.m_pBag.m_header.m_nStoreFlags': 3,
        'this.m_pStore.m_header.m_nStoreFlags': 65535,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*', 'this.m_lStoreItems.n0.data.m_bSelected': 'void*', 'this.m_pStore.m_header.m_nStoreFlags': 'void*'}},
    'draw-2': {'seed': 1, 'set': {
        'this.m_pBag': 0,
        'this.m_lStoreItems.n1.data.m_bSelected': 1,
        'GetShare#0.ret': 5,
    }, 'fix': {}},
    'draw-3': {'seed': 1, 'set': {'this.m_pBag': 0, 'this.m_lStoreItems.n1.data.m_bSelected': 1}, 'fix': {}},
    'draw-4': {'seed': 0, 'set': {
        'this.m_pBag': None,
        'this.m_lStoreItems.n1.data.m_bSelected': 1,
    }, 'fix': {}},
    'draw-5': {'seed': 12, 'set': {
        'this.m_pBag': 0,
        'this.m_lStoreItems.n1.data.m_bSelected': 1,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-6': {'seed': 14, 'set': {
        'this.m_pBag': 0,
        'this.m_lStoreItems.n1.data.m_bSelected': 1,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'pgame-null': {'seed': 12, 'set': {
        'chitin.m_pObjectGame': 0,
        'this.m_pBag': 0,
        'this.m_lStoreItems.n1.data.m_bSelected': 1,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
