"""0x43DD20 CBaldurMessage::SendCharacterUpdate(nArg1, nObject) -> BOOLEAN.

The MP character-update sender (survey 227; the caller is 0x43DC40
OnDemandCharacterUpdate, call at 0x43DCDA; ours src side: CMessage.cpp
SendCharacterUpdate, evidence docs/evidence/43DD20.md).  Both sides:

    game = [g_pBaldurChitin]->m_pObjectGame;
    retry GetDeny(&array, nObject, THREAD_ASYNCH, &pSprite, INFINITE)
        while SHARED/DENIED;
    any other non-SUCCESS result -> return FALSE;   (no ReleaseDeny)
    size    = pSprite->m_timedEffectList.Marshal(&pEffects, 1, FALSE);
    payload = size + 8;
    buf     = payload > STATIC_MESSAGE_BUFFER_SIZE ? new payload
                                                   : STATICBUFFER;
    buf[0]  = pSprite->m_remotePlayerID;
    buf[4]  = pSprite->m_remoteObjectID;
    copy pEffects[0..size) to buf+8;        (exe: unconditional rep
                                              movsd/movsb -- zero iterations
                                              when size == 0; ours: memcpy
                                              IAT thunk guarded by
                                              size != 0 -- the KNOWN
                                              pEffects NULL-init deviation:
                                              ours pre-inits pEffects to
                                              NULL so the empty list cannot
                                              delete garbage, the exe
                                              deletes an uninitialised
                                              local there)
    delete pEffects;                        (the marshal buffer, always --
                                              STATICBUFFER itself is freed
                                              only after the send)
    ReleaseDeny(&array, nObject, THREAD_ASYNCH, INFINITE);
    CNetwork::SendSpecificMessage(sPlayerName, SEND_GUARANTEED, 80, 102,
                                  buf, payload);
    if buf != STATICBUFFER: delete buf;     (undriven: needs size+8 >
                                              0x4000 -- every driven
                                              marshal size is <= 0x50, so
                                              both sides' allocator arms
                                              never run and need no
                                              stubs, c431ca0 precedent)
    return TRUE.

Struct-size divergence (the KNOWN exe family -- do NOT change layouts,
masked, values planted per side so the WIRE bytes are identical):
  - exe inlines [g_pBaldurChitin]+0x1C54 and game+0x372c (the object
    array); ours calls GetObjectGame + CInfGame::GetObjectArray -- both
    stubbed inline_ok with the EXE's receiver value scripted, so GetDeny /
    ReleaseDeny receivers COMPARE instead of being masked.
  - Marshal receiver: exe sprite+0x5526 vs ours sprite+0x4C24 (masked).
  - header reads: exe sprite+0x62 / +0x66 vs ours +0x6C / +0x70 (masked --
    masked by planting; the fixture plants the SAME DWORDs at BOTH sides'
    offsets so the copied header bytes compare).
Stale-upper-bits compiler shape: ours pushes the GetDeny threadType with
`mov cl, [THREAD_ASYNCH]` (upper 24 bits of ecx are the game pointer left
by the GetObjectArray call) while the exe zeroes edx first -- the callee
reads only the low byte, so the slot value is masked and the byte itself
is pinned by asserting both sides' image constants.

Stub plan -- identical stub NAME per side so the recorded call streams
compare.  RECORDED (the semantic observables):
  CGameObjectArray::GetDeny: (nObject, threadType, &ppObject, INFINITE);
    nObject, dwMilliseconds and the receiver (game+0x372c, see above)
    compared; ppObject masked (exe &frame local vs ours the REUSED arg2
    slot -- both sides receive the sprite through the stub's write);
    threadType masked (stale-upper-bits, above); 'rets' per set drives
    the retry/fail arms.
  CGameEffectList::Marshal: receiver masked (struct divergence); &ppEffects
    masked (per-side frame); version 1 and permanentOnly 0 pinned; writes
    the marshal blob through &ppEffects (both sides), ret scripted = the
    set's marshal size.
  CGameObjectArray::ReleaseDeny: everything compared (nObject, clean
    threadType byte both sides here, INFINITE, receiver).
  CNetwork::SendSpecificMessage: c431ca0 mask shape -- receiver
    chitin+0x952, SEND_GUARANTEED, type 80, subtype 102 and dwSize
    compared; the const CString& arg is the fixture arg1 PASSED THROUGH by
    both sides (same planted strb address, no mask needed) and only the
    buffer pointer masked (per-side static-buffer RVA).
Inline_ok mechanical stubs (hidden from both streams):
  ours-only: CBaldurChitin::GetObjectGame and CInfGame::GetObjectArray
    (exe inlines both -- c4361d0 GetSessionOpen pattern; the scripted
    GetObjectArray ret carries the exe's game+0x372c receiver), the
    vcruntime140 IAT memcpy (ours' marshal-block copy, size != 0 sets
    only -- ours SKIPS the call when size == 0 while the exe's rep movsd
    runs zero iterations inline; the copy lands in the watched window on
    both sides), operator delete 0xB96EC3 for the marshal buffer (exe
    calls its operator delete 0x7FC984 for the same buffer -- allocator
    names/shapes differ per side, ret-only, no 'free': the exe's
    empty-set arg is an UNINITIALISED local, the deviation above).
  exe-only: operator delete 0x7FC984 (same marshal-buffer free, inline_ok
    so the per-side allocator-name divergence stays out of the streams).
Never reached (no stubs): both sides' operator new arms (heap buffer,
size+8 > 0x4000), ours' scalar-size delete 0xB96033 (heap arm only), the
post-send buffer free (same heap arm).

Image watch 'wxbuf' (0x60 bytes = max driven payload 0x58): exe 0x8D8FE4
vs ours ?STATICBUFFER@@3PAEA (map-level public; map-resolved, relink-stable,
never a literal).  Both windows zero-planted in build()
(ours' STATICBUFFER carries unrelated linker bytes at rest; sets shorter
than the window compare unwritten tail bytes).  The marshal source blob is
planted with the same deterministic pattern on both sides so the copied
payload bytes compare through the watch.

Image constants (asserted live, never planted): exe SHARED/DENIED/SUCCESS/
THREAD_ASYNCH bytes at 0x851870/71/6C/73, SSM type byte 0x84CF9F = 80,
subtype byte 0x84CFA5 = 102, SEND_GUARANTEED dword 0x85E664 = 0x200;
ours' SHARED@CGameObjectArray / DENIED / SUCCESS / THREAD_ASYNCH static
members and SEND_GUARANTEED@CNetwork read at their map symbols and
asserted to the same protocol values.

Expected verdicts: every reaching set writes the watched window at
per-side RVAs with IDENTICAL bytes (header + copied marshal pattern), and
the recorded streams reduce to [GetDeny, Marshal, ReleaseDeny,
SendSpecificMessage] (a prefix of just [GetDeny] for the deny-fail bail).
Copy event granularity differs on the image lane (exe rep movsd/movsb vs
ours' single memcpy block -- the copied BYTES are what the watch
compares), so all sets land EQUAL(state), the c431ca0 precedent.
"""

