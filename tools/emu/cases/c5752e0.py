"""Case 0x5752E0: CProjectileArea850384::AIUpdate (exe) vs the port.

exe 0x5752E0 / ours ?AIUpdate@CProjectileArea850384@@UAEXXZ.  The
acid-fog family tick: Time Stop guard, `++m_nTicks % 100 == 1`
round (source share, position refresh, source sprite liveness,
dual area gather GetAllInRange 0x46CD20 / GetAllInRangeBack
0x46D590, a walk over the gathered list -- source id skipped,
share, sprite test, ReleaseShare, struck-set probe, insert +
CreateSecondary slot 0x98 for an id not struck yet -- and the
source ReleaseShare), then the every-tick tail (source share
again, dead source -> RemoveSelf slot 0x74), the source
ReleaseShare and the list dtor.

Second read (2026-12-28): FOUND AND FIXED, src commit 0eee7e2cd.
A round whose source share fails returns at once in the exe
(0x575388 cmp al,[0x85186C] / 0x57538E jne 0x5753F3 -> list dtor
0x5753FB -> ret 0x575412); ours fell through into the every-tick
tail (a second GetShare, GetObjectType, IsDead and ReleaseShare,
or an early RemoveSelf).  Set round-share-denied was DIFF
(ours-only GetShare, GetObjectType, IsDead, ReleaseShare) and is
EQUAL now.

Coverage (UC_HOOK_BLOCK over 0x5752E0..0x5756B2): the 28 sets reach
all 52 block leaders of the exe listing; the old case (2 sets,
empty gather) reached 23.  The walk 0x57547F..0x57558E runs up to
four rounds per set and the exe's own set probe executes.

The struck set -- BLOCKED-LAYOUT (c537010 G9 family).  Exe: VC6
_Tree, 16 bytes at 0x65E (ctor 0x5750CD..0x575162: _Head +4,
_Multi +8, _Size +0xC; nodes 0x14 bytes {_Left, _Parent, _Right,
_Value +0xC, _Color +0x10 DWORD}) with the probe INLINED
(lower_bound 0x577D90 called at 0x575531, then the compares
0x575549..0x57556A) and insert 0x55BE00 only for an absent key.
Ours: MSVC std::set, 8 bytes (_Myhead +0, _Mysize +4; node key at
+0x10), the probe INSIDE the out-of-line _Tree::insert 0x4D22A0
(the pair's .second read at 0x6E8469).  So the set is ONE Python
model of the key list per side (seeded with the set input
`struck`): the exe's probe runs REAL code over a chain of black
model nodes between the NIL sentinel [0x8E28C8] and the head
(left = previous key, right = next key: lower_bound's signed
`jae` and left/right walk answer as on a real tree), and BOTH
inserts are inline_ok model stubs -- a new key gets a node planted
and the pair says inserted, a known key says already struck.  The
two insert records never pair (the exe calls insert only after its
probe said absent, ours always calls), so they are not compared.
NOT TESTED: the real insert code on both sides (allocation,
rebalancing, size counters), a real red-black shape, and ticks
after the first (one call = one tick: "struck in an earlier tick"
is the seed `struck`; within one call only repeats of the gathered
list are seen).

Mutation proofs: the exe's probe chain planted in reverse order
makes 3 sets DIFF (walk-repeat-in-list, walk-struck-several,
walk-negative-ids), so the real probe decides CreateSecondary;
without 0eee7e2cd round-share-denied is DIFF.

Waivers:
1.  Container/inline boundaries are one-sided (inline_ok): exe-only
    CPtrList ctor 0x40A110 (the `inRange` local, caller pushes 0xa;
    the exe then stores the 0x847B78 vptr inline at 0x57534f) and
    CPtrList dtor 0x7FB298 (0x5755c6); ours-only `operator delete`
    for the planted list nodes, freed by ours' inline compat dtor.
2.  g_pBaldurChitin planted both sides (exe literal 0x8CF6DC, ours
    map symbol) with [baldur+0x1C54] = game blob.  The exe inlines
    every baldur->game reload (0x5752ee/0x5752fa/0x575357/...) and
    inlines GetObjectArray as `lea ecx,[game+0x372C]` (0x57537d/
    0x5755af/0x5755ea); ours natively calls its real one-line
    getters (CBaldurChitin::GetObjectGame reads m_pObjectGame at
    0x1C54, CInfGame::GetObjectArray returns &m_cObjectArray at
    0x372C -- static_assert-pinned) so no stub events on either
    side for these reads.
3.  Time Stop guard: game blob zeroed -> m_nTimeStop == 0 on both
    sides for most sets (exe dword at game+0x4B40, 0x575308); the
    time-stop-* sets plant it (-1, 3) with the caster id and run
    the caster compare (exe +0x4B44 vs [this+0x5C]) for real:
    another caster -> frozen (0x57531E), own -> the round runs.
4.  Share constants cross-checked against BOTH images before the
    run: exe bytes at 0x85186C (SUCCESS) / 0x851873 (THREAD_ASYNCH)
    and ours' ?SUCCESS@CGameObjectArray@@2EB / ?THREAD_ASYNCH@@2EB
    bytes read from ours' built image -- all 0 -- so the GetShare
    stub rets 0 and both sides branch to the SUCCESS arm; nId,
    the array `this` (game+0x372C) and &out are compared raw.
    The GetShare thread slot is masked above the byte: ours' codegen
    `mov cl,[0xc58afb]; push ecx` (0x6bcc38/0x6bcc44) carries
    pre-call ECX garbage in the upper 24 bits while the exe pushes
    a clean edx (0x575379) -- the callee consumes a BYTE parameter,
    so the slot difference is codegen scheduling, not behavior, and
    the byte value itself is the cross-checked constant (0 both
    images).
5.  The source sprite: sprvt planted with STUB_PAGE pseudo slots --
    +0x1C GetPos, +0x4 GetObjectType -- identical both sides;
    GetPos hands back the cpt blob whose x/y the caller stores
    into m_pos (exe [esi+6], 0x575396); GetObjectType rets
    TYPE_SPRITE 0x31 (exe compares al against image byte 0x84C507,
    0x5753af/0x575609) or 0x15 for `srctype='other'`.  IsDead
    0x5851D0 (cdecl) stubbed both sides, rets the set's `dead`.
6.  The gathered list rides the gir/gib stub writes into the &list
    stack arg (gir stack slot 5 / gib stack slot 4): {vptr
    0x847B78, first node, last node, count} over planted nodes
    {next, prev, id}; the gathered objects carry a vtable whose
    +0x4 GetObjectType rets 0x31 or 0x15 (`others`).
7.  m_nTicks and m_pos are field-mapped (exe +0x66E / +0x6 vs ours
    live-PDB offsets read in build()).  The set's own size/head
    counters are not compared (the model owns them, see above).
8.  Exe SEH (fs:[0] push/pop at 0x5752e0) and ours' /GS cookie +
    SEH are TIB/stack traffic, exempt from the compare.
9.  The source id: ours reads it once (const LONG nSourceId); the exe
    loads it before either RemoveSelf as well (0x5753CA round arm,
    0x5755FB tail), so the ReleaseShare after RemoveSelf compares
    the same id on both sides (round-source-dead, tail-source-dead,
    tail-share-denied).

Fixture note: ours-side offsets (m_sourceId 0x72, m_pArea 0xEA,
m_posVertList 0x16, m_nRadius 0x2ae word, m_bCheckForNonSprites
0x300) are read live from the PDB and asserted against the
listing-confirmed values; the exe-side literals are frozen from the
exe 0x5752E0 listing (source id [esi+0x72] 0x575374/0x5755a0,
guard +0x4B40 0x575308, ticks +0x66E 0x575324, m_pos +0x6
0x575396, SUCCESS byte 0x85186C 0x575388).  (Ours' m_nTicks is
+0x666, inside the divergence tail -- field-mapped, never planted
as a literal.)

MEASURED (verbose, 28 sets EQUAL(layout)): round-share-denied
calls 1/1 (GetShare only), icount 60/76, kept write m_nTicks
0 -> 1 on both; walk-four-rounds calls 22/22 (source share, GetPos,
GetObjectType, IsDead, both gathers, then per round share /
GetObjectType / ReleaseShare with insert + CreateSecondary for the
two new sprites, source ReleaseShare, tail share / GetObjectType /
IsDead / ReleaseShare), kept 3/3 (m_nTicks 1, m_pos 273/546),
icount 375/410; time-stop-frozen calls 0/0, icount 28/37.
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (exe 0x5752E0 listing)
EXE_GIR = 0x46CD20
EXE_GIB = 0x46D590
EXE_LCT = 0x40A110
EXE_GS = 0x599A50
EXE_RS = 0x599E70
EXE_DEAD = 0x5851D0
EXE_ODL = 0x7FB298
EXE_LIST_VPTR = 0x847B78
EXE_SRCID_OFF = 0x72
EXE_AREA_OFF = 0xEA
EXE_VERTPOS_OFF = 0x16
EXE_RANGE_OFF = 0x2AE       # word
EXE_CHECKNS_OFF = 0x300
EXE_TICKS_OFF = 0x66E
EXE_POS_OFF = 0x6
AREA_V = 0x4000
VERTPOS_V = 0x777
RANGE_V = 0x1234
CHECKNS_V = 1
SOURCEID_V = 0x3211
POSX_V = 0x111
POSY_V = 0x222

CASE = {
    'name': 'CProjectileArea850384::AIUpdate',
    'short': 'area tick: guard, round, walk, struck set, tail',
    'exe': 0x5752E0,
    'ours': ('map', '?AIUpdate@CProjectileArea850384@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CProjectileArea850384',
    'this_size': 0x672,
    'members': ('m_nTicks', 'm_pos'),
    'field_mapped': True,
    'extra': {
        'gir_orig': EXE_GIR,
        'gir_ours': ('map',
                     '?GetAllInRange@CGameArea@@QAEXPAU__POSITION@@ABVCPoint@@'
                     'ABVCAIObjectType@@FPBEAAV?$CTypedPtrList@VCPtrList@@PAH@@'
                     'HH@Z'),
        'gib_orig': EXE_GIB,
        'gib_ours': ('map',
                     '?GetAllInRangeBack@CGameArea@@QAEXABVCPoint@@ABVCAIObject'
                     'Type@@FPBEAAV?$CTypedPtrList@VCPtrList@@PAH@@HHH@Z'),
        'gs_orig': EXE_GS,
        'gs_ours': ('map',
                    '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rs_orig': EXE_RS,
        'rs_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'dead_orig': EXE_DEAD,
        'dead_ours': ('map', '?IsDead@IcewindMisc@@SAEPAVCGameSprite@@@Z'),
        'baldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        # exe-only inline machinery (waiver 1)
        'lct_orig': EXE_LCT,
        'odl_orig': EXE_ODL,
        # ours-only inline machinery: the list dtor's node frees
        'del_ours': ('map', '??3@YAXPAXI@Z'),
        'ins_orig': 0x55BE00,
        'ins_ours': ('map',
                     '??$insert@$0A@$0A@@?$_Tree@V?$_Tset_traits@HU?$less@H@std@@'
                     'V?$allocator@H@2@$0A@@std@@@std@@QAE?AU?$pair@V?$_Tree_const_'
                     'iterator@V?$_Tree_val@U?$_Tree_simple_types@H@std@@@std@@@std'
                     '@@_N@1@ABH@Z'),
    },
    'returns': 'void',
}


def signed(v):
    v &= 0xFFFFFFFF
    return v - 0x100000000 if v & 0x80000000 else v


def keylist(struck):
    if struck is None:
        return []
    return list(struck) if isinstance(struck, (list, tuple)) else [struck]


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    # deterministic blobs, identical addresses both sides
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    # CInfGame: highest touched offset is the Time Stop pair at +0x4B44
    # (exe guard 0x575308; ours static_asserts m_nTimeStop == 0x4B40)
    game = blk_alloc(0x4C00)
    baldur = blk_alloc(0x1D40)
    spr = blk_alloc(0x20)
    sprvt = blk_alloc(0x40)
    cpt = blk_alloc(8)
    vt = blk_alloc(0xA0)       # this' vtable: RemoveSelf 0x74, CreateSecondary 0x98
    POSV = STUB_PAGE + 0x20    # CGameObject::GetPos pseudo slot
    GOTV = STUB_PAGE + 0x40    # CGameObject::GetObjectType pseudo slot: sprite
    GOTW = STUB_PAGE + 0x60    # CGameObject::GetObjectType pseudo slot: not a sprite
    RMVV = STUB_PAGE + 0x80    # RemoveSelf pseudo slot
    CREV = STUB_PAGE + 0xA0    # CreateSecondary pseudo slot
    niln = blk_alloc(0x20)     # VC6 NIL sentinel node (exe set)
    headx = blk_alloc(0x20)    # VC6 _Head node (exe set)
    headm = blk_alloc(0x20)    # MSVC _Myhead node (ours set)
    tvt_s = blk_alloc(0x40)    # target vtable: GetObjectType -> sprite
    tvt_o = blk_alloc(0x40)    # target vtable: GetObjectType -> not a sprite
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    ticks = inp.get('ticks', 0)

    ids = [i & 0xFFFFFFFF for i in inp.get('ids', ())]          # gathered list
    others = set(i & 0xFFFFFFFF for i in inp.get('others', ()))  # of those: not sprites
    rcs = list(inp.get('rcs', ()))         # per-call GetShare return codes, then 0
    struck = inp.get('struck')             # the one key already in the set, or None
    tobjs = {}                             # gathered id -> object GetShare hands back
    nodes = []
    for i in ids:
        tobjs[i] = blk_alloc(0x20)
        nodes.append(blk_alloc(0x10))

    # chitin->game plumbing (waiver 2)
    m.uc.mem_write(0x8CF6DC if side == 'orig' else addrs['baldur_ours'],
                   pack('<I', baldur))
    m.uc.mem_write(baldur + 0x1C54, pack('<I', game))

    # this blob: projectile fields (exe literals frozen, ours live-PDB
    # asserted against the listing)
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        cs = layout.our_offsets(pdb, 'CProjectileArea850384')
        srcid_off = cs['m_sourceId'][0]
        assert srcid_off == 0x72
        area_off = cs['m_pArea'][0]     # inherited: full-class offset
        assert area_off == 0xea
        vertpos_off = cs['m_posVertList'][0]
        assert vertpos_off == 0x16
        range_off = cs['m_nRadius'][0]
        assert range_off == 0x2ae
        checkns_off = cs['m_bCheckForNonSprites'][0]
        assert checkns_off == 0x300
        ticks_off = cs['m_nTicks'][0]   # past the divergent set member
        assert ticks_off > 0x650
        id_off = cs['m_id'][0]
        assert id_off == 0x5C
        setoff = cs['m_struckTargets'][0]
        gs = layout.our_offsets(pdb, 'CInfGame')
        tstop_off, caster_off = gs['m_nTimeStop'][0], gs['m_nTimeStopCaster'][0]
        assert (tstop_off, caster_off) == (0x4B40, 0x4B44)
    else:
        srcid_off = EXE_SRCID_OFF
        area_off = EXE_AREA_OFF
        vertpos_off = EXE_VERTPOS_OFF
        range_off = EXE_RANGE_OFF
        checkns_off = EXE_CHECKNS_OFF
        ticks_off = EXE_TICKS_OFF
        id_off = 0x5C
        setoff = 0x65E            # 16 bytes: _Head +4 (0x577D90 reads +4), _Multi +8, _Size +0xC
        tstop_off, caster_off = 0x4B40, 0x4B44

    m.uc.mem_write(this + srcid_off, pack('<I', SOURCEID_V))
    m.uc.mem_write(this + area_off, pack('<I', AREA_V))
    m.uc.mem_write(this + vertpos_off, pack('<I', VERTPOS_V))
    m.uc.mem_write(this + range_off, pack('<H', RANGE_V))
    m.uc.mem_write(this + checkns_off, pack('<I', CHECKNS_V))
    if ticks:
        m.uc.mem_write(this + ticks_off, pack('<I', ticks))
    if inp.get('id') is not None:
        m.uc.mem_write(this + id_off, pack('<I', inp['id']))
    if inp.get('tstop') is not None:
        m.uc.mem_write(game + tstop_off, pack('<i', inp['tstop']))
        m.uc.mem_write(game + caster_off, pack('<I', inp.get('caster', 0)))

    # fake source sprite vtable (waiver 5) + the CPoint GetPos returns
    m.uc.mem_write(spr + 0, pack('<I', sprvt))
    m.uc.mem_write(sprvt + 4, pack('<I', GOTV))
    m.uc.mem_write(sprvt + 0x1C, pack('<I', POSV))
    m.uc.mem_write(cpt, pack('<ii', POSX_V, POSY_V))
    if inp.get('srctype') == 'other':
        m.uc.mem_write(sprvt + 4, pack('<I', GOTW))

    # this' vtable: only the two slots the body calls
    m.uc.mem_write(vt + 0x74, pack('<I', RMVV))
    m.uc.mem_write(vt + 0x98, pack('<I', CREV))
    m.set_this(0, pack('<I', vt))

    # The struck set: one Python model per side holding the keys the set
    # contains (seeded with 'struck').  Exe (VC6 _Tree, 16 bytes at 0x65E,
    # ctor 0x5750CD..0x575162: _Head +4, _Multi +8, _Size +0xC; nodes
    # 0x14 bytes {_Left, _Parent, _Right, _Value +0xC, _Color +0x10
    # DWORD}): the model's keys are planted as a chain of black nodes
    # between the NIL sentinel [0x8E28C8] and the head, so the function's
    # own probe runs REAL code -- lower_bound 0x577D90 (root = [head+4],
    # signed `jae` on the key at +0xC, left +0 / right +8 until NIL) and
    # the compares at 0x575549..0x57556A.  Ours (MSVC _Tree, 8 bytes:
    # _Myhead +0, _Mysize +4): a constructed header; nothing reads it.
    model = sorted(signed(k) for k in keylist(struck))     # signed LONGs
    blocks = {}                       # key -> its node block, both sides alike
    for k in model:
        blocks[k] = blk_alloc(0x20)

    def plant_tree():
        chain = [blocks[k] for k in model]
        for i, k in enumerate(model):
            m.uc.mem_write(blocks[k], pack('<IIIi', niln,
                                           chain[i - 1] if i else headx,
                                           chain[i + 1] if i + 1 < len(chain) else niln,
                                           k) + pack('<I', 1))
        m.uc.mem_write(headx, pack('<III', chain[0] if chain else headx,
                                   chain[0] if chain else niln,
                                   chain[-1] if chain else headx) + pack('<II', 0, 0))
        m.uc.mem_write(this + setoff + 4, pack('<III', headx, 0, len(chain)))

    if side == 'orig':
        m.uc.mem_write(niln, pack('<III', 0, 0, niln) + pack('<I', 0) + pack('<I', 1))
        m.uc.mem_write(0x8E28C8, pack('<I', niln))
        plant_tree()
    else:
        m.uc.mem_write(headm, pack('<III', headm, headm, headm) + b'\x00\x01\x00\x00')
        m.uc.mem_write(this + setoff, pack('<II', headm, len(model)))

    # gathered objects and the list nodes the gather stubs hand back
    m.uc.mem_write(tvt_s + 4, pack('<I', GOTV))
    m.uc.mem_write(tvt_o + 4, pack('<I', GOTW))
    for i, o in tobjs.items():
        m.uc.mem_write(o, pack('<I', tvt_o if i in others else tvt_s))
    for k, n in enumerate(nodes):
        nxt = nodes[k + 1] if k + 1 < len(nodes) else 0
        m.uc.mem_write(n, pack('<III', nxt, 0, ids[k]))
    list_writes = [EXE_LIST_VPTR, nodes[0] if nodes else 0,
                   nodes[-1] if nodes else 0, len(nodes)]

    # compared stub: GetShare -- takes the share on the id, hands back the
    # source sprite, or the object of a gathered id.  raw: array this, nId,
    # &out, INFINITE; the thread slot is masked ABOVE THE BYTE (waiver 4).
    GS_MASKS = [None, None, 0, None, None]

    def gs_action(mm, raw):
        i = mm._retseq.get(addrs['gs_' + side], 0)
        mm._retseq[addrs['gs_' + side]] = i + 1
        n = raw[1] & 0xFFFFFFFF
        obj = spr if n == SOURCEID_V else tobjs.get(n, spr)
        mm.uc.mem_write(raw[3], pack('<I', obj))
        mm._rec_write(raw[3], 4, obj)
        return (rcs[i] if i < len(rcs) else 0), mm._rec_args({'arg_masks': GS_MASKS}, raw)

    m.add_stub({'name': 'CGameObjectArray::GetShare', 'kind': 'code',
                'addr': addrs['gs_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16, 'action': gs_action})
    # compared stub: ReleaseShare -- raw: array this, nId, thread, INFINITE
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['rs_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, None, None],
                'default': {'ret': 0}})
    # compared stub: IsDead (cdecl, caller pops the arg)
    m.add_stub({'name': 'IcewindMisc::IsDead', 'kind': 'code',
                'addr': addrs['dead_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': 1 if inp.get('dead') else 0}})
    # compared stubs: the source sprite's virtual slots, planted at
    # STUB_PAGE pseudo-addrs identical on both sides (waiver 5)
    m.add_stub({'name': 'CGameObject::GetPos', 'kind': 'code',
                'addr': POSV, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': cpt}})
    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': GOTV, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': 0x31}})
    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': GOTW, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': 0x15}})
    # compared stubs: this' RemoveSelf (slot 0x74) and CreateSecondary (0x98)
    m.add_stub({'name': 'CGameObject::RemoveSelf', 'kind': 'code',
                'addr': RMVV, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CProjectile::CreateSecondary', 'kind': 'code',
                'addr': CREV, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, None],
                'default': {'ret': 0}})
    # compared stub: GetAllInRange -- delivers the gathered list via writes
    # into the &found arg (raw slot 5 = stack arg 5).
    # raw: area(this), vertpos, &pos, &type, range, terrain, &found,
    # lineOfSight, checkNS
    m.add_stub({'name': 'CGameArea::GetAllInRange', 'kind': 'code',
                'addr': addrs['gir_' + side], 'conv': 'thiscall',
                'nargs': 8, 'pop': 32,
                'arg_masks': [None, None, 0, 0, None, 0, 0, None, None],
                'default': {'writes': [(5, list_writes)], 'ret': 0}})
    # compared stub: GetAllInRangeBack -- raw: area(this), &pos, &type,
    # range, terrain, &found (stack arg 4), 0, 0, checkNS
    m.add_stub({'name': 'CGameArea::GetAllInRangeBack', 'kind': 'code',
                'addr': addrs['gib_' + side], 'conv': 'thiscall',
                'nargs': 8, 'pop': 32,
                'arg_masks': [None, 0, 0, None, 0, 0, None, None, None],
                'default': {'writes': [(4, list_writes)], 'ret': 0}})

    if side == 'orig':
        # exe-only inline machinery (waiver 1)
        # CTypedPtrList ctor: caller pushes 0xa, callee `ret 4`
        m.add_stub({'name': 'CPtrList_Construct', 'kind': 'code',
                    'addr': addrs['lct_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                    'inline_ok': True,
                    'default': {'ret': 0}})
        m.add_stub({'name': 'CPtrList_Destruct', 'kind': 'code',
                    'addr': addrs['odl_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'inline_ok': True,
                    'default': {'ret': 0}})
    else:
        # the list dtor frees the planted list nodes
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs['del_ours'], 'conv': 'cdecl',
                    'nargs': 2, 'pop': 0, 'action': 'free',
                    'inline_ok': True})

    # The struck-set insert, modelled on BOTH sides (inline_ok: the two
    # records never pair -- the exe calls insert only after its own probe
    # said absent at 0x575568, ours always calls insert and reads the
    # pair's .second at 0x6E8469).  raw: set this, &pair (sret), &key.
    # A key the model does not hold is added -- the exe's probe tree gets
    # a node planted, so a later gather finds it -- and the pair says
    # inserted (1); a key the model holds says already struck (0).
    def ins_action(mm, raw):
        key = signed(struct.unpack('<I', mm.uc.mem_read(raw[2], 4))[0])
        new = key not in model
        if new:
            model.append(key)
            model.sort()
            blocks[key] = blk_alloc(0x20)
            if side == 'orig':
                plant_tree()
        mm.uc.mem_write(raw[1], pack('<II', blocks[key], 1 if new else 0))
        return raw[1], None

    m.add_stub({'name': 'std::set::insert', 'kind': 'code',
                'addr': addrs['ins_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'action': ins_action,
                'inline_ok': True})

    assert cpt and game and baldur
    return m


SETS = {
    # m_nTicks 0 -> 1, % 100 == 1: guard + full round (empty gather) + tail
    'tick-first': dict(ticks=0),
    # m_nTicks 99 -> 100, % 100 != 1: guard + tick store, tail only
    'tick-99-tail-only': dict(ticks=99),
    # Time Stop by another caster: frozen (exe 0x57531E), nothing runs
    # (ticks stay: the counter is after the guard)
    'time-stop-frozen': dict(ticks=0, tstop=3, caster=0x4444, id=0x5A5A),
    # Time Stop cast by this projectile: the round runs
    'time-stop-own': dict(ticks=0, tstop=3, caster=0x5A5A, id=0x5A5A),
    # Time Stop with another id, tail tick only: nothing runs
    'time-stop-frozen-tail-tick': dict(ticks=99, tstop=-1, caster=0, id=1),
    # round GetShare denied: exe 0x57538E leaves the round at once
    'round-share-denied': dict(ticks=0, rcs=[1]),
    # round GetShare gives an object that is not a sprite (no IsDead)
    'round-source-not-sprite': dict(ticks=0, srctype='other'),
    # round GetShare gives a dead sprite: RemoveSelf, ReleaseShare, return
    'round-source-dead': dict(ticks=0, dead=1),
    'round-source-dead-tick-101': dict(ticks=100, dead=1),
    # tail GetShare denied: RemoveSelf, then ReleaseShare anyway
    'tail-share-denied': dict(ticks=99, rcs=[1]),
    'tail-share-denied-negative-ticks': dict(ticks=0xFFFFFFFF, rcs=[1]),
    # tail: source not a sprite: no IsDead, ReleaseShare
    'tail-source-not-sprite': dict(ticks=99, srctype='other'),
    # tail: dead source: RemoveSelf, ReleaseShare
    'tail-source-dead': dict(ticks=99, dead=1),
    'tail-source-dead-tick-98': dict(ticks=98, dead=1),
    # ---- the walk (0x57547F..0x57558E): a gathered list with entries ----
    # only the source's own id: skipped before any call (0x575490)
    'walk-source-only': dict(ticks=0, ids=[0x3211]),
    'walk-source-only-twice': dict(ticks=0, ids=[0x3211, 0x3211]),
    # one new sprite: ReleaseShare, set probe, insert, CreateSecondary
    'walk-one-sprite': dict(ticks=0, ids=[0x1001]),
    # one object that is not a sprite: ReleaseShare only (0x5754DB)
    'walk-one-other': dict(ticks=0, ids=[0x1001], others=[0x1001]),
    # the gathered id's share is denied: release the source and return
    'walk-share-denied': dict(ticks=0, ids=[0x1001], rcs=[0, 1]),
    'walk-share-denied-second-round': dict(ticks=0, ids=[0x3211, 0x1002, 0x1001],
                                           rcs=[0, 1]),
    # four rounds: source id, new sprite, not a sprite, new sprite
    'walk-four-rounds': dict(ticks=0, ids=[0x3211, 0x1001, 0x1003, 0x1002],
                             others=[0x1003]),
    # already struck (the set holds the key): no CreateSecondary (0x57556A)
    'walk-already-struck': dict(ticks=0, ids=[0x1001, 0x1002], struck=0x1001),
    'walk-already-struck-only': dict(ticks=0, ids=[0x1001], struck=0x1001),
    # the key sits before and after the existing one in the tree walk
    'walk-key-below-struck': dict(ticks=0, ids=[0x0F00], struck=0x1001),
    'walk-key-above-struck': dict(ticks=0, ids=[0x1100], struck=0x1001),
    # the same sprites gathered twice: struck by the first pass, skipped
    # by the second (the probe finds what the first pass inserted)
    'walk-repeat-in-list': dict(ticks=0,
                                ids=[0x1001, 0x1002, 0x1001, 0x1003, 0x1002]),
    # three struck keys around two new ones (the probe walks the chain)
    'walk-struck-several': dict(ticks=0, struck=[0x0F00, 0x1001, 0x1100],
                                ids=[0x1001, 0x1005, 0x0F00, 0x1100, 0x0800]),
    # negative ids: LONG order in the probe (signed jae at 0x577DA7)
    'walk-negative-ids': dict(ticks=0, struck=[0xFFFFFFF0, 0x80000005],
                              ids=[0xFFFFFFEC, 0x80000005, 0xFFFFFFFF, 0x80000000]),
}
