"""0x535100 CProjectileShaft::Fire differential case.

Shape (exe 0x535100, thiscall, ret 0x1C):
  void CProjectileShaft::Fire(CGameArea* pArea, LONG source, LONG target,
                              CPoint targetPos /* by value: 2 dwords */,
                              LONG nHeight, SHORT nType)
  - stores m_sourceId / m_targetId / m_pArea, DeliverEffects() vcall [this+0x78]
  - Add(&m_id, this, INFINITE) on the shared CGameObjectArray; a non-SUCCESS
    result byte -> deleting-dtor vcall slot 0 with flag 1, then bare return
    (projectile never enters an area)
  - target == INVALID_INDEX -> ptStart = targetPos with ptStart.y += 13
  - else GetShare(target, THREAD_ASYNCH, &pTarget, INFINITE); non-SUCCESS ->
    bare return (projectile stays in the array, in no area - NOTE in src);
    SUCCESS -> pTarget->GetPos() once, ptStart = (pos.x, pos.y + 13),
    ReleaseShare(target, THREAD_ASYNCH, INFINITE)
  - CGameObject::AddToArea(pArea, ptStart, 0, LIST_FRONT): exe ABI is 4 stack
    slots; the exe's 5th `push ebx` at AddToArea is dead alignment padding
    reclaimed by `pop ebx`, so both sides share one 4-arg/16-byte stub contract
  - inlined PlaySound block: the exe inlines six CSound/CResRef calls
    (Stop / operator!= / SetResRef / SetLoopingFlag / SetChannel / Play) while
    ours issues one CProjectile::PlaySoundA call - all sound calls are
    inline_ok on both sides; the block's position is pinned by the compared
    AddToArea (before it) and GetDeny (after it). The looping flag comes from
    the planted m_loopFireSound member on both sides (the exe reads it from
    [this+0x15A] before the block, it is not caller scratch)
  - m_callBackProjectile != INVALID_INDEX -> GetDeny retry loop
    (while SHARED || DENIED), CallBack() vcall [edx+0x7c] on the granted
    object, ReleaseDeny(m_callBackProjectile, THREAD_ASYNCH, INFINITE)

Stubs: Add/GetShare/ReleaseShare/GetDeny/ReleaseDeny on the shared array
(exe literals; ours via build map), AddToArea, vstubs on the planted
projectile vtable (slot 0 deleting dtor, 0x78 DeliverEffects, 0x7c CallBack)
and on the shared target object's vtable (0x1c GetPos -> planted
CPoint(px,py), 0x7c CallBack). The this-pointers of DeliverEffects/CallBack/
deleting-dtor are left unmasked: the identical bump-allocator layout makes
ecx comparable, which pins that GetDeny/GetShare really granted the planted
objects.

Layout seam (c405f60 precedent): g_pBaldurChitin -> +0x1C54 exe / live
CBaldurChitin::m_pObjectGame ours -> game; game + 0x372C exe / game padded by
ours' live CInfGame::m_cObjectArray offset so both arrays share one absolute
address. SUCCESS/SHARED/DENIED/THREAD_ASYNCH/INVALID_INDEX are planted on
both sides from the ours-side map symbols (exe-side literals).

Sets cover: full target path; no target (no GetShare/GetPos/ReleaseShare);
share denied (early bare return); Add denied (deleting dtor only); GetDeny
retry (rets [5,4]; the third call exhausts the sequence to 0 = SUCCESS:
three GetDeny, one CallBack, one ReleaseDeny); callback INVALID_INDEX (no
deny loop). No undriven arms: every exe branch above is hit by one set;
nHeight/nType are dead on both sides ((void) casts in ours, never read by
the exe).

Parity note: ours' source called pTarget->GetPos() twice (x and y); the exe
calls the virtual once and reads both dwords from the returned reference.
Ours was hoisted to a single GetPos() call to match the compiled call counts
(pure getter, semantics unchanged).
"""
import struct
from pathlib import Path

