"""Case 0x5752E0: CProjectileArea850384::AIUpdate (exe) vs the port.

exe 0x5752E0 / ours ?AIUpdate@CProjectileArea850384@@UAEXXZ.  The
acid-fog family tick: Time Stop guard, `++m_nTicks % 100 == 1`
round, per-round source share + position refresh + source sprite
liveness check, dual area gather (GetAllInRange 0x46CD20 /
GetAllInRangeBack 0x46D590), struck-set insert + CreateSecondary
per gathered id, then the every-tick tail (source share again, dead
source -> RemoveSelf) and the unconditional source ReleaseShare.

Coverage note (set inserts): with an EMPTY gathered list the walk,
the VC6-inlined set::insert (0x575570 -> 0x55BE00), CreateSecondary
(slot 0x98) and RemoveSelf never execute -- the struck-set is the
unbridgeable VC6-_Tree vs MSVC std::set representation (c537010
G9 + c56fdc0/c56fe30/c57d4c0/c57c510 family), so this case pins
everything AROUND it: guard, tick counter, gather pair, share
lifecycle, vcall slots, the m_pos store and the tail.

Waivers:
1.  Container/inline boundaries are one-sided: exe-only inline_ok
    CPtrList ctor 0x40A110 (the `inRange` local, caller pushes 0xa;
    the exe then stores the 0x847B78 vptr inline at 0x57534f) and
    CPtrList dtor 0x7FB298 (0x5755c6); ours builds the same
    boundaries inline in the compat MFC shim (c576310 precedent).
2.  g_pBaldurChitin planted both sides (exe literal 0x8CF6DC, ours
    map symbol) with [baldur+0x1C54] = game blob.  The exe inlines
    every baldur->game reload (0x5752ee/0x5752fa/0x575357/...) and
    inlines GetObjectArray as `lea ecx,[game+0x372C]` (0x57537d/
    0x5755af/0x5755ea); ours natively calls its real one-line
    getters (CBaldurChitin::GetObjectGame reads m_pObjectGame at
    0x1C54, CInfGame::GetObjectArray returns &m_cObjectArray at
    0x372C -- static_assert-pinned) so no stub events on either
    side for these reads.
3.  Time Stop guard: game blob zeroed -> m_nTimeStop == 0 both
    sides (exe dword at game+0x4B40, 0x575308; ours reads its own
    CInfGame member inline), so the caster compare (exe +0x4B44 vs
    [this+0x5C]) is short-circuited away on both sides.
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
5.  The fake source sprite: sprvt planted with STUB_PAGE pseudo
    slots -- +0x1C GetPos, +0x4 GetObjectType -- identical both
    sides; GetPos hands back the cpt blob whose x/y the caller
    stores into m_pos (exe [esi+6], 0x575396); GetObjectType rets
    TYPE_SPRITE 0x31 (exe compares al against image byte 0x84C507,
    0x5753af/0x575609).  IsDead 0x5851D0 (cdecl) stubbed both
    sides, rets FALSE.
6.  The gathered list rides the gir/gib stub writes into the &list
    stack arg (gir stack slot 5 / gib stack slot 4): {vptr
    0x847B78, 0, 0, 0} -> inline GetHeadPosition returns NULL on
    both sides and the walk is skipped (waiver: stack traffic).
7.  m_nTicks and m_pos are field-mapped (exe +0x66E / +0x6 vs ours
    live-PDB offsets read in build()); set tick-99 plants m_nTicks
    = 99 so `++% 100` yields 0, the round is skipped (jne 0x5755cb)
    and only the tail runs -- covering the guard->tail-only path.
    The exe's VC6 set member region is never written, so the
    unbridgeable representation stays dormant.
8.  Exe SEH (fs:[0] push/pop at 0x5752e0) and ours' /GS cookie +
    SEH are TIB/stack traffic, exempt from the compare.

Fixture note: ours-side offsets (m_sourceId 0x72, m_pArea 0xEA,
m_posVertList 0x16, m_nRadius 0x2ae word, m_bCheckForNonSprites
0x300) are read live from the PDB and asserted against the
listing-confirmed values; the exe-side literals are frozen from the
exe 0x5752E0 listing (source id [esi+0x72] 0x575374/0x5755a0,
guard +0x4B40 0x575308, ticks +0x66E 0x575324, m_pos +0x6
0x575396, SUCCESS byte 0x85186C 0x575388).  (Ours' m_nTicks is
+0x666, inside the divergence tail -- field-mapped, never planted
as a literal.)

MEASURED (verbose): tick-first EQUAL(layout) writes orig=71
ours=84 (kept 3/3), calls 11/11 (GetShare, GetPos, GetObjectType,
IsDead, GetAllInRange, GetAllInRangeBack, ReleaseShare, GetShare,
GetObjectType, IsDead, ReleaseShare), icount 169/195, ret 0/0;
tick-99-tail-only EQUAL(layout) writes orig=23 ours=28 (kept 1/1),
calls 4/4 (GetShare, GetObjectType, IsDead, ReleaseShare), icount
73/91, ret 0/0.  Unreached by design on both sides (empty gather):
set insert 0x55BE00, CreateSecondary slot 0x98, RemoveSelf.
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
    'short': 'area tick: guard, empty gather, source share lifecycle',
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
    },
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, ESP0, STUB_PAGE, Machine, blk_alloc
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
    POSV = STUB_PAGE + 0x20     # CGameObject::GetPos pseudo slot
    GOTV = STUB_PAGE + 0x40     # CGameObject::GetObjectType pseudo slot
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    ticks = inp.get('ticks', 0)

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
    else:
        srcid_off = EXE_SRCID_OFF
        area_off = EXE_AREA_OFF
        vertpos_off = EXE_VERTPOS_OFF
        range_off = EXE_RANGE_OFF
        checkns_off = EXE_CHECKNS_OFF
        ticks_off = EXE_TICKS_OFF

    m.uc.mem_write(this + srcid_off, pack('<I', SOURCEID_V))
    m.uc.mem_write(this + area_off, pack('<I', AREA_V))
    m.uc.mem_write(this + vertpos_off, pack('<I', VERTPOS_V))
    m.uc.mem_write(this + range_off, pack('<H', RANGE_V))
    m.uc.mem_write(this + checkns_off, pack('<I', CHECKNS_V))
    if ticks:
        m.uc.mem_write(this + ticks_off, pack('<I', ticks))

    # fake source sprite vtable (waiver 5) + the CPoint GetPos returns
    m.uc.mem_write(spr + 0, pack('<I', sprvt))
    m.uc.mem_write(sprvt + 4, pack('<I', GOTV))
    m.uc.mem_write(sprvt + 0x1C, pack('<I', POSV))
    m.uc.mem_write(cpt, pack('<ii', POSX_V, POSY_V))

    # compared stub: GetShare -- takes the share on m_sourceId, hands
    # back the source sprite.  raw: array this, nId, &out, INFINITE;
    # the thread slot is masked ABOVE THE BYTE (waiver 4)
    m.add_stub({'name': 'CGameObjectArray::GetShare', 'kind': 'code',
                'addr': addrs['gs_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, 0, None, None],
                'default': {'writes': [(2, [spr])], 'ret': 0}})
    # compared stub: ReleaseShare -- raw: array this, nId, thread,
    # INFINITE
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['rs_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, None, None],
                'default': {'ret': 0}})
    # compared stub: IsDead (cdecl, caller pops the arg)
    m.add_stub({'name': 'IcewindMisc::IsDead', 'kind': 'code',
                'addr': addrs['dead_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': 0}})
    # compared stubs: the source sprite's virtual slots, planted at
    # STUB_PAGE pseudo-addrs identical on both sides (waiver 5)
    m.add_stub({'name': 'CGameObject::GetPos', 'kind': 'code',
                'addr': POSV, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': cpt}})
    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': GOTV, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0x31}})
    # compared stub: GetAllInRange -- delivers the EMPTY gathered list
    # via writes into the &found arg (raw slot 6 = stack arg 5).
    # raw: area(this), vertpos, &pos, &type, range, terrain, &found,
    # lineOfSight, checkNS
    list_writes = [EXE_LIST_VPTR, 0, 0, 0]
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

    assert cpt and game and baldur
    return m


SETS = {
    # m_nTicks 0 -> 1, % 100 == 1: guard + full round (empty gather) + tail
    'tick-first': dict(ticks=0),
    # m_nTicks 99 -> 100, % 100 != 1: guard + tick store, tail only
    'tick-99-tail-only': dict(ticks=99),
}
