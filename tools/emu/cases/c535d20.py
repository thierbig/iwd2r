"""0x535D20 CProjectile84E940::Fire differential case.

Shape (exe 0x535D20, thiscall, ret 0x1C):
  void CProjectile84E940::Fire(CGameArea* pArea, LONG source, LONG target,
                              CPoint targetPos /* 2 dword slots */,
                              LONG nHeight, SHORT nType)
  - stores m_sourceId / m_targetId / m_pArea, DeliverEffects() vcall
    [this+0x78] BEFORE the array insert
  - Add(&m_id, this, INFINITE) on the shared CGameObjectArray; a non-SUCCESS
    result byte -> deleting-dtor vcall slot 0 with flag 1, bare return
  - GetSourcePosition(m_targetId, ptTarget, FALSE): a STATIC CProjectile
    helper, __cdecl with 3 stack slots on both sides (exe call site does
    `add $0xc,%esp` at 0x535da1); the stub plants (tpx,tpy) in the caller's
    &pt slot
  - ptTarget.y-- (native on both sides), then
    CGameObject::AddToArea(pArea, ptTarget, 0, LIST_FRONT) - const CPoint&
    ABI, the exe's 4-arg/16-byte contract, listType low-byte-masked (the exe
    `mov 0x84c50c,%dl` leaves stale upper edx bits)
  - PlaySound(m_fireSoundRef, m_loopFireSound, FALSE): the exe INLINES the
    whole CSound/CResHelper block - Stop, the CResRef operator!= empty
    gates, the CResHelper<CResWave,4>::SetResRef selection (old-res
    CancelRequest, CDimm::GetResObject lookup, CRes::Request, the
    CResRef::operator= pair) with NATIVE bLoading/pRes stores
    (mov %eax,0xf6(%esi) / movl $0x1,0xf2(%esi), exe CSound at
    CProjectile+0xEE) - plus the sound tail (SetLoopingFlag / SetChannel /
    Play), while ours issues one CProjectile::PlaySoundA call. All sound
    calls are inline_ok on both sides. Both sides lay CSound out at
    CProjectile+0xEE post-task-107 (exe CSound 0xEE..0x152, ours the same
    0xEE..0x152, both 100 bytes ending at m_fireSoundRef - the old +0x16
    drift that field_map folded when 'field_mapped' normalized exe-side
    this-region writes into ours' space for the compare is gone), so
    plants and stub stores use the one shared CS layout and ours'
    PlaySoundA stub carries store_this entries at the same offsets
    mirroring the exe's native stores (bLoading/pRes/cResRef at
    CSound+4/+8/+0xC). The exe's cResRef copies go through stubbed
    operator= calls (unrecorded), ours' happen inside the stubbed
    PlaySoundA (unrecorded) - symmetric absence; the compared write-seq is
    pRes/bLoading only, with ours' store_this values equal to the exe's
    native stores after normalization.

Fixtures/seams (c535100 precedent): g_pBaldurChitin -> +0x1C54 exe / live
CBaldurChitin::m_pObjectGame ours -> game; game + 0x372C exe / game padded by
ours' live CInfGame::m_cObjectArray offset so both arrays share one absolute
address. SUCCESS and INFINITE are planted on both sides (exe literals /
ours-side map symbols). The exe's inlined GetResObject reads g_pChitin
(0x8CF6D8, distinct global from g_pBaldurChitin 0x8CF6DC) -> +0x542 cDimm
for its this, plus the empty-ResRef global 0x8C5CF8 its gates compare
against - planted exe-side only (ours' gates live inside the stubbed
PlaySoundA).

Sets cover: full hit (old cached res cancelled + bLoading/pRes stores +
looping tail); hit with no old res and loop=0 (no CancelRequest, no
SetLoopingFlag); lookup miss with empty old res (pRes=NULL store only);
old-res miss (CancelRequest then pRes=NULL); fire sound already cached
(the native cResRef==cNewResRef dword gate skips the whole selection body,
sound tail still runs); empty fire sound (the operator!= gate jumps
straight to the epilogue after Stop); Add denied (deleting dtor only).
targetPos/nHeight/nType are dead on both sides ((void) casts in ours, never
read by the exe). ptTarget.y-- lands in the dropped 'stack' region on both
sides (store_this precedent): honesty comes from the compared call list and
the identical native control flow it drives.
"""
import struct
from pathlib import Path

