"""0x52C050 CProjectileBAM::Fire(this, pArea, source, target, targetPos,
nHeight, nType)  -- exe 0x52C050-0x52C8AE, ret 0x1C.

Evidence docs/evidence/52C050.md.  Arms driven:
  - target arm: target != -1 -> CGameObjectArray::GetShare(THREAD_ASYNCH),
    non-SUCCESS early return UNDRIVEN; TYPE_SPRITE path: do-while
    GetDeny until not SHARED, DENIED leaves the default fx rect
    (no CalculateFxRect/ReleaseDeny), SUCCESS drives
    CAnimation::CalculateFxRect + ReleaseDeny; GetShare fail arm UNDRIVEN.
  - targetless arm (target == -1): ptTarget := targetPos arg, default
    rect, nTargetType := TYPE_NONE, then the startheight tail forces
    m_nStartDistance := 1 / nStartHeight := 0 (0x52C644).
  - source arm: GetShare(source) + inlined DetermineHeight (bHasHeight,
    GetObjectType, null-animation UtilAssert UNDRIVEN, GetCastHeight,
    GetPos) + ReleaseShare; source GetShare non-SUCCESS UNDRIVEN.
  - GetSourcePosition (stubbed both sides -- ours' real body does GAO
    lookups the fixture cannot serve; the stub writes ptLaunch (30,72)
    through the out-ref slot).  Same-tile check: only set A (targetless,
    targetPos 35,77) folds ptLaunch := ptSource.
  - VEF block (strcmp m_sVisualEffect vs "" -- set C only):
    CVisualEffect::Load 0x554D20 IS BART'S ROW (issue #246): the stub is
    opaque on BOTH sides -- all six args masked to 0, never read,
    analyzed or ported here; it just returns the planted V blob address
    (field_182 := V).  CopyToString stubbed (no writes, no alloc) so the
    bump sequence stays one operator new on both sides; CResRef ctor and
    the msg ctor run REAL on identical planted bytes (ours' msg-ctor
    CString ops are the compat CString, so ours also carries the
    c436860 alloc-path IAT stubs).  The by-value CString arg for Load
    is a REAL copy ctor both sides sharing the vfxref header: planted
    nRefs=2 at vfxref-0xC (deterministic) so the share path runs and
    the temp dtor's decrement stays > 0 (no free).  The exe bumps the
    refcount through its IAT (InterlockedIncrement at [0x847138]);
    unbound IAT slots keep their raw bound-import values in the
    emulator, so the first run jumped into junk at 0x4a37d0 ->
    0x466480 -> 0x40b6e0 -> crash (55DBD0 lesson, c578110).  Fix: bind
    the three KERNEL32 slots orig-side only, kind 'iat'
    (c578110/c436860 precedent); ours' compat CString bumps inline, no
    import.
    CMessageHandler::AddMessage is stubbed at the 2-arg wrapper seam
    BOTH sides under one name (exe 0x4F7500 `ret 8`, call site
    0x52c4eb mov edx,[0x8cf6dc] / push 0 / push edi / lea
    ecx,[edx+0x4980]; ours the H-variant QAEFPAVCMessage@@H@Z
    0x672900): the wrapper internals diverge in inline shape (exe:
    inline virtual [eax+4] GetType -> 0x4F7530 3-arg real; ours: inline
    virtual GetType + 0x675AD0 helper -> 0x672930) and delivery
    (Broadcast's listener walk) needs a seeded listener list the
    fixture does not model -- queue-only contract, interface stub.
    The message allocation rides an inline_ok operator new
    (c436860/c4637b0 rule): CMessageProjectileTrailingVFX is 0x2A bytes
    in the exe vs 0x2C here (VC6 leaves the SHORT tail unpadded) -- the
    known layout-divergence family, each side bumps its real size.
    The trailing GetDeny(V,...) uses the third rets entry; non-SUCCESS
    store-skip arm UNDRIVEN.
  - sound lane: m_fireSoundRef is empty on every set, so both sides only
    hit the unconditional CSound::Stop on the m_sound member (exe: direct
    call 0x7AA910 from Fire; ours: out-of-line CProjectile::PlaySound
    whose internals are invisible -- only the stubbed Stop lands in both
    call lists).  The resref lane (Request/GetResObject/SetLoopingFlag/
    SetChannel/Play) is UNDRIVEN by design.
  - tail: m_nStartDistance/nStartHeight/lifetime math, GAO::Add
    (write-through m_id := 555, fail -> delete-this vtable slot 0 arm
    UNDRIVEN), CGameObject::AddToArea (LIST_FRONT byte 0x84C50C == 0 on
    both sides), posExact stores, then the static
    CGameSprite::GetDirection 0x706DD0 (stubbed; its octant table is
    fixture-independent -- rets scripted per set) -> m_nDirection.

The VEF member stores are reconciled, not skipped: the trailing deny's
out-param receives a dedicated heap fixture planted after S whose base
is set per side at m_nSpeed-aligned addresses (exe V+0x82 literal vs
ours' offset read LIVE from the PDB -- ours' CVisualEffect rides the
known +2 base-size family, exe CGameObject 0x6E vs ours 0x70), so both
sides' m_nSpeed := m_speed / m_flags |= 1 stores (exe 0x57966E/0x579678)
land on the same absolute heap cells and the state compare sees one
byte pattern.  The deny's object ID arg stays the BLK blob V (field_182
:= V); only the out-object is the aligned fixture.  Sets 01/02 (no VEF)
land EQUAL(state,layout).

set03 lands EQUAL(state) with the call lists EQUAL (23/23); the
residual write-SEQUENCE artifacts (EQUAL(state) tolerates them -- plain
EQUAL never holds on this set):
  - the IAT InterlockedIncrement refcount bump on the planted vfxref
    header lands as an 'other'-region write only on the exe side
    (ours' compat CString bumps inline); lane artifact of the
    orig-side-only IAT binding above;
  - the msg+0 ctor vtable stores and the msg+0x14 CString m_resRef2
    buffer pointer are image/vtable identity (exe ds:0x8C18EC vs ours'
    static) -- zapped symmetrically by the case-level vptr_norm
    (c55acc0-family waiver);
  - ours coalesces the msg+0xC CResRef zero-fill into one 8-byte store
    where the exe issues two 4-byte stores (write-granularity only);
  - this-tail store ORDER differs (scheduler), final state same;
  - the msg block address is IDENTICAL on both sides (heap+0x7008 --
    same bump cursor, same 8-alignment) even though each side bumps its
    real 0x2A/0x2C size (the documented family); only the zero-fill
    record's granularity differs.
  - FIXED msg+0x20/+0x24: at 0x52C458 the frame is 0x78 deep, so
    [esp+0x88]/[esp+0x8c] are Fire's 4th/5th stack args -- the caller's
    raw targetPos -- stored to msg+0x20/+0x24 at 0x52C4DD/0x52C4E0.  Ours
    passed ptTarget (the target object's GetPos when one exists); the port
    now passes targetPos (src/CProjectileBAM.cpp, CMessageProjectileTrailingVFX).
  - FIXED Load arg5 (task 262, src fix 74d36d633): the exe's Load call
    0x52C3D4-0x52C3FC pushes lea ecx,[esp+0x8c] (frame E-0x7C -> E+0x10,
    the caller's raw targetPos) as arg5 at 0x52C3E4, while ours passed
    ptTarget (the resolved GetPos point).  Ours' Load consumes arg5 in
    its first line (src/CVisualEffect.cpp:262, targetPos == (-1,-1) ?
    pos : targetPos -> m_ptTargetPos), so ours aimed the trailing effect
    at the target sprite where the exe aims at the target point (or the
    launch point when targetPos is (-1,-1)).  Emu cannot see it: the Load
    stub masks all six args on both sides; the proof is the read-only
    disassembly, same family as the msg+0x20/+0x24 fix above.
  - CLOSED (was suspected): the exe's sAreaName source is
    pArea->m_resRef after all -- `lea ecx,[edi+0x1f0]` / `call
    0x78a9f0` (0x52c41e-0x52c42c) is CGameArea::m_resRef at +0x1F0
    (src/CGameArea.h:256), edi=pArea reloaded from [esp+0x7c], and
    0x78a9f0 is the SAME decorated CopyToString the case maps for
    ours (CResRef::CopyToString).  The projectile's m_sVisualEffect
    sits at exe this+0x17E (strcmp guard deref at 0x52c3b2), not
    +0x1F0 -- src/CProjectileBAM.cpp's `pArea->m_resRef.
    CopyToString(sAreaName)` matches the exe; the sibling
    CProjectileSingleTarget copy is likewise correct.

0x554D20 belongs to bartschneider via issue #246: never touch it --
stub only, opaque, all args masked, on both sides.
"""

