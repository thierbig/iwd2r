"""Case 0x576150: CProjectileArea8507C8::Fire (exe) vs the port.

exe 0x576150 / ours ?Fire@CProjectileArea8507C8@@UAEXPAVCGameArea@@HHVCPoint@@HF@Z
(0x6cce50).  The launcher: null-area guard (test edi,edi 0x57615e),
m_sourceId/m_targetId/m_pArea stores (0x576166-0x576170), the
GetShare retry loop (SHARED 0x851870 / DENIED 0x851871 -> retry,
non-SUCCESS 0x85186C -> bail 0x5762f9), GetSourcePosition 0x52A640
(cdecl, add esp,0xC 0x5761db) into the origin local, the object-array
Add 0x59A0F0 of this (&m_id at +0x5C), the Add-failure arm (cache the
id in edi BEFORE delete 0x576208, delete this via vtable slot 0 with
flag 1 0x57620f, ReleaseShare the cached id 0x57621b, ret), the
success arm (DetermineHeight 0x529F40 this=projectile arg=pArea, the
LIST_FRONT byte push surviving as AddToArea arg4 0x576247, AddToArea
0x4C7BE0 pArea/&origin/height/LIST_FRONT, PlaySound 0x52A4E0 of the
fire resref 0x57627d), then the tail stores (m_posExactX +0x9C =
origin.x << RESOLUTION_INC via word 0x85EB66 0x57628a-0x57629e,
m_posExactY +0xA0 = ((origin.y << RES) << 2) / 3 via the 0x55555556
magic 0x576297-0x5762ae, m_targetPos +0xC8/+0xCC, m_pos +6/+0xA) and
the final source ReleaseShare 0x5762f2.  Callee pops 0x1C = the seven
stack slots of (area, src, tgt, tp.xy, height, type).

Waivers:
1.  PlaySound is stubbed whole on both sides (exe 0x52A4E0 vs ours
    out-of-line ?PlaySoundA -- VC10 did NOT inline it into Fire, the
    call rides ILT 0x40de18 at 0x6ccf74): the compared tuple is the
    4 stack args (resRef 2 dwords, loop, fireAndForget), all zero
    here (zeroed fire-sound members), so the sound-object internals
    (Stop 0x7AA910, the empty-ref gate 0x78AB40) never execute on
    either side.  Ours' symbol is PlaySoundA, the port's dodge of
    the Windows PlaySound macro.
2.  g_pBaldurChitin planted both sides (exe literal 0x8CF6DC, ours
    map symbol) with [baldur+0x1C54] = game blob; the exe inlines
    every baldur->game reload and GetObjectArray as
    `lea ecx,[game+0x372C]` (0x576177/0x5761d6/0x5762d5), ours
    natively calls its real one-line getters (c5752e0 waiver 2
    precedent; static_asserts pin m_pObjectGame 0x1C54 /
    m_cObjectArray 0x372C).
3.  The GetShare thread slot is compared RAW and observed clean:
    the exe pushes `xor edx,edx; mov dl,[0x851873]` 0x576183-0x576185
    and ours' compiled load pushed 0x00000000 in both sets' tuples
    (no dirty-ecx scheduling in this build, unlike c5752e0's
    AIUpdate).  The byte value itself is the cross-checked constant
    0 in both images (exe 0x851873, ours ?THREAD_ASYNCH@@2EB).
4.  Local-pointer args are masked (&origin for GetSourcePosition
    slot 1 / AddToArea slot 2, &pSource for GetShare slot 2): the
    two compilers place their locals at different addresses, so the
    raw pointer values can never match.  The origin write-through
    (ORIGX/ORIGY via the GetSourcePosition stub) is SAFE and lands
    in the slots the tail reads on both sides (deterministic ESP0),
    pinning m_pos/m_posExact through the final state.
5.  Field mapping: ours' written fields are PDB-read live and
    asserted exe-aligned (m_sourceId 0x72, m_targetId 0x76, m_pArea
    0xEA, m_posExactX 0x9C, m_posExactY 0xA0, m_targetPos 0xC8,
    m_pos 0x6); the exe-side literals are frozen from the 0x576150
    listing (stores 0x576166-0x576170, tail 0x5762b0-0x5762d3).
6.  The delete-this arm fires the vtable slot 0 vcall: both sides
    get [this] = vt blob and [vt] = a STUB_PAGE pseudo deleting-dtor
    (thiscall, flag arg, void ret), identical addresses (an
    unplanted per-side slot is the FETCH_UNMAPPED lesson).  The
    compared tuple is (this, 1); the real destructor bodies are out
    of scope for Fire.
7.  The pSource out-param is left UNWRITTEN on both sides: it is
    fetched and never consumed (evidence NOTE), and on the exe side
    the pSource local ALIASES the dead arg1 stack slot
    (`lea ecx,[esp+0x20]` at 0x576186 with delta 0x1C -> entry+4,
    the pArea slot) -- a write-through there would clobber the
    compared pArea arg on the exe side only, which is exactly what
    the first run showed (DetermineHeight arg = the spr block
    address vs ours 0x4000, r14-run2).  ours' pSource is an
    ordinary local below the entry ESP; masking the arg and writing
    nothing keeps both sides symmetric.
8.  Shared constants cross-checked before the run: exe bytes
    0x85186C/0x851870/0x851871/0x851873 (SUCCESS/SHARED/DENIED/
    THREAD_ASYNCH = 0/4/5/0) and LIST_FRONT byte 0x84C50C = 0; ours
    ?SUCCESS/?THREAD_ASYNCH bytes = 0 (prior verification) and
    CGAMEOBJECT_LIST_FRONT 0 (CGameObject.cpp:55).  RESOLUTION_INC
    word 0x85EB66 = 0xa is NOT waived: ours' shift constant is
    compiled in, and the tail-store products pin it through the
    final state (same for the /3 magic-imul shape).
9.  Exe SEH (fs:[0] push/pop) and ours' /GS cookie + SEH are
    TIB/stack traffic, exempt from the compare.

MEASURED (r14-run3, --verbose):
  fire-ok-retry: EQUAL(state,layout)  writes orig=51 ours=59
    (kept 9/9)  calls 8/8  icount 135/163
    ret: orig=0x00000000 ours=0x00000000 (u32)
    calls (identical tuples): GetShare x2 (rets 4 then 0: one SHARED
    retry spin), GetSourcePosition(nId 0x3211, TRUE), Add(this,
    &m_id=blk+0x5C, INFINITE) -> 0, DetermineHeight(this, 0x4000)
    -> 0x99, AddToArea(this, 0x4000, &origin, 0x99, LIST_FRONT=0),
    PlaySound(this, 0, 0, 0, 0), ReleaseShare(0x3211, 0, INFINITE).
    kept writes (identical sets): +114 0x3211 (m_sourceId),
    +118 0x3212 (m_targetId), +234 0x4000 (m_pArea), +156 0x48C00
    (m_posExactX = 0x123 << 10), +160 0xBBE00 (m_posExactY =
    0x234<<10 <<2 /3 via the exe's 0x55555556 magic vs ours' /3),
    +200 0x111 / +204 0x222 (m_targetPos), +6 0x123 / +10 0x234
    (m_pos from the stub-written origin local).
  fire-add-fail: EQUAL(layout)  writes orig=28 ours=35 (kept 3/3)
    calls 5/5  icount 76/100  ret 0x00000000/0x00000000
    calls: GetShare -> 0 (no retry), GetSourcePosition,
    Add -> 5 (non-SUCCESS), scalar_deleting_dtor(this, flag=1)
    (the delete-this vtable slot 0), ReleaseShare(cached 0x3211).
    kept writes: m_sourceId/m_targetId/m_pArea only (tail stores
    and sound unreached).

Second read (Task 259, whole listing vs src/CProjectile.cpp Fire):
the origin CPoint is built at [esp+0x10], then copied to [esp+0x8]
after GetSourcePosition (0x5761CE-0x5761E4) and AddToArea gets that
copy (0x576257); DetermineHeight pops ONE argument (the pArea push
0x576250), the LIST_FRONT byte pushed before it (0x84C50C) is
AddToArea's fourth; the tail stores run in our order (+0x9C, +0xA0,
+0xC8, +0x6, +0xA, +0xCC) and m_posExactY is the signed 0x55555556
magic for / 3.  Retry constants: SHARED 4 and DENIED 5 (bytes at
0x851870 / 0x851871), SUCCESS 0.  Same code, so four more sets close
the open arms: fire-null-area (pArea NULL: no store, no call),
fire-ok-denied (DENIED, DENIED, SUCCESS: two spins of the other
retry constant), fire-noshare (GetShare 1: bail after the three
stores, no ReleaseShare), fire-neg-origin (origin (-3, -7): +0x9C =
-3072, +0xA0 = -28672 / 3 = -9557 on both sides, negative target
point).
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (exe 0x576150 listing)
EXE_GS = 0x599A50
EXE_RS = 0x599E70
EXE_GSP = 0x52A640
EXE_AD = 0x59A0F0
EXE_DH = 0x529F40
EXE_ATA = 0x4C7BE0
EXE_PS = 0x52A4E0
EXE_SRCID_OFF = 0x72
EXE_TGTID_OFF = 0x76
EXE_AREA_OFF = 0xEA
EXE_EXACTX_OFF = 0x9C
EXE_EXACTY_OFF = 0xA0
EXE_TPOS_OFF = 0xC8        # x at 0xC8, y at 0xCC
EXE_POS_OFF = 0x6          # x at 0x6, y at 0xA
AREA_V = 0x4000
SRC_ARG_V = 0x3211
TGT_ARG_V = 0x3212
TPX_V = 0x111
TPY_V = 0x222
HGT_ARG_V = 0x44
TYP_ARG_V = 0x7
ORIGX_V = 0x123
ORIGY_V = 0x234
HEIGHT_V = 0x99
SOURCEID_V = 0x3211
SHARED_V = 4
DENIED_V = 5                 # byte at 0x851871

CASE = {
    'name': 'CProjectileArea8507C8::Fire',
    'short': 'launch: share retry, add-fail delete-this, add-to-area tail',
    'exe': 0x576150,
    'ours': ('map', '?Fire@CProjectileArea8507C8@@UAEXPAVCGameArea@@HHVCPoint@@HF@Z'),
    'convention': 'thiscall',
    'this_class': 'CProjectileArea8507C8',
    'this_size': 0x500,
    'members': ('m_sourceId', 'm_targetId', 'm_pArea',
                'm_posExactX', 'm_posExactY', 'm_targetPos', 'm_pos'),
    'field_mapped': True,
    'extra': {
        'gs_orig': EXE_GS,
        'gs_ours': ('map',
                    '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rs_orig': EXE_RS,
        'rs_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'gsp_orig': EXE_GSP,
        'gsp_ours': ('map', '?GetSourcePosition@CProjectile@@SAXHAAVCPoint@@E@Z'),
        'ad_orig': EXE_AD,
        'ad_ours': ('map', '?Add@CGameObjectArray@@QAEEPAHPAVCGameObject@@I@Z'),
        'dh_orig': EXE_DH,
        'dh_ours': ('map', '?DetermineHeight@CProjectile@@QAEHPAVCGameSprite@@@Z'),
        'ata_orig': EXE_ATA,
        'ata_ours': ('map', '?AddToArea@CGameObject@@UAEXPAVCGameArea@@ABVCPoint@@HE@Z'),
        'ps_orig': EXE_PS,
        'ps_ours': ('map', '?PlaySoundA@CProjectile@@QAEXVCResRef@@HH@Z'),
        'baldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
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
    game = blk_alloc(0x4C00)
    baldur = blk_alloc(0x1D40)
    spr = blk_alloc(0x20)
    vt = blk_alloc(0x10)
    area_cell = blk_alloc(4)
    src_cell = blk_alloc(4)
    tgt_cell = blk_alloc(4)
    tpx_cell = blk_alloc(4)
    tpy_cell = blk_alloc(4)
    hgt_cell = blk_alloc(4)
    typ_cell = blk_alloc(4)
    DELV = STUB_PAGE + 0x20    # pseudo deleting-dtor (vtable slot 0)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('pArea', area_cell, 4, 'val'),
                 ('src', src_cell, 4, 'val'),
                 ('tgt', tgt_cell, 4, 'val'),
                 ('tpx', tpx_cell, 4, 'val'),
                 ('tpy', tpy_cell, 4, 'val'),
                 ('hgt', hgt_cell, 4, 'val'),
                 ('typ', typ_cell, 4, 'val')])

    # chitin->game plumbing (waiver 2)
    m.uc.mem_write(0x8CF6DC if side == 'orig' else addrs['baldur_ours'],
                   pack('<I', baldur))
    m.uc.mem_write(baldur + 0x1C54, pack('<I', game))

    # this blob: pre-Fire state zeroed except the delete-this vtable
    # plant (waiver 6); the Fire stores overwrite the fields themselves
    m.uc.mem_write(this + 0, pack('<I', vt))
    m.uc.mem_write(vt + 0, pack('<I', DELV))

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        cs = layout.our_offsets(pdb, 'CProjectileArea8507C8')
        # inherited CProjectile fields, live-PDB asserted exe-aligned
        assert cs['m_sourceId'][0] == 0x72
        assert cs['m_targetId'][0] == 0x76
        assert cs['m_pArea'][0] == 0xea
        assert cs['m_posExactX'][0] == 0x9c
        assert cs['m_posExactY'][0] == 0xa0
        assert cs['m_targetPos'][0] == 0xc8
        assert cs['m_pos'][0] == 0x6
        srcid_off = 0x72
    else:
        srcid_off = EXE_SRCID_OFF
    m.uc.mem_write(this + srcid_off, pack('<I', SOURCEID_V))
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))

    # the seven stack slots of (area, src, tgt, tp.xy, height, type);
    # identical values in every set -- only the scripted stub rets differ
    m.uc.mem_write(area_cell, pack('<I', inp['area']))
    m.uc.mem_write(src_cell, pack('<I', inp['src']))
    m.uc.mem_write(tgt_cell, pack('<I', inp['tgt']))
    m.uc.mem_write(tpx_cell, pack('<I', inp['tpx'] & 0xFFFFFFFF))
    m.uc.mem_write(tpy_cell, pack('<I', inp['tpy'] & 0xFFFFFFFF))
    m.uc.mem_write(hgt_cell, pack('<I', inp['hgt']))
    m.uc.mem_write(typ_cell, pack('<I', inp['typ']))

    # compared stub: GetShare -- takes the share on the source id.
    # raw: array this, nId, thread, INFINITE (all clean both sides in
    # the run tuples); the &out slot is masked -- it is a local on
    # both sides, and the exe's local ALIASES the dead arg1 stack
    # slot, so nothing is written through it (waiver 7).
    # per-set rets: the retry set scripts [SHARED, SUCCESS]; the fail
    # set scripts [SUCCESS].
    gs = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': addrs['gs_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          'arg_masks': [None, None, 0, None, None],
          'default': {'ret': 0}}
    if inp.get('gs_rets'):
        gs['rets'] = list(inp['gs_rets'])
    m.add_stub(gs)
    # compared stub: ReleaseShare -- raw: array this, nId, thread,
    # INFINITE (both arms' final event; ret ignored by the caller)
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['rs_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, None, None],
                'default': {'ret': 0}})
    # compared stub: GetSourcePosition -- static/cdecl BOTH sides
    # (ours is SAX; the exe is the plain caller-cleans form, add
    # esp,0xC 0x5761db).  raw: nId, &origin (masked, waiver 4),
    # TRUE; delivers the origin CPoint via the write.
    m.add_stub({'name': 'CProjectile::GetSourcePosition', 'kind': 'code',
                'addr': addrs['gsp_' + side], 'conv': 'cdecl',
                'nargs': 3, 'pop': 0,
                'arg_masks': [None, 0, None],
                'default': {'writes': [(1, [inp.get('ox', ORIGX_V),
                                             inp.get('oy', ORIGY_V)])], 'ret': 0}})
    # compared stub: object-array Add -- raw: array this, &m_id,
    # this, INFINITE; per-set ret (fail set scripts a non-SUCCESS)
    ad = {'name': 'CGameObjectArray::Add', 'kind': 'code',
          'addr': addrs['ad_' + side], 'conv': 'thiscall',
          'nargs': 3, 'pop': 12,
          'arg_masks': [None, None, None, None],
          'default': {'ret': 0}}
    if inp.get('ad_ret') is not None:
        ad['default']['ret'] = inp['ad_ret']
    m.add_stub(ad)
    # compared stub: DetermineHeight -- thiscall this=projectile,
    # arg=pArea (exe 0x57623f-0x576255)
    # The argument is masked: ours hands over the source (DEVIATION, the
    # exe's area is no sprite).
    m.add_stub({'name': 'CProjectile::DetermineHeight', 'kind': 'code',
                'addr': addrs['dh_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [None, 0],
                'default': {'ret': HEIGHT_V}})
    # compared stub: AddToArea -- thiscall this=projectile, args
    # pArea, &origin (masked, waiver 4), height, LIST_FRONT (exe
    # 0x57623f-0x576262; the LIST_FRONT byte rides arg4)
    m.add_stub({'name': 'CGameObject::AddToArea', 'kind': 'code',
                'addr': addrs['ata_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, 0, None, None],
                'default': {'ret': 0}})
    # compared stub: PlaySound -- whole body both sides (waiver 1);
    # raw: resRef 2 dwords, loop, fireAndForget (all zero)
    m.add_stub({'name': 'CProjectile::PlaySound', 'kind': 'code',
                'addr': addrs['ps_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, None, None, None],
                'default': {'ret': 0}})
    # compared stub: the pseudo deleting-dtor behind vtable slot 0
    # (waiver 6), identical STUB_PAGE address both sides
    m.add_stub({'name': 'CProjectileArea8507C8::scalar_deleting_dtor',
                'kind': 'code', 'addr': DELV, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [None, None],
                'default': {'ret': 0}})

    assert spr and game and baldur
    return m


SETS = {
    # GetShare returns SHARED once then SUCCESS: one retry spin, then
    # the full success path (position, add, height, area, sound,
    # tail stores, final release)
    'fire-ok-retry': dict(area=AREA_V, src=SRC_ARG_V, tgt=TGT_ARG_V,
                          tpx=TPX_V, tpy=TPY_V, hgt=HGT_ARG_V,
                          typ=TYP_ARG_V, gs_rets=[SHARED_V, 0]),
    # Add fails: cache the id, delete-this via slot 0, release the
    # cached id, return -- tail stores / sound / area never run
    'fire-add-fail': dict(area=AREA_V, src=SRC_ARG_V, tgt=TGT_ARG_V,
                          tpx=TPX_V, tpy=TPY_V, hgt=HGT_ARG_V,
                          typ=TYP_ARG_V, gs_rets=[0], ad_ret=5),
    # pArea NULL: the `test edi,edi` bail at 0x57615E -- no store, no call
    'fire-null-area': dict(area=0, src=SRC_ARG_V, tgt=TGT_ARG_V,
                           tpx=TPX_V, tpy=TPY_V, hgt=HGT_ARG_V,
                           typ=TYP_ARG_V, gs_rets=[0]),
    # GetShare DENIED twice, then SUCCESS: the other retry constant
    # spins too (0x5761AA) before the full success path
    'fire-ok-denied': dict(area=AREA_V, src=SRC_ARG_V, tgt=TGT_ARG_V,
                           tpx=TPX_V, tpy=TPY_V, hgt=HGT_ARG_V,
                           typ=TYP_ARG_V,
                           gs_rets=[DENIED_V, DENIED_V, 0]),
    # GetShare fails with 1 (neither SHARED, DENIED nor SUCCESS): bail
    # at 0x5762B8 -- ids/area stored, no position, no release
    'fire-noshare': dict(area=AREA_V, src=SRC_ARG_V, tgt=TGT_ARG_V,
                         tpx=TPX_V, tpy=TPY_V, hgt=HGT_ARG_V,
                         typ=TYP_ARG_V, gs_rets=[1]),
    # negative origin: x << 10 sign-extends, ((y << 10) << 2) / 3 is the
    # exe's signed 0x55555556 magic (truncation toward zero) vs ours' / 3
    'fire-neg-origin': dict(area=AREA_V, src=SRC_ARG_V, tgt=TGT_ARG_V,
                            tpx=-5, tpy=-9, hgt=HGT_ARG_V,
                            typ=TYP_ARG_V, gs_rets=[0], ox=-3, oy=-7),
}
