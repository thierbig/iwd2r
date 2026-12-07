"""0x57D230 CProjectile850F9C::Fire (type-2 projectile: fire-time share +
sound + spawn).

Shape (exe 0x57D230-0x57D386, frameless; ours 0x6D4D80, ebp frame):

    store source/target/pArea: exe [this+0x72]/[+0x76]/[+0xEA],
        ours [this+0x7C]/[+0x80]/[+0x108] (field_map bridges all).
    rc = GetShare(TARGET ARG, THREAD_ASYNCH, &out, INFINITE) 0x599A50
        over chitin -> +0x1C54 game -> +0x372C array (g2 seam).  The id
        is the RAW target argument (exe mov eax,[esp+0xc] at entry),
        not the stored m_targetId.  Flags: exe xor edx,edx / mov
        dl,[0x851873] (0x57D25c, clean); ours mov cl,[0xC5683F] into
        the dirty outlined-accessor ECX (0x6D4DC6) -> 0xFF mask.
        &out REUSES a consumed argument slot: exe lea edx,[esp+0x28]
        (0x57D262, after push -1) = its target-arg slot E+0xC; ours lea
        edx,[ebp+0xC] = its source-arg slot.  Different recorded
        addresses -> masked 0; the stub still writes pObject THROUGH
        each side's real pointer and both sides reload pObject from
        that same slot afterwards (exe mov ecx,[esp+0x24]; ours mov
        ecx,[ebp+0xC]) -- the GetPos receiver compares clean.
    rc != SUCCESS (cmp al,[0x85186C] / [0xC56838], byte-equal statics):
        plain epilogue -- NO GetPos, NO ReleaseShare, NO delete.
    pObject->GetPos() (fake pvtbl slot +0x1C, rets a shared ptblob
        planted gx/gy pre-run): exe 0x41E1E0 is `lea eax,[ecx+6]; ret`
        (this+6), ours 0x5993C0 `lea eax,[ecx+8]; ret` (this+8) -- a
        REAL CGameObject m_pos layout drift, but the stub never runs
        either body; noted for the report, not waived here.
    ReleaseShare(m_targetId, THREAD_ASYNCH, -1) 0x599E70: id = the
        STORED member ([this+0x76] / [+0x80]); flags CLEAN both sides
        (exe xor edx,edx/mov dl; ours movzx ecx) -> no mask.
    GetSourcePosition(m_sourceId, &ptStart, 1) 0x52A640 -- cdecl
        STATIC (callee pops nothing; exe add esp,0xC / ours add
        esp,0xC).  &ptStart: exe E-8 (a true local), ours ebp-8 -- the
        stub writes sx/sy through each side's real pointer into the
        STACK region (drives every later read, dropped from the
        replay); &ptStart masked.  ours zero-inits the ptStart locals
        first (mov [ebp-8],0 / [ebp-4],0); the exe leaves them
        uninitialized -- GSP overwrites both dwords before any read,
        and pre-run stack content is not compared.
    Play(ptStart.x, ptStart.y, 0, 0) 0x7A9DB0: receiver = the EMBEDDED
        m_sound -- exe lea ecx,[this+0xEE] (0x57D2eb), ours lea
        ecx,[this+0x10C] (0x6D4E32): REAL 0xEE -> 0x10C drift, receiver
        masked 0 (documented here, not waived -- it is the same CSound
        member, field_mapped cannot bridge a stub receiver).  Args
        x/y/0/0 clean both sides.
    rc2 = Add(&m_id, this, -1) on the array (g2 seam): &m_id exe lea
        ecx,[this+0x5C] vs ours [this+0x64] -> masked; the stub writes
        newid THROUGH each side's real pointer into the this-region
        (field-mapped m_id store, the drift bridged).  rc2 != SUCCESS:
        the self-delete arm -- exe guards with `test esi,esi / je`
        (0x57D322, DEAD: esi = this, already dereferenced); ours has
        no guard (c529950 precedent).  dtor(delete flag 1) through
        this's fake vtable slot 0, anchors = the real per-class scalar
        deleting dtors (exe 0x57CE60 / ours ??_ECProjectile850F9C).
    SUCCESS: AddToArea(pArea, &ptStart, nHeight, LIST_FRONT) 0x4C7BE0.
        &ptStart: exe lea edx,[esp+0x10] = E-8, ours lea eax,[ebp-8] =
        E-12 -> masked (raw index 2: [this, pArea, &ptStart, ...]).
        nType arg = LIST_FRONT (exe xor eax,eax/mov al,[0x84C50C]; ours
        movzx of 0xC563EC -- byte-equal statics) clean.  Then stores:
        m_targetPos = ptblob x/y (exe [this+0xC8]/[+0xCC]; ours
        [+0xE4]/[+0xE8]); m_posExactX = ptStart.x << RESOLUTION_INC
        (exe movzx ecx,word [0x85EB66] = 10; ours movzx of 0xC615B4 =
        10, byte-equal; 32-bit shl wrap pinned by the 'edges' set:
        0x40000000 << 10 truncates to 0 on BOTH sides); m_posExactY =
        (ptStart.y << 10 << 2) / 3 via the imul 0x55555556 + shr
        31/add sign fix -- identical instruction sequences both sides.
        FINALLY DeliverEffects() through vtable slot +0x78 (NO
        override either side: exe 0x84D7B8-family base slot; ours
        ?DeliverEffects@CProjectile@@UAEXXZ).  Store ORDER differs
        (exe 0x9C,0xA0,0xC8,0xCC; ours 0xB8,0xE4,0xBC,0xE8) --
        final_state replay is order-independent.  ours spills the
        GetPos y into its target arg slot [ebp+0x10] -- a stack write,
        dropped from the replay.
    ret 0x1C both sides (7 stack slots; nType read as a SHORT nowhere).

Survey note "walks game object array" CONFIRMED TRUE for this body:
GetShare + Add + ReleaseShare all dispatch over the g2 chain.  ours
also zero-inits ptStart; exe leaves the locals uninitialized -- both
overwritten by the GSP stub before any read; no uninitialized-memory
mimicry either way.  Statics (SUCCESS/THREAD_ASYNCH/RESOLUTION_INC/
LIST_FRONT) pefile-verified byte-equal in both PEs -- no planting
(c509b80 statics rule).  Returns 'void'.

SETS cover:
  basic       GetShare SUCCESS, Add SUCCESS: the full seven-call path.
  zero        all args 0, blob 0: same path, zero stores.
  neg         -1/-2/-3 ids/area, negative sx/sy/gx, INT_MIN gy: sign
              handling through the shifts and the /3 sign fix.
  share-fail  GetShare DELETED(2): plain epilogue -- NO ReleaseShare,
              NO GetPos, NO Play, NO Add, NO delete.
  add-fail    Add DELETED(2): ReleaseShare/GSP/Play all ran, then the
              self-delete dtor(1) -- NO AddToArea, NO stores.
  edges       extreme tx/ty/nHeight, nType pad garbage 0xABCD8000,
              sx = 0x40000000 (pins the shl wrap to 0), newid
              0x80000001: unread-arg + shift-wrap corners.
"""

