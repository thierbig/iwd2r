"""0x432050 CBaldurMessage::CharacterPartyOrderRequest -- roster order request.

exe (listing /tmp/t97n/exe432050.asm, ret 0x4324DC):
    if [bchitin+0x1032] == 0 (session closed, inlined GetSessionOpen)
      -> ret 0
    game = [bchitin+0x1C54]; desired[6] = game->GetCharacterSlot(i) x6
      (callee 0x5BD650 -- exe LONG vs ours INT, different mangle)
    cnt = dword [game+0x386C] (m_characterOverflow m_nSize), BYTE-gated
    cnt != 0 -> operator new[] x3 UP FRONT, size (cnt&0xff)*4, order
      ids / objects / players (0x4320F2/0x43210E/0x43211A); copy
      ids[i] = m_pData[i] ([game+0x3868])
    if [bchitin+0x1033] == 1 (hosting, inlined GetSessionHosting) ->
      call SendCharacterPartyOrderStatus 0x432610 (same this) and ret
      its al -- the exe leaks the three news; ours frees them (leak waiver)
    host name: [g_pChitin 0x8CF6D8]+0x10E0 == -1 -> sHostName = ""
      (operator=(const char*) 0x7FCD57, literal 0x8C5CF8); else
      sHostName = m_psPlayerName[idx] (table [..+0x1088], stride 4,
      operator=(const CString&) 0x7FCD07)
    strcmp(sHostName, "") 0x7E7A54 == 0 -> CString dtor 0x7FCC1A, ret 0
    main walk x6 on game+0x372C (inline lea): GetShare 0x599A50(
      desired[n], TA [0x851873]=0, &ppObj, INFINITE); retry SHARED
      [0x851870]=4 / DENIED [0x851871]=5 forever; SUCCESS
      [0x85186C]=0 -> players[n]=[obj+0x62], objects[n]=[obj+0x66],
      ReleaseShare 0x599E70; else players[n]=0, objects[n]=
      [0x851878]=-1
    bench walk cnt times over ids[i]: same GetShare/ReleaseShare shape
    buffer: static gate [0x8ABE0C]=0x4000 >= (cnt&0xff)*8+0x31 ->
      STATICBUFFER 0x8D8FE4 (the operator-new arm is dead); fill
      6 x (player, object), count byte at +0x30, cnt x (player, object)
    SendSpecificMessage 0x7A84F0(&sHostName, flags [0x85E664]=0x200,
      type [0x84CFA6]=0x70, subtype [0x84CFA7]=0x52, buf, size) on
      [g_pChitin]+0x952; dtor; buffer delete dead; cnt != 0 ->
      delete[] ids, players, objects (exe ids/rids/oids); ret 1

ours (src/CMessage.cpp 4705): same shape.  Ours CALLS its accessors
where the exe inlines them -- GetSessionOpen/GetSessionHosting/
GetObjectGame/CString default-ctor are ours-only inline_ok stubs; the
one exe-only stub is strcmp (ours inlines the byte compare against its
own empty literal and so reads the planted bytes).  The two operator=
overloads are assign_ecx stubs on both sides (c42aba0 precedent).
ours' GetObjectArray() is REAL code: the padded game pointer lands its
receiver on the exe's game+0x372C (c431140 rule), so gs/rs receivers
compare in full while gcs' receiver (pGame itself) is masked [0].
ours' delete[] order ids/players/objects was FIXED by ad7e311e2 (the
old port deleted ids/objects/players).  Static constants compare by
value: TA [0xc5383f]=0, SEND_GUARANTEED [0xc5e06c]=0x200, type/subtype
0x70/0x52 (pefile-verified) -- exe reads its real image, ours its
globals.

NEEDS-STATE group: this/game/chitin/spr/ids-src/b_ids/b_oids/b_rids
blk_alloc'd in the same order on both sides so every recorded pointer
compares.  Both chitin globals -> the same chitin blk (exe gates and
name arm read bchitin/gchitin; ours' session accessors read g_pChitin
and the name arm reads g_pBaldurChitin -- same planted bytes; offsets
asserted == the exe literals).  Name plants: [chitin+0x10E0] =
hostplayer; hostplayer >= 0 also plants table entry
[chitin+0x1088+4*hp] = chitin+0x1800 and "PHOST" bytes there, so the
assign_ecx copy sources the same blk address on both sides and ours'
inline strcmp sees a non-empty name ("" arm: operator=(const char*)
stores the per-side empty literal, exe's stubbed strcmp returns 0).
m_characterOverflow plants the exe's MFC CArray shape on BOTH sides now
that ours' CArray was laid out to match (compat/mfc_array.h): m_pData =
idsblk, m_nSize = cnt (a COUNT on both sides; the case's old ours-side
_Mylast end-pointer plant predates that layout fix).  spr carries union
plants at the exe 0x62/0x66
AND ours' live rid/oid offsets with the same values (c431140 rule).
desired[]/ppObj are per-side stack locals -> invisible; the roster
pairs reach the compare only through the STATICBUFFER image bytes
(image watch ctrlbuf, 0x41 bytes zero-filled).

Kept divergence, undriven: the exe byte-truncates the overflow count
(`test bl,bl` gate, `and eax,0xff` news/copy bound, size
(bl&0xff)*8+0x31) while ours uses the full SHORT count -- divergence
only at GetSize() > 255, absurd for a party roster; sets keep cnt <= 2.

SETS sweep: session-closed gate (zero calls, ret 0); cnt=0 all-success
/ main-fail / retry; empty-name FALSE (news leak); host arm with both
spos returns; cnt=2 all-success; cnt=2 mixed (main slot 1 + bench
entry 1 fail).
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
EXE_HOSTPLAYER = 0x10E0  # CNetwork::m_nHostPlayer (cNetwork 0x78E)
EXE_NAME_TABLE = 0x1088  # CNetwork::m_psPlayerName (cNetwork 0x736)
NAME_BLK = 0x1800        # planted "PHOST" bytes inside the chitin blk
EXE_CTRLBUF = 0x8D8FE4   # CMessage::STATICBUFFER

IDS_VALUES = (0x11111, 0x22222)   # planted roster-overflow ids (both sides)
RID_VAL = 0xA001                  # spr m_remotePlayerID plant
OID_VAL = 0xB001                  # spr m_remoteObjectID plant
SLOTS = (0x501, 0x502, 0x503, 0x504, 0x505, 0x506)  # GetCharacterSlot rets

CASE = {
    'name': 'CBaldurMessage::CharacterPartyOrderRequest',
    'short': 'BaldurMessage::CharacterPartyOrderRequest',
    'exe': 0x432050,
    'ours': 'CBaldurMessage::CharacterPartyOrderRequest',
    'convention': 'thiscall',
    # receiver is never read by either body; with this_class None there
    # is no field_map -- the member-drift plants live in the blk region
    # (EQUAL(state) ceiling), so the honest verdict on planted sets is
    # EQUAL(state) and the image lane does the semantic compare of the
    # wire buffer
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'image': [{'name': 'ctrlbuf', 'orig': EXE_CTRLBUF,
               'ours': ('map', '?STATICBUFFER@@3PAEA'), 'size': 0x41}],
    'extra': {'spos_orig': 0x432610,
              'spos_ours': ('map', '?SendCharacterPartyOrderStatus@CBaldurMessage@@QAEEXZ'),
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
              'cto_ours': ('map', '??0CString@@QAE@XZ'),
              'ctd_orig': 0x7FCC1A,
              'ctd_ours': ('map', '??1CString@@QAE@XZ'),
              'ac_orig': 0x7FCD57,
              'ac_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
              'as_orig': 0x7FCD07,
              'as_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
              'gso_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
              'gsh_ours': ('map', '?GetSessionHosting@CNetwork@@QAEEXZ'),
              'gog_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
              'scmp_orig': 0x7E7A54,
              'bchitin_orig': 0x8CF6DC,
              'bchitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'gchitin_orig': 0x8CF6D8,
              'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
              'sb_orig': EXE_CTRLBUF,
              'sb_ours': ('map', '?STATICBUFFER@@3PAEA')},
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    # same order both sides -> same absolute addresses -> pointers compare
    this = blk_alloc(0x10)      # receiver sentinel (never read)
    game = blk_alloc(0x4000)    # covers exe 0x386C / ours game_ptr+bo plants
    chitin = blk_alloc(0x2000)  # gates 0x1032/0x1033, ssm 0x952, names
    spr = blk_alloc(0x100)      # shared CGameObject handed back by GetShare
    idsblk = blk_alloc(0x20)    # m_pData source array (2 entries)
    b_ids = blk_alloc(0x20)     # new[] #1 ret (ids)
    b_oids = blk_alloc(0x20)    # new[] #2 ret (overflow objects)
    b_rids = blk_alloc(0x20)    # new[] #3 ret (overflow players)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10, [])

    if side == 'orig':
        off_conn, off_host = EXE_CONN_EST, EXE_IS_HOST
        off_net = EXE_NET
        off_game = EXE_G_GAME_MEMBER
        game_ptr = game
        off_arr, bo = EXE_ARR, EXE_IDS_PTR - 4
        rid_off, oid_off = EXE_RID, EXE_OID
        off_names, off_hpla = EXE_NAME_TABLE, EXE_HOSTPLAYER
        # exe CArray: m_pData sits 4 under m_nSize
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
        off_names = layout.nested_offset(
            pdb, 'CChitin', ('cNetwork', 'm_psPlayerName'))
        off_hpla = layout.nested_offset(
            pdb, 'CChitin', ('cNetwork', 'm_nHostPlayer'))
        assert off_conn == EXE_CONN_EST, \
            f'ours m_bConnectionEstablished drifted: {off_conn:#x}'
        assert off_host == EXE_IS_HOST, f'ours m_bIsHost drifted: {off_host:#x}'
        assert off_net == EXE_NET, f'ours cNetwork drifted: {off_net:#x}'
        assert off_game == EXE_G_GAME_MEMBER, \
            f'ours m_pObjectGame drifted: {off_game:#x}'
        assert off_names == EXE_NAME_TABLE, \
            f'ours m_psPlayerName drifted: {off_names:#x}'
        assert off_hpla == EXE_HOSTPLAYER, \
            f'ours m_nHostPlayer drifted: {off_hpla:#x}'
        # rid_off/oid_off are NOT asserted == exe 0x62/0x66 (ours drifted
        # to 0x6c/0x70): spr carries union plants at BOTH offsets with the
        # same values, each side reads its own (c431140 rule)
        # ours' game pointer carries the pad so its GetObjectArray()
        # receiver lands on the exe's game+0x372C (c431140 rule); keep
        # every ours-side plant inside the shared game block
        game_ptr = game + (EXE_ARR - off_arr)
        assert game_ptr - game + bo + 0x10 <= 0x4000, \
            'ours m_characterOverflow plants fall outside the game blk'
        # ours CArray is the exe's MFC shape since the CArray compat fix
        # (compat/mfc_array.h): {vptr, m_pData @+4, m_nSize @+8, ...} --
        # m_nSize is a COUNT on both sides
        ids_data, ids_cnt = game_ptr + bo + 4, game_ptr + bo + 8
        ids_cnt_val = inp['cnt']

    # both chitin globals -> the same chitin blk (exe gates/name arm read
    # bchitin/gchitin; ours' session accessors read g_pChitin, its name
    # arm reads g_pBaldurChitin -- same planted bytes either way)
    m.uc.mem_write(addrs['bchitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + off_conn, struct.pack('<B', inp['gso']))
    m.uc.mem_write(chitin + off_host, struct.pack('<B', inp['gsh']))
    m.uc.mem_write(chitin + off_game, struct.pack('<I', game_ptr))
    # host-name plants: m_nHostPlayer + one table entry pointing at the
    # shared "PHOST" bytes (NAME_BLK + 6 sits inside the 0x2000 chitin
    # blk on both sides); hostplayer -1 plants nothing else
    m.uc.mem_write(chitin + off_hpla, struct.pack('<i', inp['hostplayer']))
    if inp['hostplayer'] >= 0:
        m.uc.mem_write(chitin + off_names + 4 * inp['hostplayer'],
                       struct.pack('<I', chitin + NAME_BLK))
        m.uc.mem_write(chitin + NAME_BLK, b'PHOST\x00')
    # m_characterOverflow: m_pData + m_nSize in the exe's MFC shape on
    # both sides (m_nSize = cnt, a count, on both)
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

    # SendCharacterPartyOrderStatus(this): the host arm's callee; call
    # presence and its return drive the path -> not inline_ok
    m.add_stub({'name': 'CBaldurMessage::SendCharacterPartyOrderStatus',
                'kind': 'code', 'addr': addrs['spos_' + side],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [None], 'rets': [inp['spos']]})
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
    # Leak waiver: the exe leaks the three news on the host and
    # empty-name early returns; ours frees them there (be3474fa2, no exe
    # leaks are copied).  Only on those arms, ours' delete[]s are
    # inline_ok so the frees do not count as a call delta.
    early = inp['gsh'] == 1 or inp['hostplayer'] == -1
    m.add_stub({'name': 'operator delete[]', 'kind': 'code',
                'addr': addrs['delete_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'default': {'ret': 0},
                'inline_ok': side == 'ours' and early})
    # SendSpecificMessage(&cs, flags, type, subtype, buf, size) on
    # chitin+0x952 both sides: &cs and buf are per-side addresses
    # (stack local / static buffer -> masks); flags/type/subtype/size
    # compare and carry the constants check
    m.add_stub({'name': 'CNetwork::SendSpecificMessage', 'kind': 'code',
                'addr': addrs['ssm_' + side], 'conv': 'thiscall',
                'nargs': 6, 'pop': 24,
                'arg_masks': [None, 0, None, None, None, 0, None],
                'default': {'ret': 0}})
    # sHostName assigns: operator=(const char*) for the "" arm,
    # operator=(const CString&) for the table arm -- assign_ecx stores
    # the word at arg0 (raw char* / source m_pchData) through ECX; the
    # receiver CString is a stack local, invisible by keep() (c42aba0)
    m.add_stub({'name': 'CString::operator=(const char*)', 'kind': 'code',
                'addr': addrs['ac_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'action': 'assign_ecx', 'deref': False,
                'inline_ok': True})
    m.add_stub({'name': 'CString::operator=(const CString&)',
                'kind': 'code', 'addr': addrs['as_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, 0], 'action': 'assign_ecx',
                'deref': True, 'inline_ok': True})
    # CString dtor (multiple exits on the exe side, one site ours;
    # inline_ok -- site-count differences are invisible)
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['ctd_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'inline_ok': True,
                'default': {'ret': 0}})
    if side == 'ours':
        # exe inlines all four; ours calls them -- ours-only stubs,
        # inline_ok so the missing exe side does not DIFF the stream;
        # the rets still execute and drive ours' branches
        m.add_stub({'name': 'CNetwork::GetSessionOpen', 'kind': 'code',
                    'addr': addrs['gso_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'default': {'ret': 0}, 'rets': [inp['gso']],
                    'inline_ok': True})
        m.add_stub({'name': 'CNetwork::GetSessionHosting', 'kind': 'code',
                    'addr': addrs['gsh_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'default': {'ret': 0}, 'rets': [inp['gsh']],
                    'inline_ok': True})
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['gog_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'default': {'ret': 0}, 'rets': [game_ptr],
                    'inline_ok': True})
        # sHostName default ctor (exe inlines the EmptyString init)
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': addrs['cto_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': 0}, 'inline_ok': True})
    else:
        # exe-only: strcmp(sHostName, "") -- ours inlines the byte
        # compare against its own empty literal and reads the planted
        # bytes.  Empty name (hostplayer -1) -> equal -> 0 -> FALSE;
        # PHOST -> nonzero -> proceed.  strcmp is cdecl and the CALLER
        # cleans (add esp,8 at 0x43220d) -> pop 0, like operator new[].
        m.add_stub({'name': 'strcmp', 'kind': 'code',
                    'addr': addrs['scmp_orig'], 'conv': 'cdecl',
                    'nargs': 2, 'pop': 0, 'arg_masks': [0, 0],
                    'default': {'ret': 0},
                    'rets': [0] if inp['hostplayer'] == -1 else [1],
                    'inline_ok': True})
    return m


SETS = {
    # base: cnt=2, all GetShare succeed -> news/copy/bench/fill/ssm/
    # deletes; ret 1
    'set1-base': dict(gsh=0, gso=1, hostplayer=0, cnt=2,
                      slots=list(SLOTS), gs=[0] * 8, spos=1),
    # session-closed gate: zero calls, ret 0
    'set2-session-closed': dict(gsh=0, gso=0, hostplayer=0, cnt=2,
                                slots=[], gs=[], spos=0),
    # cnt=0: no news/copy/bench/deletes, 49-byte buffer, count byte 0
    'set3-cnt0': dict(gsh=0, gso=1, hostplayer=0, cnt=0,
                      slots=list(SLOTS), gs=[0] * 6, spos=0),
    # cnt=0, every main GetShare fails -> 0 / INVALID_INDEX pairs
    'set4-cnt0-main-fail': dict(gsh=0, gso=1, hostplayer=0, cnt=0,
                                slots=list(SLOTS), gs=[2] * 6, spos=0),
    # cnt=0, slot 0 retries SHARED then DENIED then succeeds
    'set5-cnt0-retry': dict(gsh=0, gso=1, hostplayer=0, cnt=0,
                            slots=list(SLOTS), gs=[4, 5, 0, 0, 0, 0, 0, 0],
                            spos=0),
    # empty host name: strcmp(sHostName, "") == 0 -> dtor, ret 0; the
    # exe leaks the three news, ours frees them (leak waiver above)
    'set6-empty-name': dict(gsh=0, gso=1, hostplayer=-1, cnt=2,
                            slots=list(SLOTS), gs=[], spos=0),
    # host arm: spos precedes the name gate -- stream gcs x6 + new x3 +
    # spos, ret 1 (exe leaks the news; ours frees them)
    'set7-host': dict(gsh=1, gso=1, hostplayer=0, cnt=2,
                      slots=list(SLOTS), gs=[], spos=1),
    # host arm, spos returns FALSE -> ret 0
    'set8-spos-false': dict(gsh=1, gso=1, hostplayer=0, cnt=2,
                            slots=list(SLOTS), gs=[], spos=0),
    # cnt=2, main slot 1 fails and bench entry 1 fails
    'set9-cnt2-mixed': dict(gsh=0, gso=1, hostplayer=0, cnt=2,
                            slots=list(SLOTS),
                            gs=[0, 2, 0, 0, 0, 0, 0, 2], spos=0),
}