import struct

EXE_SHARED = 0x851870
EXE_DENIED = 0x851871
EXE_SUCCESS = 0x85186C
EXE_ASYNCH = 0x851873
EXE_SSM_TYPE = 0x84CF9F        # byte: 80 (PLAYERCHAR)
EXE_SSM_SUBTYPE = 0x84CFA5     # byte: 102 (PLAYERCHAR_UPDATE... 0x66)
EXE_SGA = 0x85E664             # dword: SEND_GUARANTEED = 0x200
EXE_G_CHITIN = 0x8CF6D8        # g_pChitin
EXE_G_BALDUR = 0x8CF6DC        # g_pBaldurChitin
EXE_CH_GAME = 0x1C54           # CBaldurChitin::m_pObjectGame
EXE_ARR_REL = 0x372C           # exe: CInfGame -> CGameObjectArray (inline)
EXE_GETDENY = 0x599C70
EXE_MARSHAL = 0x4C0A30
EXE_RELEASE = 0x59A010
EXE_SSM = 0x7A84F0
EXE_DELETE = 0x7FC984          # exe operator delete (marshal buffer)

CASE = {
    'name': 'CBaldurMessage::SendCharacterUpdate',
    'short': 'send character update: deny-guard, effect marshal, '
             'static-buffer payload, guaranteed send',
    'exe': 0x43DD20,
    'ours': ('map', '?SendCharacterUpdate@CBaldurMessage@@QAEEABVCString@@H@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x10,           # never dereferenced by either side
    'members': (),
    'field_mapped': False,
    'returns': 'u8',             # BOOLEAN: mov al,1 / xor al,al both sides
    'image': [{'name': 'wxbuf', 'orig': 0x8D8FE4,
               'ours': ('map', '?STATICBUFFER@@3PAEA'), 'size': 0x60}],
    'extra': {
        'chitin_orig': EXE_G_CHITIN,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'baldur_orig': EXE_G_BALDUR,
        'baldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'getobj_ours': ('map',
                        '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'getarr_ours': ('map',
                        '?GetObjectArray@CInfGame@@QAEPAVCGameObjectArray@@XZ'),
        'deny_orig': EXE_GETDENY,
        'deny_ours': ('map',
                      '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'marshal_orig': EXE_MARSHAL,
        'marshal_ours': ('map', '?Marshal@CGameEffectList@@QAEIPAPAEEH@Z'),
        'release_orig': EXE_RELEASE,
        'release_ours': ('map',
                         '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'ssm_orig': EXE_SSM,
        'ssm_ours': ('map',
                     '?SendSpecificMessage@CNetwork@@QAEEABVCString@@IEEPAXI@Z'),
        # ours-only mechanical calls (exe runs these inline / has none)
        'memcpyiat_ours': ('import', 'memcpy'),
        'delarr_ours': ('map', '??_V@YAXPAX@Z'),   # delete[] the marshal buf
        'del_orig': EXE_DELETE,                    # exe's same-buffer free
        # image constants: asserted live, never planted
        'shared_orig': EXE_SHARED,
        'shared_ours': ('map', '?SHARED@CGameObjectArray@@2EB'),
        'denied_orig': EXE_DENIED,
        'denied_ours': ('map', '?DENIED@CGameObjectArray@@2EB'),
        'success_orig': EXE_SUCCESS,
        'success_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'asynch_orig': EXE_ASYNCH,
        'asynch_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
        'ty_orig': EXE_SSM_TYPE,
        'st_orig': EXE_SSM_SUBTYPE,
        'sga_orig': EXE_SGA,
        'sga_ours': ('map', '?SEND_GUARANTEED@CNetwork@@2HB'),
        'staticbuf_ours': ('map', '?STATICBUFFER@@3PAEA'),
    },
}

MARSHAL_PAT = bytes((i * 7 + 0x13) & 0xFF for i in range(0x100))
PID = 0x0000ABCD               # m_remotePlayerID (both sides' offsets)
OID = 0x00001234               # m_remoteObjectID (both sides' offsets)

W = dict(msize=0x50)
SETS = {
    # happy path: no deny retry, non-empty marshal block
    'update':       dict(W),
    # deny returned SHARED once, then SUCCESS: one retry iteration
    'retry-shared': dict(W, deny=[4, 0]),
    # deny returned DENIED once, then SUCCESS: one retry iteration
    'retry-denied': dict(W, deny=[5, 0]),
    # empty marshal block: 8-byte header payload only (the pEffects
    # NULL-init deviation -- ours skips the copy, exe copies 0 bytes)
    'empty':        dict(W, msize=0),
    # deny fail: a result that is neither SUCCESS/SHARED/DENIED -> FALSE,
    # no ReleaseDeny, no send
    'deny-fail':    dict(W, deny=[3]),
}


def build(side, inp, pe, addrs, ctx):
    from pathlib import Path
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    deny_rets = list(inp.get('deny', [0]))

    BLK_PTR[0] = BLK_LO
    # identical allocation order both sides -> identical blob addresses.
    # Blobs are kept MINIMAL: every callee here is stubbed, so receiver
    # values (game+0x372c, chitin+0x952, sprite+0x5526/+0x4c24) are only
    # COMPARED, never dereferenced -- only the real reads need mapping
    # (baldur+0x1c54, sprite headers, the marshal source block).
    this = blk_alloc(CASE['this_size'])
    b_name = blk_alloc(4)
    b_obj = blk_alloc(4)
    baldur = blk_alloc(0x1D00)   # spans the real read m_pObjectGame +0x1c54
    chit = blk_alloc(0x10)       # g_pChitin slot value only (SSM stubbed)
    game = blk_alloc(0x10)       # game VALUE only (array receivers stubbed)
    sprite = blk_alloc(0x80)     # spans the real header reads exe +0x66 /
                                 # ours +0x70
    mblob = blk_alloc(0x100)     # marshal source, copied to buf+8
    strb = blk_alloc(0x20)       # arg1 target (never dereferenced)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('name', b_name, 4, 'val'), ('obj', b_obj, 4, 'val')])

    # -- image constants (asserted, never planted; exe-verified literals:
    # the result enum table sits at 0x85186C = 00 01 02 03 04 05 06 and the
    # thread-type table at 0x851873 = 00 01 02, so SUCCESS/SHARED/DENIED/
    # THREAD_ASYNCH are 0/4/5/0; type 0x50, subtype 0x66, SGA 0x200,
    # static-buffer gate 0x4000 at 0x8ABE0C)
    for suffix, want in (('shared', 4), ('denied', 5), ('success', 0),
                         ('asynch', 0)):
        got_o = m.uc.mem_read(addrs[suffix + '_' + side], 1)[0]
        assert got_o == want, (suffix, side, got_o)
        if side == 'orig':
            got_e = m.uc.mem_read(addrs[suffix + '_orig'], 1)[0]
            assert got_e == want, (suffix, got_e)
    if side == 'orig':
        assert m.uc.mem_read(addrs['ty_orig'], 1)[0] == 0x50   # type 80
        assert m.uc.mem_read(addrs['st_orig'], 1)[0] == 0x66   # subtype 102
        assert m.uc.mem_read(addrs['sga_orig'], 4) == \
            struct.pack('<I', 0x200)                            # SEND_GUARANTEED
        assert m.uc.mem_read(0x8ABE0C, 4) == \
            struct.pack('<I', 0x4000)                           # alloc gate
    else:
        assert m.uc.mem_read(addrs['sga_ours'], 4) == \
            struct.pack('<I', 0x200)
        # exe-vs-ours offsets verified live (never literal on ours' side)
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        bc = layout.our_offsets(pdb, 'CBaldurChitin')
        assert bc['m_pObjectGame'][0] == EXE_CH_GAME

    # -- plants ------------------------------------------------------------
    m.set_arg('name', 0, struct.pack('<I', strb))   # passthrough arg1
    m.set_arg('obj', 0, struct.pack('<I', 0x2A))    # nObject
    m.uc.mem_write(baldur + EXE_CH_GAME, struct.pack('<I', game))
    m.uc.mem_write(addrs['baldur_' + side], struct.pack('<I', baldur))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chit))
    # header source dwords at BOTH sides' offsets (wire-identical bytes)
    # one side's pair only: after the #246 packing ours' dwords at
    # 0x68/0x6C overlap the exe's 0x66 plant, so a both-sides plant
    # corrupts the earlier one (each side reads its own)
    spr_pid, spr_oid = ((0x62, 0x66) if side == 'orig' else (0x68, 0x6C))
    m.uc.mem_write(sprite + spr_pid, struct.pack('<I', PID))  # playerID
    m.uc.mem_write(sprite + spr_oid, struct.pack('<I', OID))  # objectID
    # the marshal source pattern (copied to buf+8 and watch-compared)
    m.uc.mem_write(mblob, MARSHAL_PAT)
    # zero the watched static-buffer windows BEFORE the run (ours'
    # STATICBUFFER carries linker bytes at rest)
    if side == 'orig':
        m.uc.mem_write(0x8D8FE4, b'\x00' * 0x60)
    else:
        m.uc.mem_write(addrs['staticbuf_ours'], b'\x00' * 0x60)

    # -- stubs -------------------------------------------------------------
    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    if side == 'ours':
        # ours-only accessor chain -- the exe inlines [g_pBaldurChitin]
        # ->+0x1c54 and game+0x372c (c4361d0 GetSessionOpen pattern); the
        # scripted GetObjectArray ret carries the exe's receiver value so
        # GetDeny/ReleaseDeny receivers COMPARE
        stub('CBaldurChitin::GetObjectGame', addrs['getobj_ours'],
             'thiscall', 0, 0, default={'ret': game}, inline_ok=True)
        stub('CInfGame::GetObjectArray', addrs['getarr_ours'], 'thiscall',
             0, 0, default={'ret': game + EXE_ARR_REL}, inline_ok=True)
        # ours' marshal-block copy goes through the vcruntime140 IAT; the
        # exe inlines rep movsd/movsb (zero iterations when size == 0,
        # ours skips the call entirely -- inline_ok either way)
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpyiat_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
        # ours' marshal-buffer free (exe's own operator delete stubbed
        # below -- allocator shapes differ per side, both hidden)
        stub('operator delete[]', addrs['delarr_ours'], 'cdecl',
             1, 0, arg_masks=[0], default={'ret': 0}, inline_ok=True)
    else:
        # the exe's marshal-buffer free (its empty-set arg is the
        # UNINITIALISED local -- ret-only, arg masked, never compared;
        # NOT registered on the ours side: 0x7FC984 is inside ours' image
        # range and could collide with a real ours address)
        stub('operator delete', addrs['del_orig'], 'cdecl',
             1, 0, arg_masks=[0], default={'ret': 0}, inline_ok=True)

    # THE recorded call chain -- identical names both sides:
    # GetDeny -> Marshal -> ReleaseDeny -> SendSpecificMessage
    stub('CGameObjectArray::GetDeny', addrs['deny_' + side], 'thiscall',
         4, 16,
         arg_masks=[None, None, 0, 0, None],  # threadNum upper-24 dead (exe
                                              # GetDeny reads only bl,
                                              # 0x599C8D test bl,bl; ours'
                                              # BYTE-param push carries stale
                                              # ecx -- ABI noise, low byte 0
                                              # both sides); ppObject per-side
                                              # frame
         default={'writes': [(2, [sprite])], 'ret': 0},
         rets=deny_rets)
    stub('CGameEffectList::Marshal', addrs['marshal_' + side], 'thiscall',
         3, 12,
         arg_masks=[0, 0, None, None],    # receiver struct-divergent,
                                          # &ppEffects per-side frame
         default={'writes': [(0, [mblob])], 'ret': inp['msize']})
    stub('CGameObjectArray::ReleaseDeny', addrs['release_' + side],
         'thiscall', 3, 12,
         arg_masks=[None, None, None, None],      # all compared
         default={'ret': 0})
    stub('CNetwork::SendSpecificMessage', addrs['ssm_' + side], 'thiscall',
         6, 24,
         arg_masks=[None, None, None, None, None, 0, None],  # buf ptr
         default={'ret': 1})
    return m