import struct
from pathlib import Path

THIS_SIZE = 0x1B0             # ours stores through +0x10C; exe +0xCC
VTBL_SIZE = 0x100             # this: slot 0 dtor + slot 0x78 Deliver
PVTBL_SIZE = 0x100            # pObject: slot 0x1C GetPos

CASE = {
    'name': 'CProjectile850F9C::Fire',
    'short': '850F9C::Fire',
    'exe': 0x57D230,
    'ours': 'CProjectile850F9C::Fire',
    'convention': 'thiscall',
    'this_class': 'CProjectile850F9C',
    'this_size': THIS_SIZE,
    'members': ('m_id', 'm_sourceId', 'm_targetId', 'm_pArea',
                'm_posExactX', 'm_posExactY', 'm_targetPos'),
    'field_mapped': True,
    'extra': {
        'chitin_orig': 0x8CF6DC,   # g_pBaldurChitin (share chain)
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'getshare_orig': 0x599A50,
        'getshare_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'relshare_orig': 0x599E70,
        'relshare_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        # pvtbl slot +0x1C GetPos: exe hooks its real 0x41E1E0 (never
        # runs -- stubbed; its body's this+6 vs ours this+8 is a REAL
        # CGameObject m_pos drift, noted in the docstring); ours its
        # real virtual ?GetPos@CGameObject@@UAEAAVCPoint@@XZ.
        'getpos_orig': 0x41E1E0,
        'getpos_ours': ('map', '?GetPos@CGameObject@@UAEAAVCPoint@@XZ'),
        'gsp_orig': 0x52A640,
        'gsp_ours': ('map', '?GetSourcePosition@CProjectile@@SAXHAAVCPoint@@E@Z'),
        'play_orig': 0x7A9DB0,
        'play_ours': ('map', '?Play@CSound@@QAEHHHHH@Z'),
        'add_orig': 0x59A0F0,
        'add_ours': ('map', '?Add@CGameObjectArray@@QAEEPAHPAVCGameObject@@I@Z'),
        'ata_orig': 0x4C7BE0,
        'ata_ours': ('map', '?AddToArea@CGameObject@@UAEXPAVCGameArea@@ABVCPoint@@HE@Z'),
        # this's vtable slot 0: the per-class scalar deleting dtor
        # (delete flag 1 on the Add-fail arm).
        'dtor_orig': 0x57CE60,
        'dtor_ours': ('map', '??_ECProjectile850F9C@@UAEPAXI@Z'),
        # this's vtable slot +0x78 DeliverEffects: no override either
        # side (exe holds the base vtable 0x84D7B8 slot; ours its real
        # base ?DeliverEffects@CProjectile@@UAEXXZ).
        'deliv_orig': 0x52A1A0,
        'deliv_ours': ('map', '?DeliverEffects@CProjectile@@UAEXXZ'),
    },
    'returns': 'void',
}

