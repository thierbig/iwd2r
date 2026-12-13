"""0x42F750 CBaldurMessage::DemandCharacterSlotReply -- wire reply emitter.

    BOOLEAN CBaldurMessage::DemandCharacterSlotReply(
        CString& sSendTo, SHORT nCharacterSlot, BOOLEAN bSendCharInfo);

Size contract (fixed in d4949ee64): dwSize = 0x343 + m_creatureSize + 4,
plus biolen on a Fetch hit.  The exe computes m_creatureSize + 0x347 at
0x42f889-0x42f89a and adds ebx (=[bioPtr-8]) at 0x42f8ce; ours adds
sizeof(CSavedGamePartyCreature)=0x340 then m_creatureSize + sizeof(DWORD).
The SSM size arg is compared at full width in every reaching set, so the
old sizeof()-based total would DIFF here.

Method: GetShare/GetCharacterSlot/Marshal/Fetch/ReleaseShare/SSM are
stubbed BOTH sides with identical semantics, so the call stream is
compared strictly.  The exe's real Marshal leaves an internal
marshal-block pointer at struct+4; ours stores a 32-bit handle there and
UnmarshalPtr(handle) resolves it.  The stubs reflect that: exe-side
Marshal writes [junk, mblk, csize] with mblk a zeroed fixture page (the
exe blob-copy reads it at 0x42f98d and frees it at 0x42f9aa); ours-side
Marshal writes [junk, 0, csize] so UnmarshalPtr(0) gives NULL and the
blob is memset zeros -- both wire images carry zeros at +0x343.  junk is
the same literal both sides (it lands inside the watched window).

Exe inlines (no call): the session byte test [g_pChitin]+0x1032
(0x42f7a0), GetObjectGame/[+0x1c54] (0x42f808-14), GetObjectArray
(lea +0x372c at 0x42f83c), GetBaseStats (bio strref read at
sprite+0x744, 0x42f89e), GetLength ([bioPtr-8] at 0x42f8cb), the
handle->pointer conversion, and the payload copies (rep movsd/movsb).
Ours calls real helpers -- all hidden inline_ok ours-side: GetSessionOpen
(real fn over m_bConnectionEstablished at cNetwork+0x6E0 == chitin+0x1032,
both offsets asserted live), GetObjectGame, GetObjectArray, GetBaseStats
(ret sprite+m_baseStats read live; the bio strref planted at
sprite+m_baseStats+CCreatureFileHeader::m_biography 0x1A0,
same value the exe reads at sprite+0x744), GetLength
(ret = biolen per set), UnmarshalPtr (handle 0 -> NULL), and the
memcpy/memset IAT (copy/fill actions).

Waivers:
 1. Session gate: exe tests [g_pChitin]+0x1032 inline; ours calls real
    CNetwork::GetSessionOpen over the same byte (cNetwork embed 0x952,
    m_bConnectionEstablished 0x6E0 -- both asserted live, c42fa60
    precedent) -- hidden ours-side inline_ok.
 2. exe inlines GetObjectGame/GetObjectArray/GetBaseStats/GetLength/
    UnmarshalPtr + the rep-movsd copies; ours calls the real helpers --
    hidden ours-side inline_ok.
 3. Marshal/delete asymmetry: the exe's real Marshal leaves a marshal
    block that operator delete frees at 0x42f9aa (and the heap-buffer
    delete at 0x42fa12); ours frees only a non-NULL UnmarshalPtr result
    (NULL here -- MSVC null check elides the call) plus the heap buffer
    in DestroyBuffer -- delete-count asymmetry hidden inline_ok BOTH
    sides.
 4. Tlk override receiver drift: exe baldur+0x1D06 vs ours baldur+0x1D2C
    (GetTlkTable lea +0x1CA8 then member +0x84, c42fa60 note) -> Fetch
    receiver AND-0-masked.
 5. SSM buffer arg: per-image static addresses (exe 0x8D8FE4 vs ours
    STATICBUFFER) -> AND-0-masked; content equality rides the CASE
    'image' watch lane (32 bytes zero-planted pre-run, wire[0..32) =
    slot/flag/struct[0..29)) and the heap-set 'heap' region state for
    the unwatched blob tail (zeros by construction both sides).
 6. ours CSavedGamePartyCreature's ctor memsets the 0x340 struct vs the
    exe's inline rep stosd 0xd0 -- hidden ours-side inline_ok.

Sets: closed (session byte 0 -> FALSE, no SSM); empty (bSendCharInfo 0
-> 3-byte reply, static buffer); deny (GetShare returns 1 -> flag forced
0 -> 3-byte static); full (csize 0x10, Fetch hit biolen 7 -> dwSize
0x35e, static); fetchfail (Fetch miss -> dwSize 0x357, static); retry
(GetShare spins 4,5 then 0 -- three-record spin stream); heap (csize
0x4200 -> dwSize 0x454e > 0x4000 -> operator new arm); allocfail (new
returns NULL -> FALSE, no SSM).  Reaching sets expect EQUAL(state)
(copy granularity); bail sets EQUAL.
"""

