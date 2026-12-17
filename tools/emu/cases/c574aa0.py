"""0x574AA0 CProjectileArea850114::ApplyToTargets (fire-area projectile).

Shape (exe 0x574AA0-0x574B7C, /tmp/task97-nsb10c/a78.txt; ours 0x6D8420,
/tmp/task97-nsb10c/ours_a0.txt):

    rc = GetShare(m_sourceId, THREAD_ASYNCH, &out, INFINITE) 0x599A50
        via chitin 0x8CF6DC -> +0x1C54 game -> +0x372C array.  Flags arg:
        exe xor-clears edx (0x574ab0); ours (0x6d8439) loads the
        THREAD_ASYNCH static [0xC5683F] into dl of EDX holding the
        outlined-accessor leftover -> compare BYTE width.  &out: exe
        reserves a local with push ecx and takes lea ecx,[esp+0xc]
        (0x574aba) = that E-4 slot; ours lea ecx,[ebp-0x4] (0x6d843f) --
        both stack, different recorded addresses -> mask (the stub still
        writes the object THROUGH each side's real pointer).
    rc != SUCCESS (0x574ad5 jne): epilogue, NO typecheck, NO area read,
        NO ReleaseShare.
    typecheck pObject->GetObjectType() through fake vtable +4, cmp
        al,0x31 (exe immediate; ours static 0xC563E7 byte-equal).
        RECEIVER-side difference pinned here: the exe keeps esi = pObject
        iff sprite else NULL (jne 0x574af0 skips mov esi,eax), ours uses
        cmove esi,ecx to the same effect.  Then pObject AREA pointer is
        read at [pObject+0x12] INLINE by the exe (0x574af0) -- even for
        non-sprites -- while ours calls its real trivial GetArea
        0x599370 (`mov eax,[ecx+0x14]; ret`, ILT 0x41efce) reading
        +0x14.  The object blob carries the pointer at BOTH offsets.
    outdoor test: bit0 of the area byte at [area+0x40] (exe test byte
        ptr [eax+0x40],1; ours identical offset -- area blob is plain
        CGameArea here, no drift).
    OUTDOOR (bit set), non-empty list: CreateSecondary(front) through
        this's fake vtable +0x98, then ReleaseShare -- the list wins.
    OUTDOOR, empty list, sprite: StartSpriteEffect(2, 0, 30, FALSE)
        0x708280 (exe xor-loads statics [0x85BB4B]=2/[0x85BB4E]=0;
        ours clean immediates) then FALLS THROUGH into the FeedBack arm.
    FeedBack(FEEDBACK_FIRERADIUS=144, 0, 0, 0, -1, 0, 0) 0x7349A0 at
        0x574b36: receiver = esi, which is NULL for a non-sprite --
        exe UB (ruling P4-10, ours' comment src/CProjectileArea.cpp
        1630-1632): ours BOUNDS it (indoor + non-sprite FeedBacks
        nothing).  The EXCLUDED set (indoor + non-sprite) is documented
        in the report, never exercised: "never copy undefined behaviour".
        Word static: exe cx=[0x85C152]=144, ours movzx of 0xC573C8=144
        (pefile-verified byte-equal) -> clean, no mask.
    ReleaseShare(m_sourceId, THREAD_ASYNCH, INFINITE) 0x599E70 at
        0x574b53 runs on EVERY SUCCESS path (after CreateSecondary, after
        FeedBack, and straight from the list-empty/non-sprite skips);
        flags CLEAN both sides (exe xor, ours movzx).

LAYOUT DRIFT (resolved by the task-107 CProjectile fix, NOT waived):
exe reads m_sourceId at [this+0x72], ours' live PDB now says 0x72 too
(the pre-fix +0x0A drift is gone; see c5749a0).  CASE['field_mapped']
stays on, field_map identity (exe_only/ours_only empty).  The pObject
area-pointer offset is no longer a drift either -- ours' accessor
indexes +0x12 like the exe inline since the task-107 CGameObject fix
-- the per-side plant is kept as belt-and-braces (pre-run plants never
compare).

Seams: g2.plant_g2 dual-plants chitin -> game -> array (tstop/tcast 0);
the per-side std::list plants live inside the same 'targets' arg block
(exe VC6 head-ptr at [arg0+4] + pointer-walk empty test; ours _Myhead at
[arg0+0] + _Mysize empty test -- same bytes cannot satisfy both, and
pre-run plants never enter the compare); outlined
GetObjectGame/GetObjectArray accessors run REAL unstubbed (trivial
accessor rule).  Returns 'void'.

SETS cover:
  list            outdoor, non-empty, sprite: CreateSecondary(front) +
                  ReleaseShare -- NO FeedBack (the exe jmps 0x574b53
                  straight past the FeedBack arm).
  sprite          outdoor, empty, sprite: StartSpriteEffect + FeedBack
                  (144, fall-through 0x574b31 -> 0x574b36) + ReleaseShare.
  not-sprite      outdoor, empty, type 0x20: NO StartSpriteEffect, NO
                  FeedBack (esi NULL -> 0x574b18 je), ReleaseShare only.
  indoors-sprite  indoor, list NON-EMPTY, sprite: the outdoor test fails
                  BEFORE the list walk (0x574af7 je) -> list ignored, NO
                  CreateSecondary, FeedBack(144) + ReleaseShare only.
  fail            GetShare DELETED(2): epilogue only -- not even the
                  area/typecheck reads happen.
  edges           indoor, empty, sprite, id -1: the indoor arm's
                  fall-through FeedBack path (exe 0x574b36 straight from
                  the skip, ours 0x6d84b1 je into 0x6d84b5) +
                  ReleaseShare(-1).

EXCLUDED (documented, never exercised): indoor + NON-sprite -- the exe
FeedBacks a NULL receiver there (UB, ruling P4-10); ours bounds it.  No
set may pin UB; see c5749a0's docstring for the shared fixture notes.
"""

