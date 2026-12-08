"""0x432610 CBaldurMessage::SendCharacterPartyOrderStatus -- roster overflow send.

exe (listing /tmp/t97e/432610.txt):
    if [bchitin+0x1033] == 0 (not hosting, inlined GetSessionHosting) -> ret 0
    if [bchitin+0x1032] == 0 (session closed, inlined GetSessionOpen) -> ret 0
    CString("") #1 (from static 0x8C5CF8); SendFullSettingsToClients(this)
    desired[6] = game->GetCharacterSlot(i) x6 (receiver [bchitin+0x1C54])
    cnt = dword [game+0x386C] (m_characterOverflow m_nSize); BYTE gates:
    `test bl,bl jbe` skips the whole overflow block for cnt==0
    cnt != 0 -> operator new[] x3 UP FRONT, size (cnt&0xff)*4, in order
       ids -> oids -> rids (0x4326D0/0x4326DC/0x4326E6); NULL-test bail
       arms are dead (stub never returns NULL)
    copy loop: ids[i] = m_pData[i] ([game+0x3868]), bound esi=cnt&0xff
    main walk x6: GetShare(desired[n], TA [0x851873], &ppObj, INFINITE)
       on game+0x372C; retry SHARED [0x851870]/DENIED [0x851871] forever;
       SUCCESS [0x85186C] -> rids[n]=[obj+0x62], oids[n]=[obj+0x66],
       ReleaseShare; else oids[n]=[0x851878] (INVALID_INDEX=-1), rids[n]=0
    bench walk cnt times over ids[i]: same GetShare/ReleaseShare shape,
       oids[i]/rids[i] via ids/rids deltas off the oids base
    buffer: static gate [0x8ABE0C]=0x4000 >= (cnt&0xff)*8+0x31 -> esi =
    STATICBUFFER 0x8D8FE4 (the operator-new arm at 0x4328DB is dead);
    fill 6 x (rid, oid), count byte bl at +0x30, cnt x (rid, oid);
    CString("") #2; SendSpecificMessage(&cs, flags 0x85E660|0x85E664,
    type [0x84CFA6]=0x70, subtype [0x84CFA8]=0x41, buf, size) on
    [0x8CF6D8]+0x952; dtor; cnt!=0 -> delete[] ids, rids, oids (that
    order, 0x4329A5-0x4329BE); buffer delete dead (esi==0x8D8FE4); ret 1

ours (src/CMessage.cpp 4894): same shape.  Ours' allocation ORDER was
FIXED to the exe's ids/oids/rids up-front order (this row's finding --
the old port allocated ids up front but players/objects after the walk,
which showed as new[]/delete[] call-order DIFFs).  Ours' delete[] order
ids, players(rids), objects(oids) matches the exe's ids/rids/oids.

NEEDS-STATE group: planted fake objects -- this/game/chitin/spr/ids-src/
b_ids/b_oids/b_rids in the same blk_alloc order on both sides so every
recorded pointer compares.  Both chitin globals -> the same chitin blk
(exe gates read bchitin, ours read g_pChitin->cNetwork -- same planted
bytes; offsets asserted == the exe literals).  [chitin+0x1C54] = game
(exe) vs game+game_pad (ours): ours' GetObjectArray() receiver must land
on the exe's game+0x372C, so ours' game POINTER carries
pad = 0x372C - live m_cObjectArray offset -- gs/rs receivers then compare
in full while gcs' receiver (pGame itself) is masked [0] (c431140 rule).
m_characterOverflow: exe CArray m_pData/m_nSize at game+0x3868/0x386C vs
ours std::vector _Myfirst/_Mylast at game_ptr+bo+4/+8 (compat/mfc_array.h:
vptr + vector) -- union-planted, same idsblk values; the count slot is
side-asymmetric (exe m_nSize = cnt, ours _Mylast POINTER = idsblk+4*cnt,
since ours' count read is (_Mylast-_Myfirst)>>2, ours2.txt 0x69b3a6).
spr: exe +0x62/+0x66
vs ours live m_remotePlayerID/m_remoteObjectID (union plants; plain member
reads, no vtable needed).  desired[]/ppObj are per-side stack locals ->
invisible; the six roster pairs reach the compare only through the
STATICBUFFER image bytes (image watch ctrlbuf, 0x41 bytes zero-filled).
Status bytes/type/subtype/flags/INVALID_INDEX/buffer-gate are exe real-
image reads (0x85186C=0/0x851870=4/0x851871=5/0x851873=0/0x851878=-1/
0x84CFA6=0x70/0x84CFA8=0x41/0x85E660|0x85E664=0x300/0x8ABE0C=0x4000,
pefile-verified) vs ours compile-time constants -- compare-by-value, no
planting.  GetShare's TA byte arg is masked 0xFF (ours pushes it as
mov cl into a pointer-bearing ECX, c5170f0 rule).  CString ctor/dtor
name-matched inline_ok, one pushed arg each (exe CString(const char*)
wrapper 0x7FCC88 vs ours CString::CString(LPCTSTR) 0x8FAC50 -- same
machine shape, different symbols).  CreateBuffer/DestroyBuffer make no
stub events on either side (exe inlines the static gate; ours takes the
STATICBUFFER arm).  operator new[]/delete[] compare call presence, order,
size args and delete args (fixed preallocated ret blocks, same addresses
both sides; not inline_ok).

Kept divergence, undriven: the exe byte-truncates the overflow count
(`test bl,bl` gate, `and eax,0xff` news/copy bound, `(bl&0xff)*8+0x31`
size, signed `jle` skips the bench walk for count bytes 128-255) while
ours uses the full SHORT count -- divergence only at GetSize() > 255,
absurd for a party roster; sets keep cnt <= 2.

SETS sweep: both gate arms (zero calls, ret 0); cnt=0 all-success /
all-fail / retry; cnt=1 success / bench-fail / bench-retry; cnt=2 success /
mixed (slot-1 main fail + bench-1 fail) / all-fail.
"""

