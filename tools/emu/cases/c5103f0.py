"""0x5103F0 CMessageStoreRemoveItem::Run -- differential emu case.

exe: hosting branch calls GetServerStore(&m_store) on the local game
(chitinb+0x1C54) then RemoveItemExt on the server store; else if the
session-open byte [chitin+0x1032] is set, CStore::InvalidateStore(
&m_store).  Then always: the screen store chain
g_pBaldurChitin->m_pEngineStore (chitinb+0x1C8C) -> m_pStore (+0x4E8) /
m_pBag (+0x4EC) is compared against m_store by its first two dwords
(CStore::m_resRef at offset 0) and on a match RemoveItemExt runs plus
the matching Update* pair.  ours: same shape (src/CMessage.cpp:25138).

Waivers (exe vs ours differences the case absorbs, none behavioural):
1.  g_pChitin (0x8CF6D8) / g_pBaldurChitin (0x8CF6DC) are read inline
    in the exe and through ours' own globals; the exe derives the game
    receiver as [g_pBaldurChitin+0x1C54] inline (planted), ours calls
    CBaldurChitin::GetObjectGame -- an inline_ok stub returning the
    same planted game block, so the GetServerStore receiver compares.
2.  Session bytes: exe reads [chitin+0x1033] (hosting) and
    [chitin+0x1032] (open) inline; ours reads the same bytes through
    CChitin::m_cNetwork + CNetwork::m_bIsHost / m_bConnectionEstablished
    at its own PDB offsets (same seam as c50d6f0/c50fe00).  Both sides
    are seeded with inp['host'] / inp['open'].
3.  UtilAssert is stubbed noreturn on both sides (the pStore null
    assert); no set drives it (GetServerStore returns a store).
4.  CStore::GetItemIndex / RemoveItemExt, CInfGame::GetServerStore,
    CStore::InvalidateStore and the five CScreenStore::Update* methods
    are stubbed on both sides; their receivers and the &m_itemId /
    by-value CResRef args are compared, the store machinery itself is
    not run.
5.  Store resrefs: m_store witness b'STORE01\\0' is planted at each
    side's own CMessageStoreRemoveItem::m_store offset inside the
    tracked this block; the screen stores' m_resRef (exe offset 0,
    ours at its own CStore::m_resRef offset) is planted to match or
    mismatch per set -- an ours-side offset drift would surface as a
    calls/args DIFF, not hide.

Undriven: the pStore==NULL assert path (stubbed away by design);
RemoveItemExt's callee-side effects.
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (docs/evidence/5103F0.md)
EXE_CHITINB_GAME = 0x1C54   # CBaldurChitin m_pObjectGame, read inline
EXE_CHITINB_ENGINE = 0x1C8C  # CBaldurChitin m_pEngineStore (pinned)
EXE_ENGINE_PSTORE = 0x4E8   # CScreenStore m_pStore (pinned)
EXE_ENGINE_PBAG = 0x4EC     # CScreenStore m_pBag (pinned)
EXE_NET = 0x952             # CChitin -> embedded CNetwork
EXE_NET_HOST = 0x6E1        # CNetwork m_bIsHost => chitin+0x1033
EXE_NET_OPEN = 0x6E0        # CNetwork m_bConnectionEstablished => +0x1032
EXE_STORE = 0xC             # m_store
EXE_ITEM = 0x14             # m_itemId
EXE_F1 = 0x1C
EXE_F2 = 0x20
EXE_F3 = 0x24
EXE_STORE_RESREF = 0x0      # CStore::m_resRef (exe offset 0)

STORE_REF = b'STORE01\x00'
OTHER_REF = b'OTHER2\x00'


CASE = {
    'name': 'CMessageStoreRemoveItem::Run',
    'short': 'store remove-item: hosting removes from the server store, '
             'a session-open invalidates it, and the open store/bag '
             'panel stores refresh when they hold this store',
    'exe': 0x5103F0,
    'ours': ('map', 'CMessageStoreRemoveItem::Run'),
    'convention': 'thiscall',
    'this_class': 'CMessageStoreRemoveItem',
    'this_size': 0x28,
    'members': ('m_store', 'm_itemId', 'field_1C', 'field_20',
                'field_24'),
    'field_mapped': True,
    'returns': 'void',
    'extra': {
        'chitin_orig': 0x8CF6D8,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'chitinb_orig': 0x8CF6DC,
        'chitinb_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'gss_orig': 0x5ADF60,
        'gss_ours': ('map', 'CInfGame::GetServerStore'),
        'gii_orig': 0x54C170,
        'gii_ours': ('map', 'CStore::GetItemIndex'),
        'rie_orig': 0x54C1D0,
        'rie_ours': ('map', 'CStore::RemoveItemExt'),
        'inv_orig': 0x54CCB0,
        'inv_ours': ('map', 'CStore::InvalidateStore'),
        'usi_orig': 0x676EF0,
        'usi_ours': ('map', 'CScreenStore::UpdateStoreItems'),
        'usc_orig': 0x677E00,
        'usc_ours': ('map', 'CScreenStore::UpdateStoreCost'),
        'ump_orig': 0x673FE0,
        'ump_ours': ('map', 'CScreenStore::UpdateMainPanel'),
        'ugi_orig': 0x676780,
        'ugi_ours': ('map', 'CScreenStore::UpdateGroupItems'),
        'ugc_orig': 0x677DD0,
        'ugc_ours': ('map', 'CScreenStore::UpdateGroupCost'),
        'assert_orig': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        # exe inlines [g_pBaldurChitin+0x1C54] (waiver 1)
        'og_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(0x2000)   # spans net bytes at +0x1037
    chitinb = blk_alloc(0x2000)  # spans m_pObjectGame / m_pEngineStore
    game = blk_alloc(0x40)       # GetServerStore receiver
    engine = blk_alloc(0x800)    # spans m_pStore/m_pBag at +0x4EC
    pstore = blk_alloc(0x100)    # CStore-shaped, resref at front
    bag = blk_alloc(0x100)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        net = layout.our_offsets(pdb, 'CNetwork')
        host_rel = EXE_NET + net['m_bIsHost'][0]
        open_rel = EXE_NET + net['m_bConnectionEstablished'][0]
        msg = layout.our_offsets(pdb, 'CMessageStoreRemoveItem')
        store_rel = msg['m_store'][0]
        item_rel = msg['m_itemId'][0]
        f1_rel = msg['field_1C'][0]
        f2_rel = msg['field_20'][0]
        f3_rel = msg['field_24'][0]
        eng_rel = layout.our_offsets(
            pdb, 'CBaldurChitin')['m_pEngineStore'][0]
        pstore_rel = layout.our_offsets(pdb, 'CScreenStore')['m_pStore'][0]
        bag_rel = layout.our_offsets(pdb, 'CScreenStore')['m_pBag'][0]
        resref_rel = layout.our_offsets(pdb, 'CStore')['m_resRef'][0]
    else:
        host_rel = EXE_NET + EXE_NET_HOST
        open_rel = EXE_NET + EXE_NET_OPEN
        store_rel = EXE_STORE
        item_rel = EXE_ITEM
        f1_rel = EXE_F1
        f2_rel = EXE_F2
        f3_rel = EXE_F3
        eng_rel = EXE_CHITINB_ENGINE
        pstore_rel = EXE_ENGINE_PSTORE
        bag_rel = EXE_ENGINE_PBAG
        resref_rel = EXE_STORE_RESREF

    game_ptr = game
    m.uc.mem_write(addrs['chitin_' + side], pack('<I', chitin))
    m.uc.mem_write(addrs['chitinb_' + side], pack('<I', chitinb))
    if side == 'orig':
        m.uc.mem_write(chitinb + EXE_CHITINB_GAME, pack('<I', game_ptr))

    # screen-store chain (exe reads it inline, ours via its own offsets)
    m.uc.mem_write(chitinb + eng_rel, pack('<I', engine))
    m.uc.mem_write(engine + pstore_rel,
                   pack('<I', pstore if inp['pstore'] else 0))
    m.uc.mem_write(engine + bag_rel, pack('<I', bag if inp['bag'] else 0))
    m.uc.mem_write(pstore + resref_rel, inp['pstore_ref'])
    m.uc.mem_write(bag + resref_rel, inp['bag_ref'])

    # session gate inputs (waiver 2)
    m.uc.mem_write(chitin + host_rel, bytes([inp['host']]))
    m.uc.mem_write(chitin + open_rel, bytes([inp['open']]))

    # message witnesses
    m.uc.mem_write(this + store_rel, inp['msg_ref'])
    m.uc.mem_write(this + item_rel, b'AROW01\x00')
    m.uc.mem_write(this + f1_rel, pack('<I', 0x11111111))
    m.uc.mem_write(this + f2_rel, pack('<I', 0x22222222))
    m.uc.mem_write(this + f3_rel, pack('<I', 0x33333333))

    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'arg_masks': [None, None, None, None],
                'noreturn': True})
    m.add_stub({'name': 'CInfGame::GetServerStore', 'kind': 'code',
                'addr': addrs['gss_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None],
                'default': {'ret': pstore}})
    m.add_stub({'name': 'CStore::GetItemIndex', 'kind': 'code',
                'addr': addrs['gii_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None],
                'default': {'ret': inp.get('item_idx', 5)}})
    m.add_stub({'name': 'CStore::RemoveItemExt', 'kind': 'code',
                'addr': addrs['rie_' + side], 'conv': 'thiscall',
                'nargs': 6, 'pop': 24,
                'arg_masks': [None] * 6, 'default': {'ret': 0}})
    m.add_stub({'name': 'CStore::InvalidateStore', 'kind': 'code',
                'addr': addrs['inv_' + side], 'conv': 'cdecl',
                # cdecl: caller cleans (exe `add esp,4` at 0x510479)
                'nargs': 1, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': 0}})
    for nm, key in (('CScreenStore::UpdateStoreItems', 'usi'),
                    ('CScreenStore::UpdateStoreCost', 'usc'),
                    ('CScreenStore::UpdateMainPanel', 'ump'),
                    ('CScreenStore::UpdateGroupItems', 'ugi'),
                    ('CScreenStore::UpdateGroupCost', 'ugc')):
        m.add_stub({'name': nm, 'kind': 'code',
                    'addr': addrs[key + '_' + side], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [],
                    'default': {'ret': 0}})
    if side == 'ours':
        # exe inlines the g_pBaldurChitin->m_pObjectGame read (waiver 1)
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['og_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'default': {'ret': game_ptr}, 'inline_ok': True})

    return m


BASE = dict(host=0, open=0, pstore=1, bag=0,
            msg_ref=STORE_REF, pstore_ref=STORE_REF, bag_ref=OTHER_REF)

SETS = {
    # m_pStore holds this store: GetItemIndex + RemoveItemExt + 3 updates
    'store-panel': BASE,
    # server store has no such item: no RemoveItemExt, no updates
    'store-noitem': dict(BASE, item_idx=0x7FFFFFFF),
    # m_pStore holds a different store, no bag: screen part inert
    'store-mismatch': dict(BASE, pstore_ref=OTHER_REF),
    # mismatch falls through to a matching bag: UpdateGroup* trio
    'bag-panel': dict(BASE, pstore_ref=OTHER_REF, bag=1,
                      bag_ref=STORE_REF),
    # hosting branch only (screen mismatched, bag empty)
    'host': dict(BASE, host=1, pstore_ref=OTHER_REF),
    # session-open InvalidateStore only (screen mismatched, bag empty)
    'open': dict(BASE, open=1, pstore_ref=OTHER_REF),
    # no session, no panel stores: calls 0/0
    'idle': dict(BASE, pstore=0, msg_ref=STORE_REF),
    # hosting wins over the open byte (else-if)
    'host-and-open': dict(BASE, host=1, open=1, pstore_ref=OTHER_REF),
}
