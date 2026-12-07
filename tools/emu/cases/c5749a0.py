"""0x5749A0 CProjectileArea850078::ApplyToTargets (charge-ending projectile).

Shape (exe 0x5749A0-0x574A68, /tmp/task97-nsb10c/a78.txt):

    if (!targets.empty())                        -- VC6 list: head ptr at
        CreateSecondary(targets.front());        [arg0+4], empty <=> the
        return;                                  sentinel's next == itself
    rc = GetShare(m_sourceId, THREAD_ASYNCH, &out, INFINITE)
        on g_pBaldurChitin -> +0x1C54 game -> +0x372C array (0x599A50;
        stubbed; THREAD_ASYNCH byte [0x851873] = 0 both sides --
        pefile-verified byte-equal statics, no planting, c4668b0 rule).
        The exe pushes the flags arg CLEAN (xor edx,edx / mov dl at
        0x5749d0); ours (0x6d8365) loads the static into cl of ECX still
        holding the GetObjectArray leftover -> compare the flags arg at
        BYTE width (0xFF mask).  The &out slot: exe lea edx,[esp+0xc]
        (0x5749d8) = its OWN arg0 stack slot; ours lea edx,[ebp+0x8]
        (0x6d836b) = the same arg0 slot through its ebp frame -- both
        stack, different recorded addresses -> mask (the stub still
        writes the sprite THROUGH each side's real pointer, and both
        sides reload pObject from that slot afterwards).
    rc != SUCCESS (0x5749f3 jne): plain epilogue, NO ReleaseShare.
    pObject->GetObjectType() (0x5749fb call dword ptr [eax+4], cmp
        al,0x31 immediate; ours compares its real static
        ?TYPE_SPRITE@CGameObject@@2EB @0xC563E7 = 0x31, byte-equal):
        stubbed at the fake vtable slot +4.  Exe anchor 0x599C70 = the
        exe's real GetDeny (mapped, off-path); ours hooks its real
        virtual GetObjectType 0x5993B0.
    type == TYPE_SPRITE: StartSpriteEffect(2, 0, 30, FALSE) 0x708280
        (the exe xor-loads the 2/0 from byte statics [0x85BB4B]=2 /
        [0x85BB4E]=0, pefile-verified; ours pushes the same values as
        clean immediates -> args compare in full) then
        FeedBack(FEEDBACK_STATICCHARGEEND=87, 0, 0, 0, -1, 0, 0)
        0x7349A0 (the exe xor-loads the word into cx; ours movzx of its
        real static ?FEEDBACK_STATICCHARGEEND@CGameSprite@@2EB
        @0xC57354 = 0x57, pefile-verified byte-equal -> clean, no mask).
    ReleaseShare(m_sourceId, THREAD_ASYNCH, INFINITE) 0x599E70
        (0x574a41) runs on EVERY SUCCESS path (type-mismatch included),
        never on non-SUCCESS; flags CLEAN on both sides (exe xor, ours
        movzx) -> no mask.

LAYOUT DRIFT (real finding, reconciled by field_map -- NOT waived):
the exe reads m_sourceId at [this+0x72]; ours reads it at [this+0x7C]
(src/CProjectile.h's /* 0072 */ comment is stale against the compiled
MSVC layout, drift +0x0A before m_sourceId; m_nRadius 0x2AE -> 0x2C8
drifts the same way).  CASE['field_mapped'] bridges the planted member
(layout.field_map joins the header's exe comments with the pdb; exe_only/
ours_only both empty), exactly like c4029f0.  ours' pObject->GetArea()
reads the area pointer at [pObject+0x14] where the exe inlines
[pObject+0x12] (0x574af0) -- but 0x5749A0 never reads the area, so both
blobs carry the pointer at BOTH offsets here (850114's case needs the
dual plant).

ours (src/CProjectileArea.cpp 850078::ApplyToTargets): same shape;
GetShare/ReleaseShare/StartSpriteEffect/FeedBack/CreateSecondary
stubbed at their ('map', ...) addresses; the typecheck goes through the
planted fake vtable; the g2 seam's outlined GetObjectGame/GetObjectArray
accessors run REAL unstubbed (trivial-accessor rule, c432a10/c509b80
precedent).

Seams: g2.plant_g2 dual-plants chitin -> CInfGame -> +0x372C array
(inp['tstop']/inp['tcast'] planted 0 -- no time-stop gate here).  The
targets list cannot share bytes between the sides (exe VC6 list = head
POINTER at [arg0+4] with a pointer-walk empty test; ours = _Myhead at
[arg0+0] with a _Mysize empty test), so the sentinel and node blobs are
planted per-side INSIDE the same 'targets' arg block (pre-run plants
never enter the compare; only runtime writes do, and none touch the
list) with arg0 = the same block address on both sides.

this is allocated 0x90 (exe reads up to +0x72, ours to +0x7C; both
READ-ONLY).  Returns 'void'.

SETS cover:
  list         non-empty list: CreateSecondary(front) ONLY -- no
               GetShare, no FeedBack, no ReleaseShare (0x5749bf ret).
  sprite       empty list, GetShare SUCCESS, type 0x31:
               StartSpriteEffect + FeedBack(87) + ReleaseShare (the
               common path).
  not-sprite   type 0x20: NO StartSpriteEffect/FeedBack, ReleaseShare
               STILL runs (0x574a00 jne target).
  denied       GetShare DENIED(5): plain epilogue -- NO ReleaseShare
               (0x5749f3 jne; unlike CMessage51::Run there is no retry).
  fail         GetShare DELETED(2): same epilogue.
  edges        id 0xFFFFFFFF through the full sprite path (all three
               recorded calls carry the -1 id).
"""