import struct
from pathlib import Path

# exe side: frozen listing literals.  ours side: resolved live in build().
EXE_CONN_EST = 0x1032   # CNetwork::m_bConnectionEstablished (cNetwork 0x6E0)
EXE_IS_HOST = 0x1033     # CNetwork::m_bIsHost (cNetwork 0x6E1)
EXE_NET = 0x952          # CChitin::cNetwork (ssm receiver base)
EXE_G_GAME_MEMBER = 0x1C54  # CBaldurChitin -> CInfGame*
EXE_ARR = 0x372C         # CInfGame::m_cObjectArray (exe GetObjectArray inline)
EXE_IDS_PTR = 0x3868     # m_characterOverflow m_pData (exe MFC CArray)
EXE_IDS_CNT = 0x386C     # m_characterOverflow m_nSize
EXE_RID = 0x62           # CGameObject::m_remotePlayerID
EXE_OID = 0x66           # CGameObject::m_remoteObjectID
EXE_CTRLBUF = 0x8D8FE4   # CMessage::STATICBUFFER

CASE = {
    'name': 'CBaldurMessage::SendCharacterPartyOrderStatus',
    'short': 'BaldurMessage::SendCharacterPartyOrderStatus',
    'exe': 0x432610,
    'ours': 'CBaldurMessage::SendCharacterPartyOrderStatus',
    'convention': 'thiscall',
    # receiver is passed to SendFullSettingsToClients but never read by
    # either body; with this_class None there is no field_map -- the
    # member-drift plants live in the blk region (EQUAL(state) ceiling,
    # machine.py: sd is blind to 'other' writes), so the honest verdict
    # on planted sets is EQUAL(state) and the image lane does the
    # semantic compare of the wire buffer
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'image': [{'name': 'ctrlbuf', 'orig': EXE_CTRLBUF,
               'ours': ('map', '?STATICBUFFER@@3PAEA'), 'size': 0x41}],
    'extra': {'sftc_orig': 0x42B2B0,
              'sftc_ours': ('map', '?SendFullSettingsToClients@CBaldurMessage@@QAEHABVCString@@@Z'),
              'gcs_orig': 0x5BD650,
              # exe takes LONG, ours INT -> different mangle; same machine shape
              'gcs_ours': ('map', '?GetCharacterSlot@CInfGame@@QAEHH@Z'),
              'gs_orig': 0x599A50,
              'gs_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
              'rs_orig': 0x599E70,
              'rs_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
              'ssm_orig': 0x7A84F0,
              'ssm_ours': ('map', '?SendSpecificMessage@CNetwork@@QAEEABVCString@@IEEPAXI@Z'),
              'new_orig': 0x7FC95B,
              'new_ours': ('map', '??_U@YAPAXI@Z'),
              'delete_orig': 0x7FC984,
              'delete_ours': ('map', '??_V@YAXPAX@Z'),
              'cto_orig': 0x7FCC88,
              'cto_ours': ('map', '??0CString@@QAE@PBD@Z'),
              'ctd_orig': 0x7FCC1A,
              'ctd_ours': ('map', '??1CString@@QAE@XZ'),
              'bchitin_orig': 0x8CF6DC,
              'bchitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'gchitin_orig': 0x8CF6D8,
              'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
              'sb_orig': EXE_CTRLBUF,
              'sb_ours': ('map', '?STATICBUFFER@@3PAEA')},
    'returns': 'u8',
}