import struct

CASE = {
    'name': 'CProjectileBAM::Fire',
    'short': 'ProjectileBAM::Fire',
    'exe': 0x52C050,
    'ours': 'CProjectileBAM::Fire',
    'convention': 'thiscall',
    'this_class': 'CProjectileBAM',
    'this_size': 0x2C8,          # covers ours' layout; exe sizeof is 0x2A2
    'field_mapped': True,
    'vptr_norm': True,
    'members': ('m_pos', 'm_id', 'm_posExactX', 'm_posExactY', 'm_speed',
                'm_sourceId', 'm_targetId', 'm_targetPos', 'm_pArea',
                'm_fireSoundRef', 'm_loopFireSound', 'm_bHasHeight',
                'm_nStartHeight', 'm_nCurrentHeight', 'm_nStartDistance',
                'm_sVisualEffect', 'field_182', 'm_nDirection',
                'm_bLimitedLifetime', 'm_nLifetime'),
    'extra': {
        'gs_orig': 0x599A50,
        'gs_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'gd_orig': 0x599C70,
        'gd_ours': ('map', '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rs_orig': 0x599E70,
        'rs_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'rd_orig': 0x59A010,
        'rd_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'ga_orig': 0x59A0F0,
        'ga_ours': ('map', '?Add@CGameObjectArray@@QAEEPAHPAVCGameObject@@I@Z'),
        'ata_orig': 0x4C7BE0,
        'ata_ours': ('map', '?AddToArea@CGameObject@@UAEXPAVCGameArea@@ABVCPoint@@HE@Z'),
        'gsp_orig': 0x52A640,
        'gsp_ours': ('map', '?GetSourcePosition@CProjectile@@SAXHAAVCPoint@@E@Z'),
        'gdir_orig': 0x706DD0,
        'gdir_ours': ('map', '?GetDirection@CGameSprite@@SAFABVCPoint@@0@Z'),
        # Bart's row (issue #246): address + symbol only, body never touched
        'load_orig': 0x554D20,
        'load_ours': ('map', '?Load@CVisualEffect@@SAHVCString@@PAVCGameArea@@ABVCPoint@@H2H@Z'),
        'stop_orig': 0x7AA910,
        'stop_ours': ('map', '?Stop@CSound@@QAEHXZ'),
        'cts_orig': 0x78A9F0,
        'cts_ours': ('map', '?CopyToString@CResRef@@QBEXAAVCString@@@Z'),
        'nw_orig': 0x7FC95B,
        'nw_ours': ('map', '??2@YAPAXI@Z'),
        # 2-arg AddMessage wrapper seam (see docstring); ours = live map.
        'adm_orig': 0x4F7500,
        'adm_ours': ('map', '?AddMessage@CMessageHandler@@QAEFPAVCMessage@@H@Z'),
        # ours' compat CString alloc path (c436860 pattern); the exe side
        # IAT slots come from pe.import_slots() in build().
        'memcpy_ours': ('import', 'memcpy'),
        'memmove_ours': ('import', 'memmove'),
        'memset_ours': ('import', 'memset'),
        'malloc_ours': ('import', 'malloc'),
        'free_ours': ('import', 'free'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from pathlib import Path
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same scratch addresses both sides
    off = ctx['off'][side]
    FXR = STUB_PAGE + 0x100                # CAnimation::CalculateFxRect
    CASTH = STUB_PAGE + 0x110              # CAnimation::GetCastHeight
    POSV = STUB_PAGE + 0x120               # CGameObject::GetPos
    OBJT = STUB_PAGE + 0x150               # CGameSprite::GetObjectType (ours)

    # Allocation order is side-independent so the bump stays aligned.
    # The 0x6000 CGameSprite blob does NOT fit the 0x8000 blk area next
    # to the 0x5000 chitin (c405f60 precedent): it is a preseed heap
    # block instead -- deterministic address, refcount byte 0.
    this = blk_alloc(0x2C8)
    chitin = blk_alloc(0x5000)
    game = blk_alloc(0x10)
    sprvt = blk_alloc(0x40)                # sprite vtable
    animblob = blk_alloc(4)
    animvt = blk_alloc(0x100)              # animation vtable
    cpt = blk_alloc(8)                     # GetPos CPoint& blob (100,200)
    V = blk_alloc(0x100)                   # loaded CVisualEffect ('other')
    vfxref = blk_alloc(16)                 # "FIREVFX"
    refbuf = blk_alloc(16)                 # ""
    area = blk_alloc(0x40)
    asrc = blk_alloc(4)
    atgt = blk_alloc(4)
    atpos = blk_alloc(8)
    anh = blk_alloc(4)
    antype = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x2C8,
                [('pArea', area, 4, 'ref'), ('source', asrc, 4, 'val'),
                 ('target', atgt, 4, 'val'), ('targetPos', atpos, 8, 'val'),
                 ('nHeight', anh, 4, 'val'), ('nType', antype, 4, 'val')])
    m.set_arg('source', 0, struct.pack('<I', 7))
    m.set_arg('target', 0, struct.pack('<I', inp['target']))
    m.set_arg('targetPos', 0, struct.pack('<ii', 35, 77))
    m.set_arg('nHeight', 0, struct.pack('<I', 0))
    m.set_arg('nType', 0, struct.pack('<I', 0))
    S = m.preseed_heap(0x6000, b'\x00' * 0x5FFF, 0)
    # Loaded-CVisualEffect fixture for the trailing deny's out-param
    # (set03 only): a dedicated heap object, NOT the BLK blob V (V stays
    # Load's return / the field_182 object ID).  The member stores land at
    # each side's own field offsets -- ours' CVisualEffect rides the known
    # +2 base-size family (exe CGameObject 0x6E vs ours 0x70) -- so the
    # fixture base is planted per side at m_nSpeed-aligned addresses and
    # both sides' stores land on the SAME absolute heap cells; the state
    # compare then sees one byte pattern instead of a fake +2 drift.
    vef = m.preseed_heap(0x100, b'\x00' * 0xFF, 0)

    # Per-side chitin seams (exe literals; ours from the live PDB).
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        ch = layout.our_offsets(pdb, 'CBaldurChitin')
        game_in_chitin = ch['m_pObjectGame'][0]
        game_pad = 0x372C - layout.our_offsets(
            pdb, 'CInfGame')['m_cObjectArray'][0]
        anim_off = layout.our_offsets(pdb, 'CGameSprite')['m_animation'][0]
        # Live ours offset (inherited from CVisualEffectBase); exe V+0x82
        # is the 0x57966E `mov [esi+0x82],edx` store (579xxx evidence).
        vefbase = vef + (0x82 - layout.our_offsets(
            pdb, 'CVisualEffect')['m_nSpeed'][0])
    else:
        game_in_chitin, game_pad = 0x1C54, 0
        anim_off = 0x50F0
        vefbase = vef

    uc = m.uc
    uc.mem_write(cpt, struct.pack('<ii', 100, 200))
    uc.mem_write(vfxref, b'FIREVFX\0\0' + b'\0' * 8)
    # CString header of the vfx literal: nRefs=2 so the by-value copy
    # ctor for Load takes the share path (exe bumps via its IAT stub,
    # ours' compat CString bumps inline) and the temp dtor's decrement
    # stays > 0 -- no free on either side.  vfxref-0xC is BLK scratch
    # otherwise; unconditional so both sides see identical bytes.
    uc.mem_write(vfxref - 0xC, struct.pack('<i', 2))
    uc.mem_write(S, struct.pack('<II', sprvt, 0x31))   # vptr + TYPE_SPRITE
    # CGameObject vtable: GetObjectType +4 (called twice around GetPos in
    # the target arm, both images), GetPos +0x1C.
    uc.mem_write(sprvt + 0x04, struct.pack('<I', OBJT))
    uc.mem_write(sprvt + 0x1C, struct.pack('<I', POSV))
    uc.mem_write(S + anim_off, struct.pack('<I', animblob))
    uc.mem_write(animblob, struct.pack('<I', animvt))
    # exe: m_animation is a POINTER at +0x50F0 (GetAnimation loads it, the
    # GetCastHeight vcall walks animblob->animvt->slot 0xC4).  ours EMBEDS
    # CGameAnimation by value (live PDB offset) and our real GetCastHeight
    # derefs the object at +4 before its own vcall -- ours-only plant (the
    # exe READS the member at +0x50F4 on this path, so it must stay zero).
    if side == 'ours':
        uc.mem_write(S + anim_off + 4, struct.pack('<I', animblob))
    uc.mem_write(animvt + 0, struct.pack('<I', animvt))    # self-ref guard
    uc.mem_write(animvt + 4, struct.pack('<I', FXR))
    uc.mem_write(animvt + 0xC4, struct.pack('<I', CASTH))
    uc.mem_write(chitin + game_in_chitin, struct.pack('<I', game + game_pad))
    uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    m.set_this(off['m_pos'], struct.pack('<ii', 100, 300))
    m.set_this(off['m_id'], struct.pack('<I', 0x1234))
    m.set_this(off['m_speed'], struct.pack('<h', 10))
    m.set_this(off['m_loopFireSound'], struct.pack('<I', 0))
    m.set_this(off['m_bHasHeight'], struct.pack('<B', 1))
    m.set_this(off['m_sVisualEffect'],
               struct.pack('<I', vfxref if inp['vfx'] else refbuf))
    m.set_this(off['m_bLimitedLifetime'], struct.pack('<B', inp['limited']))

    m.add_stub({'name': 'CGameObjectArray::GetShare', 'kind': 'code',
                'addr': addrs['gs_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, 0xFF, 0, None],
                'default': {'writes': [(2, [S])], 'ret': 0}})
    gd = {'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
          'addr': addrs['gd_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          'arg_masks': [None, None, 0xFF, 0, None],
          'default': {'writes': [(2, [S])], 'ret': 0}}
    if inp['deny_rets']:
        # c578ab0 pattern: rets_writes consumed in lockstep with rets --
        # one sprite write per deny (the do-while ends on the exhausting
        # SUCCESS call), then the loaded-CVisualEffect fixture for the
        # trailing effect deny on vfx sets.  The default's blanket S
        # write must step aside or it would double-write every call.
        gd['rets'] = list(inp['deny_rets'])
        gd['rets_writes'] = [[(2, [S])] for _ in inp['deny_rets'] + [0]]
        if inp['vfx']:
            gd['rets_writes'][-1] = [(2, [vefbase])]
        gd['default'] = {'ret': 0}
    m.add_stub(gd)
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['rs_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, 0xFF, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['rd_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, 0xFF, None],
                'default': {'ret': 0}})
    # arg 1 masked (AddToArea slot-2 rule): Fire passes &m_id INSIDE this --
    # exe this+0x5C vs ours this+0x64, the known CProjectileBAM layout
    # drift. Call-arg tokens bypass the field map, so the raw pointer can
    # never match; the semantic is still compared -- the 555 id write goes
    # through this address and lands inside this, where the field map
    # reconciles m_id 0x5C -> 0x64 in the write lane.
    m.add_stub({'name': 'CGameObjectArray::Add', 'kind': 'code',
                'addr': addrs['ga_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, 0, None, None],
                'default': {'writes': [(0, [555])], 'ret': 0}})
    # slot 2 (ptLaunch stack lea) masked: frame shapes differ per side
    m.add_stub({'name': 'CGameObject::AddToArea', 'kind': 'code',
                'addr': addrs['ata_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, 0, None, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CProjectile::GetSourcePosition', 'kind': 'code',
                'addr': addrs['gsp_' + side], 'conv': 'cdecl',
                'nargs': 3, 'pop': 0,
                'arg_masks': [None, 0, 0xFF],
                'default': {'writes': [(1, [30, 72])], 'ret': 0}})
    m.add_stub({'name': 'CGameSprite::GetDirection', 'kind': 'code',
                'addr': addrs['gdir_' + side], 'conv': 'cdecl',
                'nargs': 2, 'pop': 0, 'arg_masks': [0, 0],
                'default': {'ret': inp['gdir']}})
    # Bart's row (issue #246) -- opaque stub, every arg masked, never read.
    # exe 0x52C40C add esp,0x18 AFTER the call: cdecl, caller cleans -- the
    # stub must NOT pop, or the final ret of Fire lands on garbage.
    m.add_stub({'name': 'CVisualEffect::Load', 'kind': 'code',
                'addr': addrs['load_' + side], 'conv': 'cdecl',
                'nargs': 6, 'pop': 0,
                'arg_masks': [0, 0, 0, 0, 0, 0],
                'default': {'ret': V}})
    m.add_stub({'name': 'CSound::Stop', 'kind': 'code',
                'addr': addrs['stop_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}})
    # no writes, no alloc: keeps the bump sequence one operator new long
    m.add_stub({'name': 'CResRef::CopyToString', 'kind': 'code',
                'addr': addrs['cts_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, 0],
                'default': {'ret': 0}})
    # inline_ok (c436860/c4637b0 rule): the trailing-VFX message is 0x2A
    # bytes in the exe and 0x2C here (known layout divergence -- VC6 leaves
    # the 2-byte SHORT tail unpadded) -- the bump still uses each side's
    # real size, only the record drops from the call-list compare.
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['nw_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'arg_masks': [None],
                'action': 'bump_new', 'inline_ok': True})
    if side == 'orig':
        # 55DBD0 lesson: unbound IAT slots keep their raw bound-import
        # values, so the copy ctor's refcount bump through [0x847138]
        # jumped into junk at 0x4a37d0.  Bind the three KERNEL32 slots the
        # real CString path uses (pefile-verified import table); ours'
        # compat CString bumps its refcount inline -- one-sided.
        slots = pe.import_slots()
        m.add_stub({'name': 'InterlockedIncrement', 'kind': 'iat',
                    'addr': slots['kernel32.dll!InterlockedIncrement'],
                    'conv': 'cdecl', 'nargs': 1, 'pop': 4,
                    'default': {'ret': 3, 'writes': [(0, [3])]},
                    'inline_ok': True})
        m.add_stub({'name': 'InterlockedDecrement', 'kind': 'iat',
                    'addr': slots['kernel32.dll!InterlockedDecrement'],
                    'conv': 'cdecl', 'nargs': 1, 'pop': 4,
                    'default': {'ret': 2, 'writes': [(0, [2])]},
                    'inline_ok': True})
        # op=(LPCTSTR) 0x7fcd57 lengths its argument through lstrlenA
        # (WINAPI: self-pops, so the stub must pop its own arg).
        m.add_stub({'name': 'lstrlen', 'kind': 'iat',
                    'addr': slots['kernel32.dll!lstrlenA'],
                    'conv': 'cdecl', 'nargs': 1, 'pop': 4,
                    'action': 'strlen', 'inline_ok': True})
    else:
        # ours' compat CString alloc path (c436860 pattern); unused slots
        # are inert -- no call records.
        from machine import STACK_LO
        scratch = STACK_LO + 0x1000
        m.add_stub({'name': 'memcpy', 'kind': 'iat', 'addr': addrs['memcpy_ours'],
                    'conv': 'cdecl', 'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
        m.add_stub({'name': 'memmove', 'kind': 'iat', 'addr': addrs['memmove_ours'],
                    'conv': 'cdecl', 'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
        m.add_stub({'name': 'memset', 'kind': 'iat', 'addr': addrs['memset_ours'],
                    'conv': 'cdecl', 'nargs': 3, 'pop': 0, 'action': 'fill',
                    'inline_ok': True})
        m.add_stub({'name': 'malloc', 'kind': 'iat', 'addr': addrs['malloc_ours'],
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                    'default': {'ret': scratch}, 'inline_ok': True})
        m.add_stub({'name': 'free', 'kind': 'iat', 'addr': addrs['free_ours'],
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'action': 'free',
                    'inline_ok': True})
    # Queue-only contract: Fire's tail queues the built CMessage; delivery
    # (Broadcast's listener walk) is out of fixture scope.  Stub at the
    # 2-arg wrapper seam BOTH sides under one name -- wrapper internals
    # (inline virtual GetType, the 3-arg real, Broadcast) run on neither
    # side.  exe 0x4F7500 `ret 8` (call site 0x52c4eb: mov edx,[0x8cf6dc];
    # push 0; push edi; lea ecx,[edx+0x4980]); ours the H-variant
    # QAEFPAVCMessage@@H@Z 0x672900 (live map).  this masked (per-side
    # handler offset), pMessage unmasked (same bump block both sides),
    # flag unmasked (FALSE == 0 both sides).
    m.add_stub({'name': 'CMessageHandler::AddMessage', 'kind': 'code',
                'addr': addrs['adm_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'arg_masks': [0, None, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CGameSprite::GetObjectType', 'kind': 'code',
                'addr': OBJT, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0x31}})
    m.add_stub({'name': 'CGameObject::GetPos', 'kind': 'code',
                'addr': POSV, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': cpt}})
    m.add_stub({'name': 'CAnimation::CalculateFxRect', 'kind': 'code',
                'addr': FXR, 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'arg_masks': [0, 0, 0, None],
                'default': {'writes': [(0, [0, 0, 64, 64])], 'ret': 0}})
    m.add_stub({'name': 'CAnimation::GetCastHeight', 'kind': 'code',
                'addr': CASTH, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 40}})
    return m


W = dict(target=7, vfx=False, limited=0, deny_rets=[4], gdir=8)

SETS = {
    'set01-targetless-plain': dict(target=0xFFFFFFFF, vfx=False, limited=0,
                                   deny_rets=[], gdir=7),
    'set02-sprite-defaultrect': W,
    'set03-vef-lifetime': dict(target=7, vfx=True, limited=1,
                               deny_rets=[4, 5], gdir=8),
}