import struct
from pathlib import Path

THIS_SIZE = 0x90
OBJ_SIZE = 0x40
AREA_SIZE = 0x48                         # areaType byte read at +0x40
LIST_SIZE = 0x30                         # list obj + sentinel + node

CASE = {
    'name': 'CProjectileArea850078::ApplyToTargets',
    'short': '850078::ApplyToTargets',
    'exe': 0x5749A0,
    'ours': 'CProjectileArea850078::ApplyToTargets',
    'convention': 'thiscall',
    'this_class': 'CProjectileArea850078',
    'this_size': THIS_SIZE,
    'members': ('m_sourceId',),
    'field_mapped': True,
    'extra': {
        'chitin_orig': 0x8CF6DC,   # g_pBaldurChitin (share chain)
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'getshare_orig': 0x599A50,
        'getshare_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'relshare_orig': 0x599E70,
        'relshare_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        # vtable slot +0x98 CreateSecondary: exe hooks its REAL override
        # body 0x5701E0 (both exe vtables hold it); ours its real
        # ?CreateSecondary@CProjectileArea@@UAEXH@Z.
        'csec_orig': 0x5701E0,
        'csec_ours': ('map', '?CreateSecondary@CProjectileArea@@UAEXH@Z'),
        # vtable slot +4 type check on the fetched object: exe hooks
        # GetDeny 0x599C70 (mapped, never executed by 0x5749A0); ours
        # hooks its real virtual GetObjectType.
        'gettype_orig': 0x599C70,
        'gettype_ours': ('map', '?GetObjectType@CGameObject@@UAEEXZ'),
        'sse_orig': 0x708280,
        'sse_ours': ('map', '?StartSpriteEffect@CGameSprite@@QAEXEEEE@Z'),
        'fb_orig': 0x7349A0,
        'fb_ours': ('map', '?FeedBack@CGameSprite@@QAEXGHHHHHH@Z'),
    },
    'returns': 'void',
}

W = dict(id=0x1234, stype=0x31, empty=True, value=0x11223344,
         share=(), tstop=0, tcast=0)