IDS_VALUES = (0x11111, 0x22222)   # planted roster-overflow ids (both sides)
RID_VAL = 0xA001                  # spr m_remotePlayerID plant
OID_VAL = 0xB001                  # spr m_remoteObjectID plant
SLOTS = (0x501, 0x502, 0x503, 0x504, 0x505, 0x506)  # GetCharacterSlot rets


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    # same order both sides -> same absolute addresses -> pointers compare
    this = blk_alloc(0x10)      # receiver sentinel (never read)
    game = blk_alloc(0x4000)    # covers exe 0x386C / ours game_ptr+bo plants
    chitin = blk_alloc(0x2000)  # covers 0x1033 / 0x952 / 0x1C54
    spr = blk_alloc(0x100)      # shared CGameObject handed back by GetShare
    idsblk = blk_alloc(0x20)    # m_pData source array (2 entries)
    b_ids = blk_alloc(0x20)     # new[] #1 ret (ids)
    b_oids = blk_alloc(0x20)    # new[] #2 ret (overflow objects)
    b_rids = blk_alloc(0x20)    # new[] #3 ret (overflow players)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10, [])

    if side == 'orig':
        off_conn, off_host, off_net = EXE_CONN_EST, EXE_IS_HOST, EXE_NET
        off_game = EXE_G_GAME_MEMBER
        game_ptr = game
        off_arr, bo, rid_off, oid_off = (EXE_ARR, EXE_IDS_PTR - 4,
                                         EXE_RID, EXE_OID)
        # exe CArray: vptr + m_pData -- m_pData sits 4 under the count
        ids_data, ids_cnt = game + EXE_IDS_PTR, game + EXE_IDS_CNT
        ids_cnt_val = inp['cnt']
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        off_conn = layout.nested_offset(
            pdb, 'CChitin', ('cNetwork', 'm_bConnectionEstablished'))
        off_host = layout.nested_offset(pdb, 'CChitin', ('cNetwork', 'm_bIsHost'))
        off_net = layout.nested_offset(pdb, 'CChitin', ('cNetwork',))
        off_game = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        off_arr = layout.our_offsets(pdb, 'CInfGame')['m_cObjectArray'][0]
        bo = layout.our_offsets(pdb, 'CInfGame')['m_characterOverflow'][0]
        rid_off = layout.our_offsets(pdb, 'CGameObject')['m_remotePlayerID'][0]
        oid_off = layout.our_offsets(pdb, 'CGameObject')['m_remoteObjectID'][0]
        assert off_conn == EXE_CONN_EST, \
            f'ours m_bConnectionEstablished drifted: {off_conn:#x}'
        assert off_host == EXE_IS_HOST, f'ours m_bIsHost drifted: {off_host:#x}'
        assert off_net == EXE_NET, f'ours cNetwork drifted: {off_net:#x}'
        assert off_game == EXE_G_GAME_MEMBER, \
            f'ours m_pObjectGame drifted: {off_game:#x}'
        # rid_off/oid_off are NOT asserted == exe 0x62/0x66 (ours drifted to
        # 0x6c/0x70): spr carries union plants at BOTH offsets with the same
        # values, each side reads its own (c431140 rule)
        # ours' game pointer carries the pad so its GetObjectArray()
        # receiver lands on the exe's game+0x372C (c431140 rule); keep
        # every ours-side plant inside the shared game block
        game_ptr = game + (EXE_ARR - off_arr)
        assert game_ptr - game + bo + 0x10 <= 0x4000, \
            'ours m_characterOverflow plants fall outside the game blk'
        # ours CArray = vptr + std::vector (compat/mfc_array.h):
        # _Myfirst at vector+0, _Mylast at vector+4 (a POINTER -- ours'
        # count read is (_Mylast-_Myfirst)>>2, ours2.txt 0x69b3a6, so the
        # count plant below is a pointer, not the exe's m_nSize)
        ids_data, ids_cnt = game_ptr + bo + 4, game_ptr + bo + 8
        ids_cnt_val = idsblk + 4 * inp['cnt']

    # both chitin globals -> the same chitin blk (exe gates/ssm read
    # bchitin/gchitin; ours read g_pChitin for both -- same planted bytes)
    m.uc.mem_write(addrs['bchitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + off_conn, struct.pack('<B', inp['gso']))
    m.uc.mem_write(chitin + off_host, struct.pack('<B', inp['gsh']))
    m.uc.mem_write(chitin + off_game, struct.pack('<I', game_ptr))
    # m_characterOverflow: m_pData/_Myfirst + m_nSize/_Mylast (side-
    # asymmetric: exe count = cnt, ours _Mylast = end pointer)
    m.uc.mem_write(ids_data, struct.pack('<I', idsblk))
    m.uc.mem_write(ids_cnt, struct.pack('<I', ids_cnt_val))
    for i, v in enumerate(IDS_VALUES):
        m.uc.mem_write(idsblk + 4 * i, struct.pack('<i', v))
    # spr: exe offsets + ours live offsets (union plants, same values)
    m.uc.mem_write(spr + EXE_RID, struct.pack('<I', RID_VAL))
    m.uc.mem_write(spr + EXE_OID, struct.pack('<I', OID_VAL))
    if side != 'orig':
        m.uc.mem_write(spr + rid_off, struct.pack('<I', RID_VAL))
        m.uc.mem_write(spr + oid_off, struct.pack('<I', OID_VAL))
    # zero the static wire buffer so only this body's writes are watched
    m.uc.mem_write(addrs['sb_' + side], bytes(0x41))

    # SendFullSettingsToClients(this, &CString#1): the &CString is a
    # per-side stack local (mask); the receiver compares
    m.add_stub({'name': 'CBaldurMessage::SendFullSettingsToClients',
                'kind': 'code', 'addr': addrs['sftc_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None, 0], 'default': {'ret': 0}})
    # GetCharacterSlot(nSlot): ours' receiver is the padded game pointer
    # (mask index 0); the returned slot id feeds GetShare, compares
    gcs = {'name': 'CInfGame::GetCharacterSlot', 'kind': 'code',
           'addr': addrs['gcs_' + side], 'conv': 'thiscall',
           'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
           'default': {'ret': 0}}
    if inp['slots']:
        gcs['rets'] = list(inp['slots'])
    m.add_stub(gcs)
    # GetShare(id, TA, &ppObj, INFINITE) on game+0x372C both sides: the
    # TA byte is pushed as mov cl over a dirty ECX (mask 0xFF), &ppObj is
    # a per-side stack local (mask 0, fed by the write); successes hand
    # the shared spr through the slot.  Retry entries (SHARED/DENIED)
    # hand nothing back.
    gs = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': addrs['gs_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          'arg_masks': [None, None, 0xFF, 0, None],
          'default': {'writes': [(2, [spr])], 'ret': 0}}
    if inp['gs']:
        gs['rets'] = list(inp['gs'])
        gs['rets_writes'] = [[(2, [spr])] if s == 0 else []
                             for s in inp['gs']]
    m.add_stub(gs)
    # ReleaseShare(id, TA, INFINITE): mirrors GetShare's masks
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['rs_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, 0xFF, None],
                'default': {'ret': 0}})
    # operator new[]/delete[]: cdecl, caller cleans; call PRESENCE, order
    # and args matter -> not inline_ok.  Fixed preallocated ret blocks so
    # the three news resolve ids/oids/rids identically on both sides.
    new = {'name': 'operator new[]', 'kind': 'code',
           'addr': addrs['new_' + side], 'conv': 'cdecl',
           'nargs': 1, 'pop': 0, 'default': {'ret': b_ids}}
    if inp['cnt']:
        new['rets'] = [b_ids, b_oids, b_rids]
    m.add_stub(new)
    m.add_stub({'name': 'operator delete[]', 'kind': 'code',
                'addr': addrs['delete_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'default': {'ret': 0}})
    # SendSpecificMessage(&cs, flags, type, subtype, buf, size) on
    # chitin+0x952 both sides: &cs and buf are per-side addresses
    # (stack local / static buffer -> masks); flags/type/subtype/size
    # compare and carry the constants check
    m.add_stub({'name': 'CNetwork::SendSpecificMessage', 'kind': 'code',
                'addr': addrs['ssm_' + side], 'conv': 'thiscall',
                'nargs': 6, 'pop': 24,
                'arg_masks': [None, 0, None, None, None, 0, None],
                'default': {'ret': 0}})
    # CString temporaries: exe CString(const char*) wrapper vs ours
    # CString::CString(LPCTSTR) -- one pushed arg each, inline_ok
    m.add_stub({'name': 'CString::CString', 'kind': 'code',
                'addr': addrs['cto_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'inline_ok': True,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['ctd_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'inline_ok': True,
                'default': {'ret': 0}})
    return m


SETS = {
    # base: cnt=2, all GetShare succeed -> news/copy/bench/fill/delete;
    # ret 1
    'set1-base': dict(gsh=1, gso=1, cnt=2, slots=list(SLOTS), gs=[]),
    # not-hosting gate: zero calls, ret 0
    'set2-hosting-gate': dict(gsh=0, gso=1, cnt=2, slots=[], gs=[]),
    # session-closed gate: zero calls, ret 0
    'set3-session-closed': dict(gsh=1, gso=0, cnt=2, slots=[], gs=[]),
    # cnt=0: no news/copy/bench/delete, 49-byte buffer, count byte 0
    'set4-cnt0': dict(gsh=1, gso=1, cnt=0, slots=list(SLOTS), gs=[0] * 6),
    # cnt=0, every main GetShare fails -> 0 / INVALID_INDEX pairs
    'set5-cnt0-main-fail': dict(gsh=1, gso=1, cnt=0, slots=list(SLOTS),
                                gs=[2] * 6),
    # cnt=0, slot 0 retries SHARED then DENIED then succeeds
    'set6-cnt0-retry': dict(gsh=1, gso=1, cnt=0, slots=list(SLOTS),
                            gs=[4, 5, 0, 0, 0, 0, 0, 0]),
    # cnt=1: one bench entry, all succeed
    'set7-cnt1': dict(gsh=1, gso=1, cnt=1, slots=list(SLOTS), gs=[0] * 7),
    # cnt=1, bench GetShare fails -> overflow pair 0 / INVALID_INDEX
    'set8-cnt1-bench-fail': dict(gsh=1, gso=1, cnt=1, slots=list(SLOTS),
                                 gs=[0] * 6 + [2]),
    # cnt=1, bench entry retries then succeeds
    'set9-cnt1-bench-retry': dict(gsh=1, gso=1, cnt=1, slots=list(SLOTS),
                                  gs=[0] * 6 + [4, 5, 0]),
    # cnt=2, main slot 1 fails and bench entry 1 fails
    'set10-cnt2-mixed': dict(gsh=1, gso=1, cnt=2, slots=list(SLOTS),
                             gs=[0, 2, 0, 0, 0, 0, 0, 2]),
    # cnt=2, every GetShare (main + bench) fails
    'set11-cnt2-all-fail': dict(gsh=1, gso=1, cnt=2, slots=list(SLOTS),
                                gs=[2] * 8),
}
