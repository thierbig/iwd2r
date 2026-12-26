"""0x50FF30 CMessageStoreAddItem::Run(), emulated against our port of the
same method (src/CMessage.cpp CMessageStoreAddItem::Run).

Shape (exe 0x50FF30..0x5102A2, docs/evidence/50FF30.md decompile + scratch
50ff30.txt annotate; ours ?Run@CMessageStoreAddItem@@UAEXXZ): the
store-add-item message.  HOST gate: [chitin+0x1033] byte (0x50ff54) ->
CInfGame::GetServerStore(&m_store) on the game (0x50ff6e, arg esi+0xc),
UtilAssert 0x780C00 with "pStore != NULL" / line 0x65ff when NULL
(0x50ff89, falls through in the listing but ours asserts -- noreturn both
sides), then CItem::CItem(&m_item) into a stack local (0x50ff99),
CStore::AddItemExt(local, 1) on the server store (0x50ffb2), ~CItem
(0x50ffc6).  else [chitin+0x1032] -> CStore::InvalidateStore(&m_store)
(0x50ffdb, cdecl pop 4).  Panel arms both flow from either gate arm:
m_pStore = [baldur+0x1C8C]+0x4E8 (0x50ffe8..f4); NULL -> exit 0x51028b.
Resref compare is the first 8 bytes: [pStore]/[pStore+4] vs
[this+0xC]/[this+0x10] (0x50fffc..0x51000d).  Match -> CItem local,
AddItemExt(m_pStore), CScreenStore::UpdateStoreItems 0x676EF0 /
UpdateStoreCost 0x677E00 (engine-store receivers, 0x510057/0x510067),
then the share tail: dlg = [baldur+0x1C88]+0xEE0
(m_internalLoadedDialog.m_characterIndex, 0x510078); == byte static
[0x85186F] (ours CGameObjectArray::BAD_INDEX == 3,
CGameObjectArray.cpp:20) -> skip to the dtor tail (0x510123 -> 0x510286).
Else GetShare(id, THREAD_ASYNCH, &out, -1) on game+0x372C (0x5100b0,
retry while SHARED [0x851870] / DENIED [0x851871], SUCCESS [0x85186C]),
then the InControl inline: [chitin+0x96E] == 0 (provider dword,
0x952+0x1C) OR [chitin+0x104C] == [obj+0x62] (local player id vs
CGameObject m_remotePlayerID, 0x5100cd..0x5100ee) -> CScreenStore::
UpdateMainPanel 0x673FE0 on the ENGINE store (0x5100f6, receiver
[baldur+0x1C8C], not the store itself), then ReleaseShare(id, ta, -1)
(0x51011e) and ~CItem.  Mismatch -> m_pBag = [baldur+0x1C8C]+0x4EC
(0x510137) with the same 8-byte compare (bag mismatch -> exit
0x51014c/0x510158), UpdateGroupItems 0x676780 / UpdateGroupCost
0x677DD0 (engine-store receivers 0x5101a7/0x5101b8), the identical share
tail, and ~CItem at the common tail 0x510286.

Waivers, listing-verified (scratch 50ff30.txt + docs/evidence/50FF30.md):
1.  Session accessors: the exe inlines [chitin+0x1033] host and
    [chitin+0x1032] conn byte reads; ours calls CNetwork::GetSession
    Hosting/Open -- ours-only inline_ok stubs returning the set's bytes.
2.  InControl: the exe inlines provider==0 || local-id==obj
    m_remotePlayerID (0x5100cd..0x5100ee); ours calls
    CGameObject::InControl -- ours-only inline_ok stub returning the
    same computed predicate (CGameObject.cpp:652).
3.  Game/array receivers: the exe reads [baldur+0x1C54] and adds 0x372C
    inline (0x5100a8/0x510118/0x5101fb/0x51026f) and for GetServerStore
    (0x50ff64); ours calls CBaldurChitin::GetObjectGame +
    CInfGame::GetObjectArray -- ours-only inline_ok stubs; ours' game
    pointer carries game_pad = 0x372C - m_cObjectArray so the share
    stubs' receivers compare EQUAL, while the GetServerStore ECX is
    masked (exe game+0 vs ours game+pad).
4.  Bart-owned callee logic (CItem/CStore/CScreenStore): CItem::CItem,
    ~CItem, CStore::AddItemExt, CStore::InvalidateStore,
    CInfGame::GetServerStore and the five CScreenStore updaters are
    compared stubs on BOTH sides -- the row's semantics are the call
    pattern (which arm constructs the local from &m_item, which
    receiver each updater fires on), not the callee bodies.  The
    &m_item / &m_store slot args are masked (exe frozen 0xC/0x14 vs
    ours PDB offsets); receivers and flags compare.
5.  Statics: the retry loop reloads SUCCESS/SHARED/DENIED/
    THREAD_ASYNCH every pass (exe frozen 0x85186C/70/71/73) and the
    share gate compares the BAD_INDEX byte static 0x85186F; ours the
    named statics -- seeded identically (0/4/5/0 and 3).
6.  SEH frame: the exe's fs:[0] scope push and [esp+0x1F8]/[esp+0x200]
    state stores live in dropped regions; ours' Run carries no SEH.

Undriven: the host arm with the panel OPEN at once (host=1 plus a
matching m_pStore exercises both AddItemExt receivers in one run -- kept
apart here to pin each arm's seam set separately); GetShare returning a
non-retry non-SUCCESS status (3, the byte-static value, shares the
jne-0x510123 exit with the dlg==BAD_INDEX skip already driven).

NOTE: CScreenStore m_pStore/m_pBag, CStore m_resRef and CScreenWorld
m_internalLoadedDialog carry frozen exe offsets in OUR headers
(static_asserts) -- ours' seeds still read them through layout so the
case stays literal-free on the ours side.
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (scratch 50ff30.txt)
EXE_CHITIN_GAME = 0x1C54   # CBaldurChitin m_pObjectGame
EXE_ENGWORLD = 0x1C88      # CBaldurChitin m_pEngineWorld
EXE_ENGSTORE = 0x1C8C      # CBaldurChitin m_pEngineStore
EXE_STORE_PTR = 0x4E8      # CScreenStore m_pStore
EXE_BAG_PTR = 0x4EC        # CScreenStore m_pBag
EXE_DLG_IDX = 0xEE0        # CScreenWorld m_internalLoadedDialog + 0x30
EXE_NET = 0x952            # CChitin -> embedded CNetwork
EXE_NET_CONN = 0x6E0       # CNetwork conn byte (chitin+0x1032)
EXE_NET_HOST = 0x6E1       # CNetwork host byte (chitin+0x1033)
EXE_NET_PROV = 0x1C        # CNetwork provider dword (chitin+0x96E)
EXE_NET_LID = 0x6FA        # CNetwork local player id (chitin+0x104C)
EXE_THIS_STORE = 0xC       # CMessageStoreAddItem m_store
EXE_ARRAY = 0x372C         # CInfGame m_cObjectArray (receiver arithmetic)
EXE_OBJ_RID = 0x62         # CGameObject m_remotePlayerID
EXE_SUC = 0x85186C
EXE_SHR = 0x851870
EXE_DEN = 0x851871
EXE_TA = 0x851873
EXE_BAD = 0x85186F         # CGameObjectArray::BAD_INDEX byte

STORE_BYTES = b'STORE001'

CASE = {
    'name': 'CMessageStoreAddItem::Run',
    'short': 'store-add message: host -> server store AddItemExt; client '
             '-> InvalidateStore; then the open store/bag panel arm with '
             'the 8-byte resref compare, GetShare retry loop, InControl '
             'gated UpdateMainPanel and ReleaseShare',
    'exe': 0x50FF30,
    'ours': ('map', '?Run@CMessageStoreAddItem@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CMessageStoreAddItem',
    'this_size': 0x114,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'gs_orig': 0x599A50,
        'gs_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rs_orig': 0x599E70,
        'rs_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'ss_orig': 0x5ADF60,
        'ss_ours': ('map', '?GetServerStore@CInfGame@@QAEPAVCStore@@ABVCResRef@@@Z'),
        'ua_orig': 0x780C00,
        'ua_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'ic_orig': 0x4E7B60,
        'ic_ours': ('map', '??0CItem@@QAE@ABVCCreatureFileItem@@@Z'),
        'dc_orig': 0x4E8180,
        'dc_ours': ('map', '??1CItem@@UAE@XZ'),
        'ai_orig': 0x54C5B0,
        'ai_ours': ('map', '?AddItemExt@CStore@@QAEHAAVCItem@@I@Z'),
        'iv_orig': 0x54CCB0,
        'iv_ours': ('map', '?InvalidateStore@CStore@@SAXABVCResRef@@@Z'),
        'usi_orig': 0x676EF0,
        'usi_ours': ('map', '?UpdateStoreItems@CScreenStore@@QAEXXZ'),
        'usc_orig': 0x677E00,
        'usc_ours': ('map', '?UpdateStoreCost@CScreenStore@@QAEXXZ'),
        'ugi_orig': 0x676780,
        'ugi_ours': ('map', '?UpdateGroupItems@CScreenStore@@QAEXXZ'),
        'ugc_orig': 0x677DD0,
        'ugc_ours': ('map', '?UpdateGroupCost@CScreenStore@@QAEXXZ'),
        'ump_orig': 0x673FE0,
        'ump_ours': ('map', '?UpdateMainPanel@CScreenStore@@QAEXXZ'),
        'chitin_orig': 0x8CF6D8,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'chitinb_orig': 0x8CF6DC,
        'chitinb_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'suc_orig': EXE_SUC,
        'suc_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'shr_orig': EXE_SHR,
        'shr_ours': ('map', '?SHARED@CGameObjectArray@@2EB'),
        'den_orig': EXE_DEN,
        'den_ours': ('map', '?DENIED@CGameObjectArray@@2EB'),
        'ta_orig': EXE_TA,
        'ta_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
        'bad_orig': EXE_BAD,
        'bad_ours': ('map', '?BAD_INDEX@CGameObjectArray@@2EB'),
        # ours-only inline_ok seams (exe inlines all of these, waivers 1-3)
        'og_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'oa_ours': ('map', '?GetObjectArray@CInfGame@@QAEPAVCGameObjectArray@@XZ'),
        'gso_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
        'gsh_ours': ('map', '?GetSessionHosting@CNetwork@@QAEEXZ'),
        'it_ours': ('map', '?InControl@CGameObject@@QAEEXZ'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    # g_pChitin and g_pBaldurChitin are the same singleton (CBaldurChitin
    # derives CChitin): one block spans the net bytes 0x1032..0x104C and
    # the baldur engine fields 0x1C54..0x1C8C without colliding
    chitin = blk_alloc(0x2000)
    baldur = chitin
    estore = blk_alloc(0x800)    # CScreenStore: spans m_pBag 0x4EC
    pstore = blk_alloc(0x100)    # CStore: m_resRef at 0
    pbag = blk_alloc(0x100)
    eworld = blk_alloc(0x1000)   # CScreenWorld: spans dlg idx 0xEE0
    # game is never dereferenced -- every callee off it is stubbed; it
    # only feeds receiver arithmetic game+0x372C compared by stubs
    game = blk_alloc(0x200)
    obj = blk_alloc(0x100)       # delivered object: m_remotePlayerID
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        bc = layout.our_offsets(pdb, 'CBaldurChitin')
        engstore_rel = bc['m_pEngineStore'][0]
        engworld_rel = bc['m_pEngineWorld'][0]
        ss = layout.our_offsets(pdb, 'CScreenStore')
        storeptr_rel = ss['m_pStore'][0]
        bagptr_rel = ss['m_pBag'][0]
        sw = layout.our_offsets(pdb, 'CScreenWorld')
        dlg_rel = sw['m_internalLoadedDialog'][0] + layout.our_offsets(
            pdb, 'CGameDialogSprite')['m_characterIndex'][0]
        go = layout.our_offsets(pdb, 'CGameObject')
        rid_rel = go['m_remotePlayerID'][0]
        ig = layout.our_offsets(pdb, 'CInfGame')
        array_rel = ig['m_cObjectArray'][0]
        game_pad = EXE_ARRAY - array_rel
        ms = layout.our_offsets(pdb, 'CMessageStoreAddItem')
        store_rel = ms['m_store'][0]
        conn_rel = host_rel = prov_rel = lid_rel = None
    else:
        engstore_rel = EXE_ENGSTORE
        engworld_rel = EXE_ENGWORLD
        storeptr_rel = EXE_STORE_PTR
        bagptr_rel = EXE_BAG_PTR
        dlg_rel = EXE_DLG_IDX
        rid_rel = EXE_OBJ_RID
        game_pad = 0
        store_rel = EXE_THIS_STORE
        conn_rel = EXE_NET + EXE_NET_CONN
        host_rel = EXE_NET + EXE_NET_HOST
        prov_rel = EXE_NET + EXE_NET_PROV
        lid_rel = EXE_NET + EXE_NET_LID

    # ours' game pointer carries the pad so the stubbed GetObjectArray
    # return lands on the exe's inlined game+0x372C receiver (waiver 3)
    game_ptr = game + game_pad
    m.uc.mem_write(addrs['chitin_' + side], pack('<I', chitin))
    m.uc.mem_write(addrs['chitinb_' + side], pack('<I', baldur))
    if side == 'orig':
        m.uc.mem_write(baldur + EXE_CHITIN_GAME, pack('<I', game))
        # session byte gates the exe reads inline (waiver 1)
        m.uc.mem_write(chitin + conn_rel, bytes([inp['conn']]))
        m.uc.mem_write(chitin + host_rel, bytes([inp['host']]))
        m.uc.mem_write(chitin + prov_rel, pack('<I', inp['prov']))
        m.uc.mem_write(chitin + lid_rel, pack('<I', inp['lid']))

    m.uc.mem_write(baldur + engstore_rel, pack('<I', estore))
    m.uc.mem_write(baldur + engworld_rel, pack('<I', eworld))

    # panel pointers: 'none' -> NULL, 'match' -> store whose resref
    # equals m_store, 'mismatch' -> first resref byte flipped
    store_ref = bytearray(STORE_BYTES)
    for slot, ptr, flag in ((storeptr_rel, pstore, inp['ms']),
                            (bagptr_rel, pbag, inp['bag'])):
        ref = bytearray(STORE_BYTES)
        if flag == 'mismatch':
            ref[0] ^= 0x20
        m.uc.mem_write(estore + slot, pack('<I', ptr if flag != 'none' else 0))
        if flag != 'none':
            m.uc.mem_write(ptr, bytes(ref))
    m.uc.mem_write(this + store_rel, bytes(store_ref))

    m.uc.mem_write(eworld + dlg_rel, pack('<I', inp['dlg']))
    m.uc.mem_write(obj + rid_rel, pack('<I', inp['rid']))

    # status byte constants the retry loop reloads every pass + the
    # BAD_INDEX share-gate byte (waiver 5)
    for nm, val in (('suc', 0), ('shr', 4), ('den', 5), ('ta', 0),
                    ('bad', 3)):
        m.uc.mem_write(addrs[nm + '_' + side], bytes([val]))

    # GetShare(id, ta, &out, -1) on game+0x372C: the &out caller slot
    # differs, the object is delivered via writes; ta byte masked
    # (identical shape to c50d6f0's GetDeny seam)
    gsd = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
           'addr': addrs['gs_' + side], 'conv': 'thiscall',
           'nargs': 4, 'pop': 16,
           'arg_masks': [None, None, 0xFF, 0, None],
           'default': {'writes': [(2, [obj])], 'ret': 0}}
    if inp['gs'] != 'ok':
        gsd['rets'] = list(inp['gs'])
    m.add_stub(gsd)

    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['rs_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, 0xFF, None],
                'default': {'ret': 0}})

    ssd = {'name': 'CInfGame::GetServerStore', 'kind': 'code',
           'addr': addrs['ss_' + side], 'conv': 'thiscall',
           'nargs': 1, 'pop': 4,
           # ECX masked (waiver 3), &m_store slot masked (waiver 4)
           'arg_masks': [0, 0],
           'default': {'ret': pstore}}
    if inp['gss'] != 'ok':
        ssd['rets'] = list(inp['gss'])
    m.add_stub(ssd)

    # UtilAssert(line, file, expr, extra): contents differ between the
    # sides' strings/lines; the row's semantics are the termination.
    # cdecl: callee pops nothing, the callers clean their own pushes
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['ua_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0,
                'arg_masks': [0, 0, 0, 0],
                'noreturn': True, 'default': {'ret': 0}})

    # CItem seams (waiver 4): ctor arg &m_item slot masked, dtor void
    m.add_stub({'name': 'CItem::CItem(CCreatureFileItem&)', 'kind': 'code',
                'addr': addrs['ic_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [None, 0],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CItem::~CItem', 'kind': 'code',
                'addr': addrs['dc_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'arg_masks': [None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CStore::AddItemExt', 'kind': 'code',
                'addr': addrs['ai_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'arg_masks': [None, 0, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CStore::InvalidateStore', 'kind': 'code',
                'addr': addrs['iv_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0,
                'arg_masks': [0],
                'default': {'ret': 0}})
    for nm, key in (('UpdateStoreItems', 'usi'), ('UpdateStoreCost', 'usc'),
                    ('UpdateGroupItems', 'ugi'), ('UpdateGroupCost', 'ugc'),
                    ('UpdateMainPanel', 'ump')):
        m.add_stub({'name': 'CScreenStore::' + nm, 'kind': 'code',
                    'addr': addrs[key + '_' + side], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0,
                    'arg_masks': [None],
                    'default': {'ret': 0}})

    if side == 'ours':
        # exe inlines all of these (waivers 1-3)
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['og_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'default': {'ret': game_ptr}, 'inline_ok': True})
        m.add_stub({'name': 'CInfGame::GetObjectArray', 'kind': 'code',
                    'addr': addrs['oa_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'default': {'ret': game_ptr + array_rel},
                    'inline_ok': True})
        m.add_stub({'name': 'CNetwork::GetSessionOpen', 'kind': 'code',
                    'addr': addrs['gso_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'default': {'ret': inp['conn']}, 'inline_ok': True})
        m.add_stub({'name': 'CNetwork::GetSessionHosting', 'kind': 'code',
                    'addr': addrs['gsh_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'default': {'ret': inp['host']}, 'inline_ok': True})
        incontrol = 1 if (inp['prov'] == 0 or inp['lid'] == inp['rid']) else 0
        m.add_stub({'name': 'CGameObject::InControl', 'kind': 'code',
                    'addr': addrs['it_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'default': {'ret': incontrol}, 'inline_ok': True})

    return m


BASE = dict(host=0, conn=1, prov=0, lid=0x9999, rid=0x2001, dlg=0x2A,
            ms='match', bag='none', gs='ok', gss='ok')

SETS = {
    # client: conn byte set -> InvalidateStore(&m_store), then the
    # m_pStore NULL exit -- no panel arm at all
    'client-invalidate': dict(BASE, host=0, conn=1, ms='none'),
    # host: server-store arm -- GetServerStore -> CItem local from
    # &m_item -> AddItemExt(local, 1) -> ~CItem; panel skipped (NULL)
    'host-server-store': dict(BASE, host=1, conn=0, ms='none'),
    # host with a NULL server store -> UtilAssert terminates both sides
    'host-assert': dict(BASE, host=1, conn=0, ms='none', gss=[0]),
    # SP panel arm: m_pStore resref matches -> AddItemExt + both
    # updaters + GetShare SUCCESS; provider 0 -> InControl inline TRUE
    # -> UpdateMainPanel + ReleaseShare
    'panel-open': dict(BASE, host=0, conn=0, ms='match', prov=0),
    # dlg index == BAD_INDEX byte static (3) -> the share tail is
    # skipped entirely: updaters fire, no GetShare/ReleaseShare
    'panel-idskip': dict(BASE, host=0, conn=0, ms='match', dlg=3),
    # store mismatch -> bag arm: UpdateGroupItems/UpdateGroupCost +
    # same share tail; provider 1 with a foreign object -> InControl
    # FALSE -> no UpdateMainPanel (ReleaseShare still fires)
    'panel-bag-notincontrol': dict(BASE, host=0, conn=0, ms='mismatch',
                                   bag='match', prov=1, lid=0x1111,
                                   rid=0x2222),
    # SHARED -> DENIED -> SUCCESS retries then the id-match InControl
    # arm (provider 1, local player's own object) -> UpdateMainPanel
    'share-retry': dict(BASE, host=0, conn=0, ms='match', prov=1,
                        lid=0x3333, rid=0x3333, gs=[4, 5, 0]),
}