SETS = {
    # non-empty list: CreateSecondary(front) ONLY, early return
    'list': dict(W, empty=False),
    # empty list, SUCCESS, sprite: SSE + FeedBack(87) + ReleaseShare
    'sprite': dict(W),
    # type 0x20: no SSE/FeedBack, ReleaseShare still runs
    'not-sprite': dict(W, stype=0x20),
    # DENIED(5): plain epilogue, NO ReleaseShare
    'denied': dict(W, share=(5,)),
    # DELETED(2): same epilogue
    'fail': dict(W, share=(2,)),
    # id -1 through the full sprite path
    'edges': dict(W, id=0xFFFFFFFF),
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
    pobject = blk_alloc(OBJ_SIZE)          # fetched object (GetShare &out)
    vtbl = blk_alloc(0x100)                # this's fake vtable: +0x98 csec
    pvtbl = blk_alloc(0x100)               # pObject's fake vtable: +4 type
    area = blk_alloc(AREA_SIZE)
    targets = blk_alloc(LIST_SIZE)         # list obj L + sentinel H + node N

    m = Machine(side, pe, addrs[side], 'thiscall', this, THIS_SIZE,
                [('targets', targets, LIST_SIZE, 'ref')])
    m.uc.mem_map(g2.AUX_LO, g2.AUX_SZ)     # g2 seam region ('other')
    chitin = g2.aux_alloc(g2.CHITIN_SZ)
    game = g2.aux_alloc(g2.GAME_SZ)

    off = ctx['off'][side]
    if side == 'orig':
        # frozen listing offset (a78.txt 0x5749dd / 0x574a47)
        assert off['m_sourceId'] == 0x72
    else:
        # live pdb offset; field_map bridges 0x72 -> 0x7C (real drift)
        assert off['m_sourceId'] == 0x7C
    m.set_this(0, struct.pack('<I', vtbl))
    m.set_this(off['m_sourceId'], struct.pack('<I', inp['id']))

    # chitin -> CInfGame -> +0x372C array on both sides (tstop/tcast
    # planted 0; no time-stop gate in 0x5749A0)
    game_pad, _arrobj = g2.plant_g2(m, side, addrs, game, chitin, inp,
                                    offs=g2offs)

    # fake vtables: only the slots the code's displacements name hold
    # per-side stub anchors; the rest is a loud sentinel.  ours' anchors
    # are its real mapped callees, so ours' plant equals its true vtable
    # content at the live slot.
    slots = {0x98: addrs['csec_' + side]}
    for s in range(0, 0x100, 4):
        m.uc.mem_write(vtbl + s,
                       struct.pack('<I', slots.get(s, 0xDEADBEEF)))
    m.uc.mem_write(this, struct.pack('<I', vtbl))
    pslots = {0x4: addrs['gettype_' + side]}
    for s in range(0, 0x100, 4):
        m.uc.mem_write(pvtbl + s,
                       struct.pack('<I', pslots.get(s, 0xDEADBEEF)))
    m.uc.mem_write(pobject, struct.pack('<I', pvtbl))
    # the area pointer: exe inlines [pObject+0x12], ours' real trivial
    # GetArea 0x599370 reads [pObject+0x14] (0x5749A0 itself never reads
    # it; planted at both offsets so one blob serves both sides)
    m.uc.mem_write(pobject + 0x12, struct.pack('<I', area))
    m.uc.mem_write(pobject + 0x14, struct.pack('<I', area))

    # targets list: exe VC6 shape is head POINTER at L+4, sentinel at H,
    # empty <=> [H]==H, value at [N+8]; ours is _Myhead at L+0, _Mysize
    # at L+4, head->_Next at [H], value at [N+8].  Pre-run plants (never
    # compared; only runtime writes are, and none touch the list).
    node = inp['value']
    if side == 'orig':
        m.uc.mem_write(targets + 4, struct.pack('<I', targets + 0x10))
        m.uc.mem_write(targets + 0x10,
                       struct.pack('<III',
                                   targets + 0x20 if not inp['empty']
                                   else targets + 0x10,
                                   targets, targets))
    else:
        m.uc.mem_write(targets, struct.pack('<II', targets + 0x10,
                                            0 if inp['empty'] else 1))
        m.uc.mem_write(targets + 0x10,
                       struct.pack('<III', targets + 0x10, targets, node))
    m.uc.mem_write(targets + 0x20, struct.pack('<III', targets + 0x10,
                                               targets + 0x10, node))

    # GetShare(id, THREAD_ASYNCH, &out, INFINITE): masks -- flags arg at
    # BYTE width (ours pushes ecx dirty, exe xor-clears edx); &out is the
    # arg0 stack slot on both sides but at different recorded addresses
    # (exe esp-relative E+4 vs ours ebp+8) -> masked.  The stub writes
    # the sprite THROUGH each side's real pointer, and both sides reload
    # pObject from that slot afterwards.
    hit = {'writes': [(2, [pobject])], 'ret': 0}
    gs = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': addrs['getshare_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16, 'default': hit,
          'arg_masks': [None, None, 0xFF, 0, None]}
    if inp['share']:
        gs['rets'] = list(inp['share'])   # DENIED/DELETED scripting
    m.add_stub(gs)
    # ReleaseShare(id, THREAD_ASYNCH, INFINITE): flags CLEAN both sides
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['relshare_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0}})
    # CreateSecondary(LONG nTargetId): receiver = this, arg = front value
    m.add_stub({'name': 'CProjectileArea::CreateSecondary', 'kind': 'code',
                'addr': addrs['csec_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    # type check through the fetched object's vtable slot +4
    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': addrs['gettype_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'default': {'ret': inp['stype']}})
    # StartSpriteEffect(BYTE, BYTE, BYTE, BOOL): receiver = sprite, all
    # clean both sides (exe xor-loads statics 2/0; ours immediates)
    m.add_stub({'name': 'CGameSprite::StartSpriteEffect', 'kind': 'code',
                'addr': addrs['sse_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16, 'default': {'ret': 0}})
    # FeedBack(WORD, int x6): receiver = sprite, all clean both sides
    m.add_stub({'name': 'CGameSprite::FeedBack', 'kind': 'code',
                'addr': addrs['fb_' + side], 'conv': 'thiscall',
                'nargs': 7, 'pop': 28, 'default': {'ret': 0}})
    return m