CASE = {
    'name': 'CProjectile84E940::Fire',
    'short': 'CProjectile84E940::Fire',
    'exe': 0x535D20,
    'ours': 'CProjectile84E940::Fire',
    'convention': 'thiscall',
    'this_class': 'CProjectile84E940',
    'this_size': 0x334,
    'members': ('m_id', 'm_sourceId', 'm_targetId', 'm_pArea'),
    'field_mapped': True,
    'extra': {
        'add_orig': 0x59A0F0,
        'add_ours': ('map', '?Add@CGameObjectArray@@QAEEPAHPAVCGameObject@@I@Z'),
        'gsp_orig': 0x52A640,
        'gsp_ours': ('map', '?GetSourcePosition@CProjectile@@SAXHAAVCPoint@@E@Z'),
        'ata_orig': 0x4C7BE0,
        'ata_ours': ('map', '?AddToArea@CGameObject@@UAEXPAVCGameArea@@ABVCPoint@@HE@Z'),
        'ps_ours': ('map', '?PlaySoundA@CProjectile@@QAEXVCResRef@@HH@Z'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'suc_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'ii_ours': ('map', '?INVALID_INDEX@CGameObjectArray@@2HB'),
    },
    'returns': 'void',
}

# exe-side member offsets (CProjectile base, from header comments); ours-side
# members are read live from the build PDB. CSound sits at CProjectile+0xEE
# on BOTH sides post-task-107 (ours PDB m_sound=0xEE == the exe empirics in
# the docstring) - pinned by assert on the ours side.
EXE_OFF = {
    'm_id': 0x5C,
    'm_sourceId': 0x72,
    'm_targetId': 0x76,
    'm_pArea': 0xEA,
    'm_fireSoundRef': 0x152,
    'm_loopFireSound': 0x15A,
}
# CSound's CResHelper<CResWave,4> internals: exe CSound at CProjectile+0xEE
# (native stores mov %eax,0xf6(%esi) / movl $0x1,0xf2(%esi)); ours sits at
# the same 0xEE post-task-107 (the old +0x16 drift field_map folded when
# 'field_mapped' normalized exe-side writes is gone), so plants and stub
# stores share one layout on both sides and the compare meets in place.
CS = {'bload': 0xF2, 'pres': 0xF6, 'cref': 0xFA}
THIS_ALLOC = 0x380

G_PCHITIN = 0x8CF6D8      # exe global: CChitin* -> +0x542 cDimm
EMPTY_RESREF = 0x8C5CF8   # exe global: the "" CResRef
GAME_LIST_BYTE = 0x84C50C
Z8 = b'\x00' * 8


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    DELIV = STUB_PAGE + 0x100
    DTORV = STUB_PAGE + 0x120

    this = blk_alloc(THIS_ALLOC)
    tvt = blk_alloc(0x80)
    game = blk_alloc(0x10)
    chitin = blk_alloc(0x2000)
    pa, src, tgt, tpx, tpy, hgt, typ = (blk_alloc(4) for _ in range(7))

    m = Machine(side, pe, addrs[side], 'thiscall', this, THIS_ALLOC,
                [('pArea', pa, 4, 'val'), ('source', src, 4, 'val'),
                 ('target', tgt, 4, 'val'), ('tpx', tpx, 4, 'val'),
                 ('tpy', tpy, 4, 'val'), ('height', hgt, 4, 'val'),
                 ('ptype', typ, 4, 'val')])

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        assert ctx.get('our_end', 0) <= THIS_ALLOC

        def moff(cls, name):
            oo = layout.our_offsets(pdb, cls)
            if name in oo:
                return oo[name][0]
            return layout.our_offsets(pdb, 'CProjectile')[name][0]

        off = {name: moff('CProjectile84E940', name) for name in EXE_OFF}
        # CSound must line up or the mirrored sound stores point nowhere
        assert layout.our_offsets(pdb, 'CProjectile')['m_sound'][0] == 0xEE
        game_in_chitin = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        array_off = layout.our_offsets(pdb, 'CInfGame')['m_cObjectArray'][0]
        game_pad = 0x372C - array_off
        suc, ii = addrs['suc_ours'], addrs['ii_ours']
    else:
        off = EXE_OFF
        game_in_chitin, game_pad = 0x1C54, 0
        suc, ii = 0x85186C, 0x851878
        # game-state flag byte the exe reads for AddToArea's listType argument
        m.uc.mem_write(GAME_LIST_BYTE, bytes([0]))
        # g_pChitin -> the same chitin blob (cDimm at +0x542 is never derefed)
        m.uc.mem_write(G_PCHITIN, struct.pack('<I', chitin))
        # the "" CResRef the exe's operator!=/operator== gates compare against
        m.uc.mem_write(EMPTY_RESREF, Z8)

    # projectile vtable: slot 0 deleting dtor, 0x78 DeliverEffects
    m.uc.mem_write(tvt + 0x00, struct.pack('<I', DTORV))
    m.uc.mem_write(tvt + 0x78, struct.pack('<I', DELIV))
    m.uc.mem_write(this, struct.pack('<I', tvt))

    m.uc.mem_write(this + off['m_sourceId'], struct.pack('<i', 0))
    m.uc.mem_write(this + off['m_targetId'], struct.pack('<i', 0))
    m.uc.mem_write(this + off['m_pArea'], struct.pack('<I', 0))
    m.uc.mem_write(this + off['m_fireSoundRef'], inp['fsnd'])
    m.uc.mem_write(this + off['m_loopFireSound'], bytes([inp['loop']]))
    # CSound's cached-res state (the old res the selection may release),
    # planted at the shared layout (exe CSound 0xEE, ours the same
    # post-task-107)
    cs = CS
    m.uc.mem_write(this + cs['bload'], struct.pack('<I', inp['old_bload']))
    m.uc.mem_write(this + cs['pres'], struct.pack('<I', inp['old_pres']))
    m.uc.mem_write(this + cs['cref'], inp['old_ref'])

    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + game_in_chitin, struct.pack('<I', game + game_pad))
    m.uc.mem_write(suc, bytes([0]))
    m.uc.mem_write(ii, struct.pack('<i', -1))

    add = {'name': 'CGameObjectArray::Add', 'kind': 'code',
           'addr': addrs['add_' + side], 'conv': 'thiscall',
           'nargs': 3, 'pop': 12}
    if inp['add'] == 'success':
        add['default'] = {'writes': [(0, [inp['pid']])], 'ret': 0}
    else:
        add['default'] = {'writes': [(0, [0xFFFFFFFF])], 'ret': 5}
    m.add_stub(add)

    gsp = {'name': 'CProjectile::GetSourcePosition', 'kind': 'code',
           'addr': addrs['gsp_' + side], 'conv': 'cdecl',
           'nargs': 3, 'pop': 0,
           'default': {'writes': [(1, [inp['tpx'], inp['tpy']])], 'ret': 0}}
    m.add_stub(gsp)

    m.add_stub({'name': 'CGameObject::AddToArea', 'kind': 'code',
                'addr': addrs['ata_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16, 'default': {'ret': 0},
                'arg_masks': [None, None, None, None, 0xFF],
                # the point handed over is compared, not just its address
                'arg_dwords': {2: [0, 4]}})
    # Second read (task 259), whole listing 0x535d20-0x535f12 against the
    # source (src/CProjectile84E940.cpp:165): same, no src change.  The
    # point AddToArea receives is compared now ({x, y-1} through the
    # arg_dwords lane; before, only its stack address did).  Not run: the
    # arm 0x535e5c-0x535e77 of the inlined sound block, where the new
    # res ref answers empty only at the SECOND gate (0x78abb0) after
    # answering non-empty at the first (0x78ab40) -- the stub answers 0.

    m.add_stub({'name': 'CProjectile::DeliverEffects', 'kind': 'code',
                'addr': DELIV, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CProjectile::~CProjectile(deleting)', 'kind': 'code',
                'addr': DTORV, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})

    # ours' whole inlined sound block is one PlaySoundA call whose stub
    # mirrors the exe's native bLoading/pRes selection stores.
    stores = []
    if inp['sel'] == 'hit':
        stores = [(CS['pres'], 4, inp['grow']), (CS['bload'], 4, 1)]
    elif inp['sel'] == 'miss':
        stores = [(CS['pres'], 4, 0)]
    m.add_stub({'name': 'CProjectile::PlaySoundA', 'kind': 'code',
                'addr': addrs['ps_ours'], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'inline_ok': True,
                'arg_masks': [0, None, None, None],
                'action': 'store_this', 'stores': stores, 'ret': 0})

    if side == 'orig':
        # the exe's fully inlined PlaySound block + tail; ours replaces the
        # block with one PlaySoundA call, so every sound call is inline_ok.
        for name, addr, nargs, pop, masks in (
                ('CSound::Stop', 0x7AA910, 0, 0, [0]),
                ('CRes::CancelRequest', 0x77E370, 0, 0, [None]),
                ('CRes::Request', 0x77E610, 0, 0, [None]),
                ('CSound::SetLoopingFlag', 0x7AA690, 1, 4, [0, None]),
                ('CSound::SetChannel', 0x7AA4B0, 2, 8, [0, None, None]),
                ('CSound::Play', 0x7A9DB0, 4, 16, [0, None, None, None, None])):
            m.add_stub({'name': name, 'kind': 'code', 'addr': addr,
                        'conv': 'thiscall', 'nargs': nargs, 'pop': pop,
                        'inline_ok': True, 'arg_masks': masks,
                        'default': {'ret': 0}})
        # the seeded CDimm lookup result drives hit (planted CRes*)/miss
        m.add_stub({'name': 'CDimm::GetResObject', 'kind': 'code',
                    'addr': 0x786DF0, 'conv': 'thiscall',
                    'nargs': 3, 'pop': 12, 'inline_ok': True,
                    'arg_masks': [None, None, None, 0xFF],
                    'default': {'ret': inp['grow']}})
        # the exe's two operator!= gates: [fire-sound empty check,
        # old-resRef empty check]; the planted fixtures decide both.
        m.add_stub({'name': 'CResRef::operator!=', 'kind': 'code',
                    'addr': 0x78AB40, 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'arg_masks': [None, None],
                    'rets': [0 if inp['fsnd'] == Z8 else 1,
                             0 if inp['old_ref'] == Z8 else 1]})
        # cNewResRef == "" inside the selection body: planted ref non-empty
        m.add_stub({'name': 'CResRef::operator==(char const*)', 'kind': 'code',
                    'addr': 0x78ABB0, 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'default': {'ret': 0}})
        # cResRef = cNewResRef / cResRef = "" (sret + src; unrecorded both
        # sides - ours' copy lives inside the stubbed PlaySoundA)
        m.add_stub({'name': 'CResRef::operator=(CResRef const&)', 'kind': 'code',
                    'addr': 0x78AC30, 'conv': 'thiscall',
                    'nargs': 2, 'pop': 8, 'inline_ok': True,
                    'default': {'ret': 0}})
        m.add_stub({'name': 'CResRef::operator=(char const*)', 'kind': 'code',
                    'addr': 0x78AD40, 'conv': 'thiscall',
                    'nargs': 2, 'pop': 8, 'inline_ok': True,
                    'default': {'ret': 0}})

    return m


W = dict(pid=0x2222, src=0x4321, tgt=0x1234, tpx=100, tpy=80,
         fsnd=b'NEWSOUND', loop=1,
         old_bload=1, old_pres=0x6000, old_ref=b'OLDREF\x00\x00',
         grow=0x7000, sel='hit', add='success')

SETS = {
    'hit': dict(W),
    'hit-no-old-no-loop': dict(W, old_bload=0, old_pres=0, old_ref=Z8,
                               loop=0),
    'miss': dict(W, old_bload=0, old_pres=0, old_ref=Z8,
                 grow=0, sel='miss'),
    'cancel-old-miss': dict(W, grow=0, sel='miss'),
    'gate-off': dict(W, old_ref=b'NEWSOUND', sel='skip'),
    'fire-sound-empty': dict(W, fsnd=Z8, sel='none'),
    'add-denied': dict(W, add='denied'),
}