CASE = {
    'name': 'CProjectileShaft::Fire',
    'short': 'CProjectileShaft::Fire',
    'exe': 0x535100,
    'ours': 'CProjectileShaft::Fire',
    'convention': 'thiscall',
    'this_class': 'CProjectileShaft',
    'this_size': 0x180,
    'members': ('m_id', 'm_sourceId', 'm_targetId', 'm_pArea'),
    'field_mapped': False,
    'extra': {
        'add_orig': 0x59A0F0,
        'add_ours': ('map', '?Add@CGameObjectArray@@QAEEPAHPAVCGameObject@@I@Z'),
        'gs_orig': 0x599A50,
        'gs_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rs_orig': 0x599E70,
        'rs_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'gd_orig': 0x599C70,
        'gd_ours': ('map', '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rd_orig': 0x59A010,
        'rd_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'ata_orig': 0x4C7BE0,
        'ata_ours': ('map', '?AddToArea@CGameObject@@UAEXPAVCGameArea@@ABVCPoint@@HE@Z'),
        'ps_ours': ('map', '?PlaySoundA@CProjectile@@QAEXVCResRef@@HH@Z'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'suc_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'shr_ours': ('map', '?SHARED@CGameObjectArray@@2EB'),
        'den_ours': ('map', '?DENIED@CGameObjectArray@@2EB'),
        'ta_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
        'ii_ours': ('map', '?INVALID_INDEX@CGameObjectArray@@2HB'),
    },
    'returns': 'void',
}

# exe-side member offsets (CProjectile base, from header comments); ours-side
# members are read live from the build PDB. The this blob is one constant size
# on both sides so the bump allocator keeps every later block at the same
# absolute address; ours' true extent is asserted against the pad.
EXE_OFF = {
    'm_id': 0x5C,
    'm_sourceId': 0x72,
    'm_targetId': 0x76,
    'm_callBackProjectile': 0x7A,
    'm_pArea': 0xEA,
    'm_fireSoundRef': 0x152,
    'm_loopFireSound': 0x15A,
}
THIS_ALLOC = 0x380


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    DELIV = STUB_PAGE + 0x100
    DTORV = STUB_PAGE + 0x120
    CBV = STUB_PAGE + 0x140
    POSV = STUB_PAGE + 0x160

    this = blk_alloc(THIS_ALLOC)
    tvt = blk_alloc(0x80)
    pvt = blk_alloc(0x80)
    pobj = blk_alloc(0x20)
    cpt = blk_alloc(8)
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

        off = {name: moff('CProjectileShaft', name) for name in EXE_OFF}
        game_in_chitin = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        array_off = layout.our_offsets(pdb, 'CInfGame')['m_cObjectArray'][0]
        game_pad = 0x372C - array_off
        suc, shr, den, ta, ii = (addrs[k] for k in
                                 ('suc_ours', 'shr_ours', 'den_ours',
                                  'ta_ours', 'ii_ours'))
    else:
        off = EXE_OFF
        game_in_chitin, game_pad = 0x1C54, 0
        suc, shr, den, ta, ii = 0x85186C, 0x851870, 0x851871, 0x851873, 0x851878
        # game-state flag byte the exe reads for AddToArea's listType argument
        m.uc.mem_write(0x84C50C, bytes([0]))

    # projectile vtable: slot 0 deleting dtor, 0x78 DeliverEffects, 0x7c CallBack
    m.uc.mem_write(tvt + 0x00, struct.pack('<I', DTORV))
    m.uc.mem_write(tvt + 0x78, struct.pack('<I', DELIV))
    m.uc.mem_write(tvt + 0x7C, struct.pack('<I', CBV))
    m.uc.mem_write(this, struct.pack('<I', tvt))
    # shared target object: GetPos at 0x1c, CallBack at 0x7c
    m.uc.mem_write(pvt + 0x1C, struct.pack('<I', POSV))
    m.uc.mem_write(pvt + 0x7C, struct.pack('<I', CBV))
    m.uc.mem_write(pobj, struct.pack('<I', pvt))
    m.uc.mem_write(cpt, struct.pack('<ii', inp['px'], inp['py']))

    m.uc.mem_write(this + off['m_sourceId'], struct.pack('<i', 0))
    m.uc.mem_write(this + off['m_targetId'], struct.pack('<i', 0))
    m.uc.mem_write(this + off['m_callBackProjectile'], struct.pack('<i', inp['cbid']))
    m.uc.mem_write(this + off['m_pArea'], struct.pack('<I', 0))
    m.uc.mem_write(this + off['m_fireSoundRef'], b'ARROW01\x00')
    m.uc.mem_write(this + off['m_loopFireSound'], bytes([1]))

    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + game_in_chitin, struct.pack('<I', game + game_pad))
    m.uc.mem_write(suc, bytes([0]))
    m.uc.mem_write(shr, bytes([4]))
    m.uc.mem_write(den, bytes([5]))
    m.uc.mem_write(ta, bytes([4]))
    m.uc.mem_write(ii, struct.pack('<i', -1))

    add = {'name': 'CGameObjectArray::Add', 'kind': 'code',
           'addr': addrs['add_' + side], 'conv': 'thiscall',
           'nargs': 3, 'pop': 12}
    if inp['add'] == 'success':
        add['default'] = {'writes': [(0, [inp['pid']])], 'ret': 0}
    else:
        add['default'] = {'writes': [(0, [0xFFFFFFFF])], 'ret': 5}
    m.add_stub(add)

    gs = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': addrs['gs_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          'arg_masks': [None, None, 0xFF, 0, None]}
    if inp['share'] == 'success':
        gs['default'] = {'writes': [(2, [pobj])], 'ret': 0}
    else:
        gs['default'] = {'ret': 5}
    m.add_stub(gs)

    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['rs_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0},
                'arg_masks': [None, None, 0xFF, None]})

    gd = {'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
          'addr': addrs['gd_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16, 'default': {'writes': [(2, [pobj])], 'ret': 0},
          'arg_masks': [None, None, 0xFF, 0, None]}
    if inp['deny'] == 'retry':
        gd['rets'] = [5, 4]  # DENIED, SHARED; third call exhausts to 0 = SUCCESS
    m.add_stub(gd)

    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['rd_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0},
                'arg_masks': [None, None, 0xFF, None]})

    m.add_stub({'name': 'CGameObject::AddToArea', 'kind': 'code',
                'addr': addrs['ata_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16, 'default': {'ret': 0},
                'arg_masks': [None, None, None, None, 0xFF]})

    m.add_stub({'name': 'CProjectile::DeliverEffects', 'kind': 'code',
                'addr': DELIV, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CProjectile::~CProjectile(deleting)', 'kind': 'code',
                'addr': DTORV, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    m.add_stub({'name': 'CProjectile::CallBack', 'kind': 'code',
                'addr': CBV, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CGameObject::GetPos', 'kind': 'code',
                'addr': POSV, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': cpt}})

    if side == 'orig':
        # exe-inlined PlaySound block; ours replaces it with one PlaySoundA
        # call, so every sound call is inline_ok on both sides.
        for name, addr, nargs, pop, masks in (
                ('CSound::Stop', 0x7AA910, 0, 0, [0]),
                ('CResRef::operator!=', 0x78AB40, 1, 4, [None, None]),
                ('CSound::SetResRef', 0x4EBF40, 3, 12, [0, None, None, None]),
                ('CSound::SetLoopingFlag', 0x7AA690, 1, 4, [0, None]),
                ('CSound::SetChannel', 0x7AA4B0, 2, 8, [0, None, None]),
                ('CSound::Play', 0x7A9DB0, 4, 16, [0, None, None, None, None])):
            spec = {'name': name, 'kind': 'code', 'addr': addr,
                    'conv': 'thiscall', 'nargs': nargs, 'pop': pop,
                    'inline_ok': True, 'arg_masks': masks}
            if name == 'CResRef::operator!=':
                spec['default'] = {'ret': 1}  # planted ref is non-empty
            else:
                spec['default'] = {'ret': 0}
            m.add_stub(spec)
    else:
        m.add_stub({'name': 'CProjectile::PlaySoundA', 'kind': 'code',
                    'addr': addrs['ps_ours'], 'conv': 'thiscall',
                    'nargs': 3, 'pop': 12, 'inline_ok': True,
                    'arg_masks': [0, None, None, None],
                    'default': {'ret': 0}})

    return m


W = dict(src=0x4321, tgt=0x1234, cbid=0x777, tpx=100, tpy=80,
         px=300, py=200, pid=0x2222, add='success', share='success',
         deny='success')

SETS = {
    'full-target': dict(W),
    'no-target': dict(W, tgt=-1),
    'share-denied': dict(W, share='denied'),
    'add-denied': dict(W, add='denied'),
    'deny-retry': dict(W, deny='retry'),
    'callback-invalid': dict(W, cbid=-1),
}
