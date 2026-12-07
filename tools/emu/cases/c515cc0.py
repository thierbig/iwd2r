"""0x515CC0 CMessageStoreMarkup::Run() -- the store-markup message
handler (scratch listing /tmp/task97-nsb9c/exe-515CC0.txt, all
addresses listing-verified).

Shape (both sides, listing-identical): if hosting [g_pChitin]+net.host
-- GetServerStore(&m_store) (NULL -> UtilAssert then CONTINUES into a
NULL deref, undrivable, not driven here) and copy the three markups
[+0x14]/[+0x18]/[+0x1C] into the server store's header; elif session
open -- CStore::InvalidateStore(&m_store).  Then m_pEngineStore->
m_pStore (NULL -> END): if its resRef equals m_store's, ChangeStore-
Markup(&m_store, mk1, mk2, mk3) + CScreenStore::UpdateStoreCost,
else m_pBag (NULL -> END) and if its resRef equals, ChangeStoreMarkup
+ UpdateGroupCost.  Then m_pEngineWorld->m_characterIndex: == BAD_
INDEX -> END; else retry loop GetShare(idx, THREAD_ASYNCH, &ppObj,
-1) until not SHARED/DENIED; not SUCCESS -> END.  InControl (servprov
== SERV_PROV_NULL or idLocalPlayer == ppObj->m_remotePlayerID) ->
CScreenStore::UpdateMainPanel; ReleaseShare(idx, THREAD_ASYNCH, -1)
fires whenever GetShare returned SUCCESS (falls through UpdateMain-
Panel).  Tail: hosting -> ReleaseServerStore(&m_store).  Void return,
no eax discipline either side.

Waivers (documented, not stepped around): (1) The three CInfGame
receivers (GetServerStore/ChangeStoreMarkup/ReleaseServerStore) are
arg-masked to 0 on BOTH sides: ours' CInfGame::m_cObjectArray offset
differs from the exe's 0x372C, so ours' m_pObjectGame plant is
game+pad while the exe's is game -- the receivers are structurally
unmatchable; the ARRAY receivers (GetShare/ReleaseShare) stay
UNMASKED and are only equal while ours' live m_cObjectArray offset
keeps the pad math exact, so a layout change lands as a loud DIFF.
(2) ours' session getters / InControl / CInfGame::GetObjectGame /
CGameObjectArray::GetObjectArray / CResRef::operator== are real
out-of-line calls (the exe inlined the same logic): they emit no stub
events on either side and are read-only, so the branch payload is
which stubs fire -- the c4282c0 invisibility class.  (3) The status
constants are planted at their REAL values both sides (exe bytes
0x85186C..0x851877 read 0,1,2,3,4,5,6,0,1,2 -- THREAD_ASYNCH is 0,
byte-identical to ours' source and built binary; an earlier "exe=4"
note was a transcription error).  The sprite's m_remotePlayerID is
planted at BOTH the exe offset 0x62 and ours' live offset (disjoint,
same blob).  Undriven arms: the exe NULL-server-store UtilAssert arm
(NULL-deref continues) and unbounded GetShare retry (bounded here via
'rets').

Fixture: deterministic blobs (this/message, chitin, game, CScreenStore,
CScreenWorld, server CStore, m_pStore/m_pBag pointees, sprite); the
server store blob is registered scratch so the hosting-arm markup
writes are compared.  Exe-side offsets are frozen listing literals;
ours-side offsets resolve live from the PDB (never hard-coded).
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (scratch exe-515CC0.txt)
EXE_MSG_STORE = 0xC
EXE_MSG_MK = (0x14, 0x18, 0x1C)
EXE_NET_HOST = 0x1033
EXE_NET_OPEN = 0x1032
EXE_NET_PROV = 0x96E
EXE_NET_IDLP = 0x104C
EXE_CHITIN_GAME = 0x1C54
EXE_CHITIN_WORLD = 0x1C88
EXE_CHITIN_STORE = 0x1C8C
EXE_SSTORE_PSTORE = 0x4E8
EXE_SSTORE_PBAG = 0x4EC
EXE_WORLD_CHARIDX = 0xEE0
EXE_ARRAY_OFF = 0x372C
EXE_SPRITE_RPID = 0x62

CASE = {
    'name': 'CMessageStoreMarkup::Run',
    'short': 'CMessageStoreMarkup::Run',
    'exe': 0x515CC0,
    'ours': ('map', '?Run@CMessageStoreMarkup@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CMessageStoreMarkup',
    'this_size': 0x20,
    'members': (),
    'field_mapped': False,
    'extra': {
        'gss_orig': 0x5ADF60,
        'gss_ours': ('map', '?GetServerStore@CInfGame@@QAEPAVCStore@@ABVCResRef@@@Z'),
        'csm_orig': 0x5C9C90,
        'csm_ours': ('map', '?ChangeStoreMarkup@CInfGame@@QAEHABVCResRef@@HHH@Z'),
        'rss_orig': 0x5ADE90,
        'rss_ours': ('map', '?ReleaseServerStore@CInfGame@@QAEXABVCResRef@@@Z'),
        'inv_orig': 0x54CCB0,
        'inv_ours': ('map', '?InvalidateStore@CStore@@SAXABVCResRef@@@Z'),
        'usc_orig': 0x677E00,
        'usc_ours': ('map', '?UpdateStoreCost@CScreenStore@@QAEXXZ'),
        'ugc_orig': 0x677DD0,
        'ugc_ours': ('map', '?UpdateGroupCost@CScreenStore@@QAEXXZ'),
        'ump_orig': 0x673FE0,
        'ump_ours': ('map', '?UpdateMainPanel@CScreenStore@@QAEXXZ'),
        'gs_orig': 0x599A50,
        'gs_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rs_orig': 0x599E70,
        'rs_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gchitinb_orig': 0x8CF6DC,
        'gchitinb_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'suc_orig': 0x85186C,
        'suc_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'shr_orig': 0x851870,
        'shr_ours': ('map', '?SHARED@CGameObjectArray@@2EB'),
        'den_orig': 0x851871,
        'den_ours': ('map', '?DENIED@CGameObjectArray@@2EB'),
        'bi_orig': 0x85186F,
        'bi_ours': ('map', '?BAD_INDEX@CGameObjectArray@@2EB'),
        'ta_orig': 0x851873,
        'ta_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    # deterministic blobs, identical addresses both sides
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(0x2000)
    game = blk_alloc(0x10)
    engine = blk_alloc(0x500)   # CScreenStore
    world = blk_alloc(0x1000)   # CScreenWorld
    sstore = blk_alloc(0x140)   # server CStore
    store = blk_alloc(0x130)    # m_pStore pointee
    bag = blk_alloc(0x130)      # m_pBag pointee
    sprite = blk_alloc(0x80)    # GetShare result
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('sstore', sstore, 0x140, 'ref')])

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        msg = layout.our_offsets(pdb, 'CMessageStoreMarkup')
        scr = layout.our_offsets(pdb, 'CScreenStore')
        eng = layout.our_offsets(pdb, 'CBaldurChitin')
        game_pad = EXE_ARRAY_OFF - layout.our_offsets(pdb, 'CInfGame')['m_cObjectArray'][0]
        host = layout.nested_offset(pdb, 'CChitin', ('cNetwork', 'm_bIsHost'))
        opn = layout.nested_offset(pdb, 'CChitin', ('cNetwork', 'm_bConnectionEstablished'))
        prov = layout.nested_offset(pdb, 'CChitin', ('cNetwork', 'm_nServiceProvider'))
        idlp = layout.nested_offset(pdb, 'CChitin', ('cNetwork', 'm_idLocalPlayer'))
        ch_game = eng['m_pObjectGame'][0]
        ch_world = eng['m_pEngineWorld'][0]
        ch_store = eng['m_pEngineStore'][0]
        pstore = scr['m_pStore'][0]
        pbag = scr['m_pBag'][0]
        charidx = layout.nested_offset(pdb, 'CScreenWorld',
                                       ('m_internalLoadedDialog', 'm_characterIndex'))
        rpid = layout.our_offsets(pdb, 'CGameObject')['m_remotePlayerID'][0]
        msg_store = msg['m_store'][0]
        mk = (msg['m_nBuyMarkUp'][0], msg['m_nSellMarkDown'][0],
              msg['m_nAdditionalMarkDown'][0])
    else:
        game_pad = 0
        host, opn = EXE_NET_HOST, EXE_NET_OPEN
        prov, idlp = EXE_NET_PROV, EXE_NET_IDLP
        ch_game, ch_world, ch_store = EXE_CHITIN_GAME, EXE_CHITIN_WORLD, EXE_CHITIN_STORE
        pstore, pbag = EXE_SSTORE_PSTORE, EXE_SSTORE_PBAG
        charidx = EXE_WORLD_CHARIDX
        rpid = EXE_SPRITE_RPID
        msg_store = EXE_MSG_STORE
        mk = EXE_MSG_MK

    # the exe's two chitin globals alias one object; ours' do too
    m.uc.mem_write(addrs['gchitin_' + side], pack('<I', chitin))
    m.uc.mem_write(addrs['gchitinb_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + host, bytes([1 if inp['hosting'] else 0]))
    m.uc.mem_write(chitin + opn, bytes([1 if inp['open'] else 0]))
    m.uc.mem_write(chitin + prov, pack('<I', inp['prov']))
    m.uc.mem_write(chitin + idlp, pack('<I', inp['idlp']))
    # ours' game pointer carries the pad so the object-array receivers
    # (game + 0x372C) land at the exe's absolute address
    m.uc.mem_write(chitin + ch_game, pack('<I', game + game_pad))
    m.uc.mem_write(chitin + ch_world, pack('<I', world))
    m.uc.mem_write(chitin + ch_store, pack('<I', engine))

    m.uc.mem_write(this + msg_store, inp['msg_res'])
    for off, val in zip(mk, (10, 20, 30)):
        m.uc.mem_write(this + off, pack('<i', val))

    if inp.get('store_null'):
        m.uc.mem_write(engine + pstore, pack('<I', 0))
    else:
        m.uc.mem_write(engine + pstore, pack('<I', store))
        m.uc.mem_write(store, inp['store_res'])
    if inp.get('bag_null'):
        m.uc.mem_write(engine + pbag, pack('<I', 0))
    else:
        m.uc.mem_write(engine + pbag, pack('<I', bag))
        m.uc.mem_write(bag, inp['bag_res'])

    m.uc.mem_write(world + charidx, pack('<i', inp['charidx']))
    # remote player id at BOTH offsets (disjoint, same blob)
    m.uc.mem_write(sprite + EXE_SPRITE_RPID, pack('<I', inp['match_id']))
    m.uc.mem_write(sprite + rpid, pack('<I', inp['match_id']))

    # status constants at their real values both sides (see docstring (3))
    for nm, val in (('suc', 0), ('shr', 4), ('den', 5), ('bi', 3), ('ta', 0)):
        m.uc.mem_write(addrs[nm + '_' + side], bytes([val]))

    # nine callee stubs, identical names both sides; CInfGame receivers
    # masked 0 (docstring (1)), array receivers recorded in full
    m.add_stub({'name': 'CInfGame::GetServerStore', 'kind': 'code',
                'addr': addrs['gss_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                'default': {'ret': sstore}})
    m.add_stub({'name': 'CInfGame::ChangeStoreMarkup', 'kind': 'code',
                'addr': addrs['csm_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [0, None, None, None, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CInfGame::ReleaseServerStore', 'kind': 'code',
                'addr': addrs['rss_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                'default': {}})
    m.add_stub({'name': 'CStore::InvalidateStore', 'kind': 'code',
                'addr': addrs['inv_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'default': {}})
    m.add_stub({'name': 'CScreenStore::UpdateStoreCost', 'kind': 'code',
                'addr': addrs['usc_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {}})
    m.add_stub({'name': 'CScreenStore::UpdateGroupCost', 'kind': 'code',
                'addr': addrs['ugc_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {}})
    m.add_stub({'name': 'CScreenStore::UpdateMainPanel', 'kind': 'code',
                'addr': addrs['ump_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {}})
    gs = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': addrs['gs_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          'arg_masks': [None, None, 0xFF, 0, None],
          'default': {'writes': [(2, [sprite])], 'ret': 0}}
    if inp['share'] == 'retry':
        gs['rets'] = [4, 5]   # SHARED, DENIED once, then default SUCCESS
    elif inp['share'] == 'fail':
        gs['default'] = {'ret': 2}   # DELETED: no object written
    m.add_stub(gs)
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['rs_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, 0xFF, None],
                'default': {'ret': 0}})
    return m


W = dict(hosting=1, open=1, prov=0, idlp=7, match_id=7, charidx=2,
         msg_res=b'STORE001', store_res=b'STORE001', bag_res=b'STORE001',
         share='hit', store_null=0, bag_null=0)

SETS = {
    # hosting: GetServerStore + markup copies, main store matches ->
    # ChangeStoreMarkup + UpdateStoreCost + full share tail
    'host-main': dict(W),
    # UpdateMainPanel via the id path (servprov non-NULL, ids equal)
    'host-main-idmatch': dict(W, prov=5),
    # ids differ and servprov non-NULL: no UpdateMainPanel,
    # ReleaseShare still fires
    'host-main-idmiss': dict(W, prov=5, idlp=8),
    # main store resref differs, bag matches -> UpdateGroupCost arm
    'host-bag': dict(W, store_res=b'BAG00001'),
    # neither store matches: GetServerStore, then straight to the tail
    'host-neither': dict(W, store_res=b'BAG00001', bag_res=b'BAG00002'),
    # characterIndex == BAD_INDEX: END right after UpdateStoreCost
    'host-badindex': dict(W, charidx=3),
    # GetShare returns SHARED then DENIED then SUCCESS: three calls
    'host-retry': dict(W, share='retry'),
    # GetShare returns DELETED: no UpdateMainPanel, NO ReleaseShare
    'host-sharefail': dict(W, share='fail'),
    # not hosting but session open: InvalidateStore, main block,
    # no GetServerStore / ReleaseServerStore
    'open-invalidate': dict(W, hosting=0),
    # neither flag: straight to the main block
    'no-flags': dict(W, hosting=0, open=0),
    # m_pStore NULL: END before any compare (bag never checked)
    'store-null': dict(W, store_null=1),
    # store mismatch and m_pBag NULL: END in the bag arm
    'bag-null': dict(W, store_res=b'BAG00001', bag_null=1),
}