CASE = {
    'name': 'c42f750',
    'short': 'CBaldurMessage::DemandCharacterSlotReply',
    'exe': 0x42F750,
    'ours': ('map', '?DemandCharacterSlotReply@CBaldurMessage@@QAEEAAVCString@@FE@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0xA0,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'image': [{'name': 'wirebuf', 'orig': 0x8D8FE4,
               'ours': ('map', '?STATICBUFFER@@3PAEA'), 'size': 32}],
    'extra': {
        # exe call targets (literals; verified against the listing)
        'sndc_orig': 0x7A8BB0,     # CSound::CSound
        'sndd_orig': 0x7A8E20,     # CSound::~CSound
        'gcs_orig': 0x5BD650,      # CInfGame::GetCharacterSlot
        'gsh_orig': 0x599A50,      # CGameObjectArray::GetShare
        'mar_orig': 0x70BEE0,      # CGameSprite::Marshal
        'fch_orig': 0x7B5690,      # CTlkFileOverride::Fetch
        'rsh_orig': 0x599E70,      # CGameObjectArray::ReleaseShare
        'ssm_orig': 0x7A84F0,      # CNetwork::SendSpecificMessage
        'dtor_orig': 0x7FCC1A,     # CString_Destruct
        'new_orig': 0x7FC95B,
        'del_orig': 0x7FC984,
        # ours call targets
        'sndc_ours': ('map', '??0CSound@@QAE@XZ'),
        'sndd_ours': ('map', '??1CSound@@UAE@XZ'),
        'gcs_ours': ('map', '?GetCharacterSlot@CInfGame@@QAEHH@Z'),
        'gsh_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'mar_ours': ('map', '?Marshal@CGameSprite@@QAEXAAVCSavedGamePartyCreature@@E@Z'),
        'fch_ours': ('map', '?Fetch@CTlkFileOverride@@QAEEIAAUSTR_RES@@@Z'),
        'rsh_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'ssm_ours': ('map', '?SendSpecificMessage@CNetwork@@QAEEABVCString@@IEEPAXI@Z'),
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'new_ours': ('map', '??_U@YAPAXI@Z'),
        'del_ours': ('map', '??3@YAXPAXI@Z'),
        # ours-only inline_ok compiler shapes
        'ctordef_ours': ('map', '??0CString@@QAE@XZ'),
        'gso_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
        'gog_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'goa_ours': ('map', '?GetObjectArray@CInfGame@@QAEPAVCGameObjectArray@@XZ'),
        'gbs_ours': ('map', '?GetBaseStats@CGameSprite@@QAEPAVCCreatureFileHeader@@XZ'),
        'gln_ours': ('map', '?GetLength@CString@@QBEHXZ'),
        'ump_ours': ('map', 'iwd2r::UnmarshalPtr'),
        'mcpy_ours': ('import', 'memcpy'),
        'mfll_ours': ('import', 'memset'),
        # image constants: asserted live, never planted
        'gs4_orig': 0x851870,      # SHARED (4)
        'gs5_orig': 0x851871,      # DENIED (5)
        'gs0_orig': 0x85186C,      # SUCCESS (0)
        'gas_orig': 0x851873,      # THREAD_ASYNCH (0)
        'thr_orig': 0x8ABE0C,      # STATIC_MESSAGE_BUFFER_SIZE (0x4000)
        'ty_orig': 0x84CF9F,       # MSG_TYPE_PLAYERCHAR byte (0x50)
        'st_orig': 0x84CFA3,       # MSG_SUBTYPE_PLAYERCHAR_DEMAND_REPLY (100)
        'sga_orig': 0x85E664,      # SEND_GUARANTEED (0x200)
        'deadg_orig': 0x8C1758,    # dead D-global the exe inline-inits from
        'chitin_orig': 0x8CF6D8,   # g_pChitin
        'baldur_orig': 0x8CF6DC,   # g_pBaldurChitin
        'sga_ours': ('map', '?SEND_GUARANTEED@CNetwork@@2HB'),
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'baldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'staticbuf_ours': ('map', '?STATICBUFFER@@3PAEA'),
    },
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from pathlib import Path
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    heap = 0x13000000   # wire buffer on the new arm
    bio = 0x13010000    # strRes.szText data (len dword at bio-8)
    mblk = 0x13020000   # exe Marshal-block fixture (zeroed)
    junk = 0xA5A50001   # stub dword at struct+0, SAME literal both sides

    BLK_PTR[0] = BLK_LO
    # Identical allocation order both sides -> identical blob addresses.
    this = blk_alloc(CASE['this_size'])
    sendto = blk_alloc(4)   # CString& home ('ref'): pushed address
    slot = blk_alloc(4)
    flag = blk_alloc(4)
    chit = blk_alloc(0x1100)   # covers cNetwork embed at +0x952
    game = blk_alloc(0x3800)   # covers m_cObjectArray at +0x372C
    sprite = blk_alloc(0xE00)  # exe bio strref at +0x744; ours at +0xD98

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('sSendTo', sendto, 4, 'ref'), ('slot', slot, 4, 'val'),
                 ('flag', flag, 4, 'val')])

    # Fresh unicorn pages are zero; right for the mblk fixture (the exe
    # copies csize bytes of zeros into the wire) and scratch pages.
    # One flat scratch region: the Fetch contract reads the length dword at
    # pRes-8, so bio's page must extend below bio itself (a standalone map at
    # bio would leave bio-8 unmapped).
    m.uc.mem_map(heap, bio + 0x1000 - heap)          # 0x13000000..0x13011000
    m.uc.mem_map(mblk, 0x8000)   # heap-set csize 0x4200 must fit

    # -- image constants (asserted, never planted) ------------------------
    if side == 'orig':
        assert m.uc.mem_read(addrs['gs4_orig'], 1) == b'\x04'   # SHARED
        assert m.uc.mem_read(addrs['gs5_orig'], 1) == b'\x05'   # DENIED
        assert m.uc.mem_read(addrs['gs0_orig'], 1) == b'\x00'   # SUCCESS
        assert m.uc.mem_read(addrs['gas_orig'], 1) == b'\x00'   # THREAD_ASYNCH
        assert m.uc.mem_read(addrs['thr_orig'], 4) == \
            struct.pack('<I', 0x4000)   # STATIC_MESSAGE_BUFFER_SIZE
        assert m.uc.mem_read(addrs['ty_orig'], 1) == b'\x50'    # type 0x50
        assert m.uc.mem_read(addrs['st_orig'], 1) == b'\x64'    # subtype 100
        assert m.uc.mem_read(addrs['sga_orig'], 4) == \
            struct.pack('<I', 0x200)    # SEND_GUARANTEED
        assert m.uc.mem_read(addrs['deadg_orig'], 4) != b'\x00' * 4
    else:
        assert m.uc.mem_read(addrs['sga_ours'], 4) == \
            struct.pack('<I', 0x200)    # ours: same flag dword
        # ours live layout asserts -- drift must fail loudly, never
        # silently miss a plant (c42fa60 pattern).
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        assert layout.our_offsets(pdb, 'CChitin')['cNetwork'][0] == 0x952
        net = layout.our_offsets(pdb, 'CNetwork')
        assert net['m_bConnectionEstablished'][0] == 0x6E0
        assert layout.our_offsets(
            pdb, 'CBaldurChitin')['m_pObjectGame'][0] == 0x1C54
        gs = layout.our_offsets(pdb, 'CGameSprite')
        # m_baseStats moves with the CGameSprite hierarchy (0x5FC before
        # #249 packed CAIObjectType, 0x5B0 after): read it live and pin only
        # the CCreatureFileHeader-relative part, which must not drift.
        ours_bs = gs['m_baseStats'][0]
        ours_bio = layout.nested_offset(pdb, 'CGameSprite',
                                        ('m_baseStats', 'm_biography'))
        assert ours_bio == ours_bs + 0x1A0, hex(ours_bio)
        tbl = layout.load_pdb_types(pdb)
        ti = layout._pick_full_record(tbl, 'CSavedGamePartyCreature', None,
                                      lambda _m: None)
        assert tbl['types'][str(ti)]['sizeof'] == 0x340  # exe's rep stosd 0xd0

    # -- plants ------------------------------------------------------------
    m.set_arg('slot', 0, struct.pack('<I', inp['slot']))
    m.set_arg('flag', 0, struct.pack('<I', inp['bchar']))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chit))
    m.uc.mem_write(addrs['baldur_' + side], struct.pack('<I', chit))
    m.uc.mem_write(chit + 0x1C54, struct.pack('<I', game))
    if side == 'orig':
        # exe tests the session byte directly at chitin+0x1032
        m.uc.mem_write(chit + 0x1032, struct.pack('<B', inp['open']))
        m.uc.mem_write(sprite + 0x744, struct.pack('<I', inp['strref']))
        m.uc.mem_write(0x8D8FE4, b'\x00' * 32)
    else:
        # ours reads it through m_bConnectionEstablished (stubbed here);
        # plant the same byte at the ours-effective address for symmetry.
        # The bio strref sits at the sprite-level nested offset
        # m_baseStats + CCreatureFileHeader::m_biography(0x1A0), both read
        # live above.
        m.uc.mem_write(chit + 0x952 + 0x6E0, struct.pack('<B', inp['open']))
        m.uc.mem_write(sprite + ours_bio, struct.pack('<I', inp['strref']))
        m.uc.mem_write(addrs['staticbuf_ours'], b'\x00' * 32)
    # strRes fixture: len header at bio-8 feeds the exe's real GetLength
    # read; ours' GetLength stub returns the same value per set.
    m.uc.mem_write(bio - 8, struct.pack('<i', inp['biolen']))
    m.uc.mem_write(bio, b'GENIUS!')

    # -- stubs -------------------------------------------------------------
    m.add_stub({'name': 'CSound::CSound', 'kind': 'code',
                'addr': addrs['sndc_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CSound::~CSound', 'kind': 'code',
                'addr': addrs['sndd_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CInfGame::GetCharacterSlot', 'kind': 'code',
                'addr': addrs['gcs_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, None],
                'default': {'ret': inp['charid']}})
    m.add_stub({'name': 'CGameObjectArray::GetShare', 'kind': 'code',
                'addr': addrs['gsh_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                # flags byte-identical on both sides; the out param home is
                # a caller stack local both sides
                'arg_masks': [None, None, 0xFF, None, None],
                'rets': list(inp['share']),
                'rets_writes': [[(2, [sprite])]] * len(inp['share'])})
    m.add_stub({'name': 'CGameSprite::Marshal', 'kind': 'code',
                'addr': addrs['mar_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [None, None, None],
                # struct+0 junk / +4 (exe marshal block, ours handle 0) /
                # +8 m_creatureSize; the pDest home is a stack local
                'rets_writes': [[(0, [junk, mblk if side == 'orig' else 0,
                                      inp['csize']])]],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CTlkFileOverride::Fetch', 'kind': 'code',
                'addr': addrs['fch_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                # receiver drift (baldur+0x1D06 vs +0x1D2C) masked
                'arg_masks': [0, None, None],
                'rets': [inp['fetch']],
                'rets_writes': [[(1, [bio])]] if inp['fetch'] else []})
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['rsh_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, 0xFF, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CNetwork::SendSpecificMessage', 'kind': 'code',
                'addr': addrs['ssm_' + side], 'conv': 'thiscall',
                'nargs': 6, 'pop': 24,
                # receiver chitin+0x952, sSendTo = the shared ref home,
                # flags/type/subtype/size compared full width; buffer ptr
                # masked (per-image static addrs -- waiver 5)
                'arg_masks': [None, None, None, None, None, 0, None],
                'default': {'ret': 1}})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['dtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}, 'inline_ok': True})
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['new_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0,
                # alloc size compared -- THE d4949ee64 observable
                'arg_masks': [None], 'rets': list(inp['newrets']),
                'default': {'ret': heap}})
    m.add_stub({'name': 'operator delete', 'kind': 'code',
                'addr': addrs['del_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': 0}, 'inline_ok': True})
    if side == 'ours':
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': addrs['ctordef_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': 0}, 'inline_ok': True})
        m.add_stub({'name': 'CNetwork::GetSessionOpen', 'kind': 'code',
                    'addr': addrs['gso_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': inp['open']}, 'inline_ok': True})
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['gog_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': game}, 'inline_ok': True})
        m.add_stub({'name': 'CInfGame::GetObjectArray', 'kind': 'code',
                    'addr': addrs['goa_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': game + 0x372C}, 'inline_ok': True})
        m.add_stub({'name': 'CGameSprite::GetBaseStats', 'kind': 'code',
                    'addr': addrs['gbs_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': sprite + ours_bs}, 'inline_ok': True})
        m.add_stub({'name': 'CString::GetLength', 'kind': 'code',
                    'addr': addrs['gln_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': inp['biolen'] if inp['fetch'] else 0},
                    'inline_ok': True})
        m.add_stub({'name': 'iwd2r::UnmarshalPtr', 'kind': 'code',
                    'addr': addrs['ump_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'arg_masks': [None],
                    'default': {'ret': 0}, 'inline_ok': True})
        # exe copies the payload inline (rep movsd/movsb); ours goes
        # through the vcruntime140 IAT
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['mcpy_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
        m.add_stub({'name': 'memset', 'kind': 'iat',
                    'addr': addrs['mfll_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'fill',
                    'inline_ok': True})
    return m


W = dict(open=1, bchar=1, slot=2, charid=2, csize=0x10, share=[0],
         fetch=1, biolen=7, newrets=[0x13000000], strref=0x1234)

SETS = {
    # full reply: dwSize = 0x347 + 0x10 + 7 = 0x35e, static buffer
    'full': dict(W),
    # session closed: CSound pair only, ret FALSE, no SSM
    'closed': dict(W, open=0),
    # bSendCharInfo FALSE: 3-byte reply, no share/marshal/fetch
    'empty': dict(W, bchar=0),
    # GetShare fails (1): flag forced 0, 3-byte reply, no release
    'deny': dict(W, share=[1]),
    # GetShare spins twice (4, 5) then succeeds
    'retry': dict(W, share=[4, 5, 0]),
    # Fetch misses: no bio len/text, dwSize = 0x357
    'fetchfail': dict(W, fetch=0),
    # csize 0x4200 -> dwSize 0x454e > 0x4000: operator new arm
    'heap': dict(W, csize=0x4200),
    # operator new returns NULL: ret FALSE after the alloc attempt
    'allocfail': dict(W, csize=0x4200, newrets=[0]),
}