import struct
from pathlib import Path

THIS_SIZE = 0x90
OBJ_SIZE = 0x40
AREA_SIZE = 0x48                         # outdoor bit0 read at +0x40
LIST_SIZE = 0x30                         # list obj + sentinel + node

CASE = {
    'name': 'CProjectileArea850114::ApplyToTargets',
    'short': '850114::ApplyToTargets',
    'exe': 0x574AA0,
    'ours': 'CProjectileArea850114::ApplyToTargets',
    'convention': 'thiscall',
    'this_class': 'CProjectileArea850114',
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
        # body 0x5701E0; ours its real
        # ?CreateSecondary@CProjectileArea@@UAEXH@Z.
        'csec_orig': 0x5701E0,
        'csec_ours': ('map', '?CreateSecondary@CProjectileArea@@UAEXH@Z'),
        # vtable slot +4 type check on the fetched object: exe hooks
        # GetDeny 0x599C70 (mapped, off-path for 0x574AA0); ours hooks
        # its real virtual GetObjectType.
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
         share=(), outdoor=True, tstop=0, tcast=0)

SETS = {
    # outdoor + non-empty: CreateSecondary(front) + ReleaseShare only
    'list': dict(W, empty=False),
    # outdoor + empty + sprite: SSE + FeedBack(144) + ReleaseShare
    'sprite': dict(W),
    # outdoor + empty + type 0x20: ReleaseShare only
    'not-sprite': dict(W, stype=0x20),
    # indoor + NON-EMPTY + sprite: list ignored (no CreateSecondary),
    # FeedBack(144) + ReleaseShare only
    'indoors-sprite': dict(W, outdoor=False, empty=False),
    # DELETED(2): epilogue only
    'fail': dict(W, share=(2,)),
    # indoor + empty + sprite + id -1: fall-through FeedBack path
    'edges': dict(W, outdoor=False, id=0xFFFFFFFF),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    import g2

    g2.AUX_PTR[0] = g2.AUX_LO
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        g2offs = g2.ours_g2_offsets(pdb)
        parea = layout.our_offsets(pdb, 'CGameObject')['m_pArea'][0]
    else:
        g2offs = None
        parea = 0x12                       # exe 0x574af0 (frozen listing)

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
        # frozen listing offset (a78.txt 0x574abf / 0x574b59)
        assert off['m_sourceId'] == 0x72
    else:
        # live pdb offset; exe-aligned since the task-107 CProjectile fix
        assert off['m_sourceId'] == 0x72
    m.set_this(0, struct.pack('<I', vtbl))
    m.set_this(off['m_sourceId'], struct.pack('<I', inp['id']))

    # chitin -> CInfGame -> +0x372C array on both sides (tstop/tcast 0)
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
    # the area pointer: exe INLINES the read at [pObject+0x12]
    # (0x574af0, unaligned dword); ours calls its real trivial GetArea
    # 0x599370 which reads [pObject+0x14].  The two dwords OVERLAP (bytes
    # 14/15 differ: 00 12 vs d0 02), so one blob cannot serve both --
    # planted per side (pre-run plants never compare).
    m.uc.mem_write(pobject + parea,
                   struct.pack('<I', area))
    # outdoor bit0 of the area byte at +0x40 (same offset both sides)
    m.uc.mem_write(area + 0x40, bytes([1 if inp['outdoor'] else 0]))

    # targets list: exe VC6 shape is head POINTER at L+4, sentinel at H,
    # empty <=> [H]==H, value at [N+8]; ours is _Myhead at L+0, _Mysize
    # at L+4, head->_Next at [H], value at [N+8].  Pre-run plants (never
    # compared; only runtime writes are, and none touch the list).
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
                       struct.pack('<III', targets + 0x10, targets,
                                   inp['value']))
    m.uc.mem_write(targets + 0x20, struct.pack('<III', targets + 0x10,
                                               targets + 0x10,
                                               inp['value']))

    # GetShare(id, THREAD_ASYNCH, &out, INFINITE): flags arg at BYTE
    # width (ours pushes edx dirty, exe xor-clears it); &out masked (exe
    # push-ecx reserved local E-4 vs ours ebp-4).  The stub writes the
    # object THROUGH each side's real pointer.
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