W = dict(pArea=0x112233, source=0x1234, target=0x5678,
         tx=100, ty=200, nHeight=30, nType=1,
         sx=11, sy=13, gx=7, gy=9,
         newid=0x3456, share=(), addfail=False, tstop=0, tcast=0)

SETS = {
    # GetShare SUCCESS + Add SUCCESS: full seven-call path
    'basic': dict(W),
    # all-zero args and blobs: same path, zero stores
    'zero': dict(W, pArea=0, source=0, target=0, tx=0, ty=0, nHeight=0,
                 nType=0, sx=0, sy=0, gx=0, gy=0, newid=0),
    # -1/-2/-3 ids/area, negative sx/sy/gx, INT_MIN gy
    'neg': dict(W, pArea=0xFFFFFFFD, source=0xFFFFFFFF,
                target=0xFFFFFFFE, nHeight=0xFFFFFFF9, nType=0xFFFFFFFE,
                sx=0xFFFFFFFB, sy=0xFFFFFFF7, gx=0xFFFFFFFD,
                gy=0x80000000, newid=0xFFFFFFFD),
    # GetShare DELETED(2): plain epilogue, nothing else runs
    'share-fail': dict(W, share=(2,)),
    # Add DELETED(2): self-delete dtor(1), no AddToArea/stores
    'add-fail': dict(W, addfail=True),
    # extremes + shift-wrap + pad garbage in the unread nType slot
    'edges': dict(W, tx=0x7FFFFFFF, ty=0x80000000, nHeight=0x7FFFFFFF,
                  nType=0xABCD8000, sx=0x40000000, sy=0x7FFFFFFF,
                  gx=0x7FFFFFFF, gy=0x80000000, newid=0x80000001),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    import g2

    g2.AUX_PTR[0] = g2.AUX_LO
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        g2offs = g2.ours_g2_offsets(pdb)
    else:
        g2offs = None

    BLK_PTR[0] = BLK_LO
    # same order both sides -> same absolute addresses -> pointers compare
    this = blk_alloc(THIS_SIZE)
    vtbl = blk_alloc(VTBL_SIZE)
    pobject = blk_alloc(0x40)              # fetched object (GetShare &out)
    pvtbl = blk_alloc(PVTBL_SIZE)          # pObject's fake vtable: +1C GetPos
    ptblob = blk_alloc(8)                  # CPoint the GetPos stub rets
    # seven scalar stack slots: pArea, source, target, targetPos.x,
    # targetPos.y, nHeight, nType (the SHORT pushed as a padded dword)
    blocks = [blk_alloc(4) for _ in range(7)]
    names = ('pArea', 'source', 'target', 'tx', 'ty', 'nHeight', 'nType')
    args = [(n, b, 4, 'val') for n, b in zip(names, blocks)]

    m = Machine(side, pe, addrs[side], 'thiscall', this, THIS_SIZE, args)
    m.uc.mem_map(g2.AUX_LO, g2.AUX_SZ)     # g2 seam region ('other')
    chitin = g2.aux_alloc(g2.CHITIN_SZ)
    game = g2.aux_alloc(g2.GAME_SZ)

    off = ctx['off'][side]
    if side == 'orig':
        # frozen listing offsets (0x57D230: +0x72/76 stores, +0xEA,
        # +0x9C/A0/C8/CC stores, +0x5C lea)
        assert off['m_id'] == 0x5C
        assert off['m_sourceId'] == 0x72
        assert off['m_targetId'] == 0x76
        assert off['m_pArea'] == 0xEA
        assert off['m_posExactX'] == 0x9C
        assert off['m_posExactY'] == 0xA0
        assert off['m_targetPos'] == 0xC8
    else:
        # live pdb offsets; field_map bridges all seven (real drift)
        assert off['m_id'] == 0x64
        assert off['m_sourceId'] == 0x7C
        assert off['m_targetId'] == 0x80
        assert off['m_pArea'] == 0x108
        assert off['m_posExactX'] == 0xB8
        assert off['m_posExactY'] == 0xBC
        assert off['m_targetPos'] == 0xE4
    m.set_this(0, struct.pack('<I', vtbl))
    m.set_this(off['m_sourceId'], struct.pack('<I', inp['source']))
    m.set_this(off['m_targetId'], struct.pack('<I', inp['target']))

    # chitin -> CInfGame -> +0x372C array on both sides (tstop/tcast 0)
    game_pad, _arrobj = g2.plant_g2(m, side, addrs, game, chitin, inp,
                                    offs=g2offs)

    # fake vtables: only the slots the code's displacements name hold
    # per-side stub anchors; the rest is a loud sentinel.  ours' anchors
    # are its real mapped callees, so ours' plant equals its true vtable
    # content at the live slots.
    slots = {0: addrs['dtor_' + side], 0x78: addrs['deliv_' + side]}
    for s in range(0, VTBL_SIZE, 4):
        m.uc.mem_write(vtbl + s,
                       struct.pack('<I', slots.get(s, 0xDEADBEEF)))
    m.uc.mem_write(this, struct.pack('<I', vtbl))
    pslots = {0x1C: addrs['getpos_' + side]}
    for s in range(0, PVTBL_SIZE, 4):
        m.uc.mem_write(pvtbl + s,
                       struct.pack('<I', pslots.get(s, 0xDEADBEEF)))
    m.uc.mem_write(pobject, struct.pack('<I', pvtbl))
    # the ptblob the GetPos stub returns, planted pre-run (never
    # compared; its x/y feed the m_targetPos stores on both sides)
    m.uc.mem_write(ptblob, struct.pack('<II', inp['gx'], inp['gy']))

    for n in names:
        m.set_arg(n, 0, struct.pack('<I', inp[n]))

    # GetShare(id=target arg, THREAD_ASYNCH, &out, INFINITE): flags at
    # BYTE width (ours pushes dirty ecx, exe xor-clears edx); &out
    # masked (exe reuses its target-arg slot E+0xC, ours its
    # source-arg slot).  The stub writes pObject THROUGH each side's
    # real pointer; both sides reload pObject from that slot.
    hit = {'writes': [(2, [pobject])], 'ret': 0}
    gs = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': addrs['getshare_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16, 'default': hit,
          'arg_masks': [None, None, 0xFF, 0, None]}
    if inp['share']:
        gs['rets'] = list(inp['share'])   # DELETED scripting
    m.add_stub(gs)
    # ReleaseShare(m_targetId, THREAD_ASYNCH, -1): flags CLEAN both
    # sides (exe xor, ours movzx)
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['relshare_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0}})
    # pObject->GetPos() through the fake pvtbl slot +0x1C: rets the
    # shared ptblob (same address both sides)
    m.add_stub({'name': 'CGameObject::GetPos', 'kind': 'code',
                'addr': addrs['getpos_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': ptblob}})
    # GetSourcePosition(m_sourceId, &ptStart, TRUE): cdecl STATIC --
    # the callee pops nothing (both sides add esp,0xC).  &ptStart
    # masked (exe E-8 local vs ours ebp-8); the stub writes sx/sy
    # through each side's real pointer into the stack region (drives
    # the reads, dropped from the replay).
    m.add_stub({'name': 'CProjectile::GetSourcePosition', 'kind': 'code',
                'addr': addrs['gsp_' + side], 'conv': 'cdecl',
                'nargs': 3, 'pop': 0, 'arg_masks': [None, 0, None],
                'default': {'writes': [(1, [inp['sx'], inp['sy']])],
                            'ret': 0}})
    # m_sound.Play(ptStart.x, ptStart.y, 0, 0): receiver = the embedded
    # CSound at exe +0xEE / ours +0x10C (real drift) -> masked 0; args
    # clean both sides
    m.add_stub({'name': 'CSound::Play', 'kind': 'code',
                'addr': addrs['play_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16, 'arg_masks': [0, None, None,
                                                     None, None],
                'default': {'ret': 0}})
    # Add(&m_id, this, -1) on the array: &m_id masked (exe +0x5C lea vs
    # ours +0x64 lea) -- the stub writes newid THROUGH each side's
    # real pointer into the this-region (field-mapped m_id store)
    hit = {'writes': [(0, [inp['newid']])], 'ret': 0}
    ad = {'name': 'CGameObjectArray::Add', 'kind': 'code',
          'addr': addrs['add_' + side], 'conv': 'thiscall',
          'nargs': 3, 'pop': 12, 'default': hit,
          'arg_masks': [None, 0, None, None]}
    if inp['addfail']:
        ad['rets'] = [2]                  # DELETED -> self-delete arm
    m.add_stub(ad)
    # AddToArea(pArea, &ptStart, nHeight, LIST_FRONT): &ptStart masked
    # (raw index 2; exe E-8 vs ours E-12); pArea/nHeight clean, nType
    # arg is LIST_FRONT from byte-equal statics on both sides
    m.add_stub({'name': 'CGameObject::AddToArea', 'kind': 'code',
                'addr': addrs['ata_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, 0, None, None],
                'default': {'ret': 0}})
    # scalar deleting dtor(delete flag): receiver = this, one stack arg
    m.add_stub({'name': '~CProjectile850F9C', 'kind': 'code',
                'addr': addrs['dtor_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    # DeliverEffects() through vtable slot +0x78: receiver = this, no
    # stack args
    m.add_stub({'name': 'CProjectile::DeliverEffects', 'kind': 'code',
                'addr': addrs['deliv_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    return m
