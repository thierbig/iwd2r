"""0x46D590 CGameArea::GetAllInRangeBack(center&, type&, short range,
terrain, targets&, lineOfSight, ignoreDead, checkForNonSprites) -- the
row-sorted radius walk over the BACKWARD-sorted list (exe 0x46D590,
ret 0x20; ours CGameArea.cpp:1519, build checked 2026-12-07; evidence
docs/evidence/46d590.md).

Shape, verified instruction-by-instruction against both listings
(/tmp/task97-nsb9e/exe-46d590.txt and ours-52d280.txt): precomputes
center.x and 4*center.y/3, walks m_lVertSortBack (exe head [this+0x9B2];
ours reads the same live list offset) over NULL-terminated
{+0 next, +8 id} nodes, GetShare(id, THREAD_ASYNCH, &ppObj, INFINITE)
on [this+0x234]+inline add ecx,0x372c (ours real GetObjectArray with the
same folded receiver -- GAME_SHIFT seed), SUCCESS-gated; per node
GetObjectType (+4) == TYPE_SPRITE 0x31 gates the base-stats dead check
(exe byte [spr+0x838] direct; ours real GetBaseStats -> &m_baseStats
then CCFH field_294 at the live offset; 0x5A4 + 0x294 = 0x838), GetPos
(+0x1c) -> candidate row 4*y/3, row gates, circle square-sum, OfType,
lineOfSight-gated CheckLOS(&center, &pos, terrain, FALSE), sprite-gated
m_active/m_activeAI, sprite-gated GetAboveGround (per-sprite pocket
vtable +0xbc on the exe, ours real GetAnimation getter + real
GetAboveGround body), THEN THE ARM NEW VS 0x46D140: the ignoreDead gate
(exe 0x46d77a GetObjectType, 0x46d789 reads the ignoreDead stack arg --
nonzero jumps straight to AddTail -- else reads DWORD [spr+0x920] and
`test ch,8`, i.e. STATE_DEAD 0x800 in CDerivedStats::m_generalState at
derived+0; a dead sprite skips AddTail).  ours: 4th GetObjectType,
ignoreDead arg at [ebp+0x20], then its REAL GetDerivedStats (trivial
`return &m_derivedStats`, exe 0x4531A0) and `test dword [eax],0x800`.
The derived-stats member is embedded at the SAME offset both sides
(exe 0x920 literal; ours live offset from the PDB), so one plant per
sprite covers both.  AddTail(id) into the caller's MFC CPtrList-shaped
targets (exe real AddTail 0x7FBE4E, ours inlined operator-new 0xc +
field stores); shared ReleaseShare tail; loop on next.

THE ANTICIPATED FINDING THAT DISSOLVED: 0x46D140's exe BREAKS the walk
when `row - centerRow > range` (0x46d361, fixed in ours at c059a53e6);
this row's exe has the same TWO SIGNED row gates -- 0x46d677
(`centerRow - row > range`) and 0x46d683 (`row - centerRow > range`) --
but BOTH jump to 0x46d7a9, the release path whose tail is the
loop-continue `test edi,edi; jne 0x46d5ea`; the ONLY early exit in the
function is the empty-head check 0x46d5dc (`je 0x46d7d0`).  ours' single
`abs(centerRow - row) > range` gate is therefore semantically EQUAL
here -- verified against the exe, NOT a divergence, NOT masked (sets
dy-above-skip / dy-below-skip exercise both signs).

Harness: identical to c46d140 (per-sprite fake-vtable pockets at
STUB_PAGE +VT_BASE for GetObjectType +4 / GetAIType +0x10 / GetPos
+0x1c and the per-sprite GetAboveGround +0xbc pocket; GetShare /
ReleaseShare / OfType / CheckLOS / ours' operator new stubbed on the
real entries; GetObjectArray / GetBaseStats / GetAnimation /
GetDerivedStats run REAL on ours; exe AddTail pops the planted free
list at 0x11001000 + 16*(k-1) -- ours' bump_new hands out the same
addresses/stride, chained to EXACTLY nadd entries so both sides finish
m_pNodeFree == 0; sprite blobs on the heap at 0x11040000 stride 0x5100,
planted post-init so they never enter the diff snapshots).  Stub call
inventory per passing sprite (los=0): GetShare, GetObjectType x4 (dead,
active, anim, ignoreDead), GetPos, GetAIType, OfType, GetAboveGround,
ReleaseShare = 10 -- GetAllInRange had 9 (the ignoreDead GetObjectType
is new).  Per-side seeds absorb the layout divergences exactly as in
c46d140 (m_pGame GAME_SHIFT, walk head, m_active/m_activeAI,
m_animation, base-stats dead byte, object array); the derived-state
plant joins them (exe [spr+0x920] vs ours nested m_derivedStats +
m_generalState).  arg_masks unchanged: GetShare/ReleaseShare flag args
0xFF, GetAboveGround this masked 0.

KNOWN-DIVERGENCES (documented, not stepped around):
- assert arms: the exe asserts terrainTable non-NULL (msg line 0x847)
  at 0x46d59f AND the m_animation pointer non-NULL (msg 0x844) at
  0x46d75e; ours asserts terrainTable non-NULL (msg line 0x5f3,
  CGameArea.cpp:1523) and has no animation-pointer assert (embedded
  object).  None of these arms is reachable in these sets (all pointers
  planted non-NULL); the divergences live in the ported source.
- pointer-vs-embedded m_animation and virtual-vs-direct GetAboveGround
  (Bart-lane CGameSprite/CGameAnimation properties); the port calls
  GetAnimation()->GetAboveGround() faithfully on both sides.
- ours' two release labels 0x52d497/0x52d49c vs the exe's single
  0x46d7a9 are codegen shape only (both reload the next pointer, then
  the shared release + loop check).

UNDROIVABLE, excluded: the assert arms themselves (NULL terrainTable /
NULL m_animation) -- each side faults in its own assert path with
different messages.

MEASURED (oracle emu, 2026-12-07): see docs/evidence/46d590.md.
"""

import struct

CASE = {
    'name': 'CGameArea::GetAllInRangeBack',
    'short': 'CGameArea::GetAllInRangeBack',
    'exe': 0x46D590,
    'ours': ('map',
             '?GetAllInRangeBack@CGameArea@@QAEXABVCPoint@@ABVCAIObject'
             'Type@@FPBEAAV?$CTypedPtrList@VCPtrList@@PAH@@HHH@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameArea',
    'this_size': 0x1000,
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'strings': [],
    'extra': {
        'getshare_orig': 0x599A50,
        'getshare_ours': ('map',
                          '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'releaseshare_orig': 0x599E70,
        'releaseshare_ours': ('map',
                              '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'oftype_orig': 0x40AFE0,
        'oftype_ours': ('map', '?OfType@CAIObjectType@@QBEHABV1@HH@Z'),
        'checklos_orig': 0x46A820,
        'checklos_ours': ('map',
                          '?CheckLOS@CGameArea@@QAEHABVCPoint@@0PBEE@Z'),
        'suc_orig': 0x85186C,
        'suc_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'ta_orig': 0x851873,
        'ta_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
        'abg_ours': ('map', '?GetAboveGround@CGameAnimation@@QAEHXZ'),
        'new_orig': 0x7FC95B,
        'new_ours': ('map', '??2@YAPAXI@Z'),
    },
    'returns': 'void',
}

# exe literals, verified in /tmp/task97-nsb9e/exe-46d590.txt
EXE_M_PGAME = 0x234        # [this+0x234] -> CInfGame*
EXE_VERTSORTB = 0x9AE      # m_lVertSortBack; head pointer read at +4 (0x9B2)
EXE_ARRAY_OFF = 0x372C     # inline add ecx,0x372c on m_pGame
EXE_SPR_ID = 0x5C          # AddTail value source
EXE_SPR_DEAD = 0x838       # base-stats dead byte, read directly
EXE_SPR_DERIVED = 0x920    # embedded CDerivedStats; m_generalState at +0
EXE_SPR_ACTIVE = 0x50A6    # m_active dword
EXE_SPR_ACTIVEAI = 0x50AA  # m_activeAI dword
EXE_SPR_ANIM = 0x50F0      # m_animation pointer
EXE_BSTATS = 0x5A4         # exe embedded stats member
EXE_CCFH_DEAD = 0x294      # exe stats field: 0x5A4 + 0x294 = 0x838
STATE_DEAD = 0x800
TYPE_SPRITE = 0x31

# ours' m_pGame seed folds the object-array offset: the exe hands
# game+0x372C to GetShare via `add ecx,0x372c`, ours via real
# GetObjectArray (lea ecx,[game + off(m_cObjectArray)]), so ours' seed is
# game + (0x372C - live offset).  Never a literal on the ours side.
GAME_SHIFT = EXE_ARRAY_OFF

# sprite objects on the heap, above any bump traffic (ours' bumps stay
# under 0x11001080: at most two 0xc-byte AddTail nodes per set)
HEAP_SPRITES = 0x11040000
SPR_STRIDE = 0x5100        # exe needs +0x50F0 (m_animation pointer)

# fake vtable pockets at STUB_PAGE: per sprite i, slots 4i..4i+3 =
# GetObjectType +4 / GetAIType +0x10 / GetPos +0x1c / GetAboveGround
# +0xbc (each sprite gets its own animation object + vtable so the
# per-sprite 'ag' config rides the pocket default).
VT_BASE = 0x800
VT_STRIDE = 0x10

IDS = (0x4002, 0x4003, 0x4004)


def _cfgs(inp):
    """Per-sprite config dicts with defaults, padded to three."""
    planted = inp.get('sprites', [])
    out = []
    for i in range(3):
        cfg = planted[i] if i < len(planted) else {}
        out.append({
            'pos': cfg.get('pos', (5000, 0)),
            'dead': cfg.get('dead', 0),
            'dead2': cfg.get('dead2', 0),
            'typ': cfg.get('typ', TYPE_SPRITE),
            'act': cfg.get('act', 1),
            'aai': cfg.get('aai', 1),
            'ag': cfg.get('ag', 1),
        })
    return out


def build(side, inp, pe, addrs, ctx):
    from machine import (BLK_LO, BLK_PTR, HEAP_LO, HEAP_SZ, STUB_PAGE,
                         Machine, blk_alloc)

    if side == 'ours':
        import layout
        from pathlib import Path

        pdb = Path(pe.path).with_suffix('.pdb')
        o_area = layout.our_offsets(pdb, 'CGameArea')
        o_spr = layout.our_offsets(pdb, 'CGameSprite')
        o_cinf = layout.our_offsets(pdb, 'CInfGame')
        o_ccfh = layout.our_offsets(pdb, 'CCreatureFileHeader')
        o_ds = layout.our_offsets(pdb, 'CDerivedStats')
        off_mpgame = o_area['m_pGame'][0]
        off_head = o_area['m_lVertSortBack'][0] + 4
        off_active = o_spr['m_active'][0]
        off_activeai = o_spr['m_activeAI'][0]
        off_anim = o_spr['m_animation'][0]
        off_bstats = layout.nested_offset(pdb, 'CGameSprite',
                                          ('m_baseStats',))
        off_ccfh_dead = o_ccfh['field_294'][0]
        off_derived = layout.nested_offset(pdb, 'CGameSprite',
                                           ('m_derivedStats',))
        off_gen = o_ds['m_generalState'][0]
        off_objarray = o_cinf['m_cObjectArray'][0]
        # every ours-side plant must land inside its block -- loud if the
        # PDB layout drifts past the fixture's sizes
        assert off_mpgame + 4 <= CASE['this_size']
        assert off_head + 4 <= CASE['this_size']
        assert max(off_active, off_activeai, off_anim) < SPR_STRIDE
        assert off_bstats + off_ccfh_dead < SPR_STRIDE
        assert off_derived + off_gen + 4 <= SPR_STRIDE
    else:
        off_mpgame, off_head = EXE_M_PGAME, EXE_VERTSORTB + 4
        off_active, off_activeai, off_anim = (EXE_SPR_ACTIVE,
                                              EXE_SPR_ACTIVEAI,
                                              EXE_SPR_ANIM)
        off_bstats, off_ccfh_dead = EXE_BSTATS, EXE_CCFH_DEAD
        off_derived, off_gen = EXE_SPR_DERIVED, 0

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x1000)
    game = blk_alloc(0x100)
    listb = blk_alloc(0x18)    # MFC CPtrList: +4 head +8 tail +c count +10 free
    nodes = [blk_alloc(0xC) for _ in range(3)]   # {+0 next, +8 id}
    posp = [blk_alloc(8) for _ in range(3)]      # GetPos CPoint pockets
    pays = [blk_alloc(0x10) for _ in range(3)]   # GetAIType payload pockets
    vtbls = [blk_alloc(0x100) for _ in range(3)]
    anims = [blk_alloc(0x40) for _ in range(3)]
    avtbls = [blk_alloc(0x100) for _ in range(3)]
    tybuf = blk_alloc(0x40)    # the CAIObjectType& arg
    ttbuf = blk_alloc(4)       # terrainTable pointer value
    cbuf = blk_alloc(8)        # center
    rbuf = blk_alloc(4)        # range (WORD read)
    lbuf = blk_alloc(4)        # lineOfSight
    igbuf = blk_alloc(4)       # ignoreDead
    nbuf = blk_alloc(4)        # checkForNonSprites

    def vt(slot):
        return STUB_PAGE + VT_BASE + slot * VT_STRIDE

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('center', cbuf, 8, 'ref'),
                 ('type', tybuf, 0x40, 'ref'),
                 ('range', rbuf, 4, 'val'),
                 ('tt', ttbuf, 4, 'ref'),
                 ('targets', listb, 0x18, 'ref'),
                 ('los', lbuf, 4, 'val'),
                 ('igd', igbuf, 4, 'val'),
                 ('ns', nbuf, 4, 'val')])

    spr = [HEAP_SPRITES + i * SPR_STRIDE for i in range(3)]
    assert HEAP_SPRITES + 3 * SPR_STRIDE <= HEAP_LO + HEAP_SZ
    cfgs = _cfgs(inp)
    cx, cy = inp.get('center', (5000, 0))
    assert cy == 0, 'center.y must stay 0 (dy-formula robustness)'

    # --- this block: m_pGame seed + walk head
    game_seed = game + (GAME_SHIFT - off_objarray if side == 'ours' else 0)
    m.set_this(off_mpgame, struct.pack('<I', game_seed))
    m.set_this(off_head, struct.pack('<I',
                                     nodes[0] if inp.get('n', 0) > 0 else 0))

    # --- args
    m.uc.mem_write(cbuf, struct.pack('<ii', cx, cy))
    m.uc.mem_write(rbuf, struct.pack('<I', inp.get('range', 1000)))
    m.uc.mem_write(ttbuf, b'\xa5\x5a\x00\x00')   # non-NULL (assert arm)
    m.uc.mem_write(lbuf, struct.pack('<I', inp.get('los', 0)))
    m.uc.mem_write(igbuf, struct.pack('<I', inp.get('igd', 0)))
    m.uc.mem_write(nbuf, struct.pack('<I', inp.get('cfnS', 0)))

    # --- walk nodes: NULL-terminated, id fixed to the node index
    n = inp.get('n', 0)
    for i, node in enumerate(nodes):
        nxt = nodes[i + 1] if i + 1 < n else 0
        m.uc.mem_write(node, struct.pack('<IIi', nxt, 0, IDS[i]))

    # --- sprites (heap, planted post-init: never in the diff snapshots)
    for i in range(3):
        cfg = cfgs[i]
        m.uc.mem_write(spr[i], struct.pack('<I', vtbls[i]))
        m.uc.mem_write(spr[i] + EXE_SPR_ID, struct.pack('<I', IDS[i]))
        # base-stats dead flag: the stats member is EMBEDDED on both
        # sides -- ours' real GetBaseStats returns &m_baseStats
        # (spr+off_bstats) and the exe inlined the identical read to
        # [spr+0x838]
        assert EXE_BSTATS + EXE_CCFH_DEAD == EXE_SPR_DEAD
        m.uc.mem_write(spr[i] + off_bstats + off_ccfh_dead,
                       bytes([cfg['dead']]))
        # derived STATE_DEAD (the ignoreDead gate): exe reads DWORD
        # [spr+0x920] and tests byte 1 (test ch,8); ours' real
        # GetDerivedStats returns &m_derivedStats and tests the dword
        # against 0x800 -- same bit, embedded at the same offset
        m.uc.mem_write(spr[i] + off_derived + off_gen,
                       struct.pack('<I',
                                   STATE_DEAD if cfg['dead2'] else 0))
        m.uc.mem_write(spr[i] + off_active, struct.pack('<I', cfg['act']))
        m.uc.mem_write(spr[i] + off_activeai,
                       struct.pack('<I', cfg['aai']))
        m.uc.mem_write(spr[i] + off_anim, struct.pack('<I', anims[i]))
        m.uc.mem_write(posp[i], struct.pack('<ii', *cfg['pos']))
        m.uc.mem_write(vtbls[i] + 0x04, struct.pack('<I', vt(4 * i + 0)))
        m.uc.mem_write(vtbls[i] + 0x10, struct.pack('<I', vt(4 * i + 1)))
        m.uc.mem_write(vtbls[i] + 0x1C, struct.pack('<I', vt(4 * i + 2)))
        m.uc.mem_write(anims[i], struct.pack('<I', avtbls[i]))
        m.uc.mem_write(avtbls[i] + 0xBC, struct.pack('<I', vt(4 * i + 3)))

    # --- GetShare pool: ours' bump_new hands out F_k = 0x11001000 +
    # 16*(k-1); plant the exe free list at the same addresses, chained to
    # EXACTLY nadd entries so both sides finish with m_pNodeFree == 0
    nadd = inp.get('nadd', 0)
    F0 = 0x11001000
    for k in range(nadd):
        m.uc.mem_write(F0 + 16 * k,
                       struct.pack('<I', F0 + 16 * (k + 1)
                                   if k + 1 < nadd else 0))
    if nadd > 0:
        # exe NewNode (0x7FB2C4) pops m_pNodeFree at [list+0x10]; without
        # this plant it takes the CPlex-allocate path and faults
        m.uc.mem_write(listb + 0x10, struct.pack('<I', F0))
    # statics: SUCCESS == 0 (the hit ret), THREAD_ASYNCH byte, same both sides
    m.uc.mem_write(addrs['suc_' + side], bytes([0]))
    m.uc.mem_write(addrs['ta_' + side], bytes([1]))

    # --- stubs
    sq = inp.get('sq', ())
    key2spr = {'s1': spr[0], 's2': spr[1], 's3': spr[2]}
    gs = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': addrs['getshare_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16, 'default': {'ret': 2},
          'arg_masks': [None, None, 0xFF, None, None]}  # BYTE flag (arg 2)
    if sq:
        gs['rets'] = [rc for rc, _k in sq]
        gs['rets_writes'] = [[(2, [key2spr[k]])] if k else []
                             for _rc, k in sq]
    m.add_stub(gs)
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['releaseshare_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0},
                'arg_masks': [None, None, 0xFF, None]})  # BYTE flag
    ofr = inp.get('of_rets')
    os_ = {'name': 'CAIObjectType::OfType', 'kind': 'code',
           'addr': addrs['oftype_' + side], 'conv': 'thiscall',
           'nargs': 3, 'pop': 12, 'default': {'ret': 1}}
    if ofr is not None:
        os_['rets'] = list(ofr)
    m.add_stub(os_)
    clr = inp.get('cl_rets')
    cls = {'name': 'CGameArea::CheckLOS', 'kind': 'code',
           'addr': addrs['checklos_' + side], 'conv': 'thiscall',
           'nargs': 4, 'pop': 16, 'default': {'ret': 1}}
    if clr is not None:
        cls['rets'] = list(clr)
    m.add_stub(cls)
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['new_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'action': 'bump_new',
                'ret': 0, 'inline_ok': True})
    for i in range(3):
        m.add_stub({'name': 'CGameObject::GetObjectType s%d' % (i + 1),
                    'kind': 'code', 'addr': vt(4 * i + 0),
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'default': {'ret': cfgs[i]['typ']}})
        m.add_stub({'name': 'CGameObject::GetAIType s%d' % (i + 1),
                    'kind': 'code', 'addr': vt(4 * i + 1),
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'default': {'ret': pays[i]}})
        m.add_stub({'name': 'CGameObject::GetPos s%d' % (i + 1),
                    'kind': 'code', 'addr': vt(4 * i + 2),
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'default': {'ret': posp[i]}})
        # GetAboveGround: ONE name, two kinds of address -- exe at the
        # per-sprite pocket vtable +0xbc slot, ours at the real body
        # (non-virtual direct call; this masked: exe's this = seeded anim
        # object, ours' = embedded field address)
        m.add_stub({'name': 'CGameAnimation::GetAboveGround',
                    'kind': 'code', 'addr': vt(4 * i + 3),
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'default': {'ret': cfgs[i]['ag']},
                    'arg_masks': [0]})
    abr = inp.get('abg_rets')
    abg = {'name': 'CGameAnimation::GetAboveGround', 'kind': 'code',
           'addr': addrs['abg_ours'], 'conv': 'thiscall', 'nargs': 0,
           'pop': 0, 'default': {'ret': 1}, 'arg_masks': [0]}
    if abr is not None:
        abg['rets'] = list(abr)
    m.add_stub(abg)
    return m


# Per-set inputs.  sq = GetShare results in walk order (0 = SUCCESS hit,
# 2 = miss; the key names the sprite whose pointer is written through
# &ppObj); nadd = AddTail count (exe free-list length); sprites[i]
# overrides per-sprite defaults; of_rets/cl_rets/abg_rets = stub results
# in call order.  All sets keep center=(5000, 0), range=1000.
SETS = {
    'empty': dict(n=0),
    'share-fail': dict(n=1, sq=((2, None),)),
    'one-tail': dict(n=1, sq=((0, 's1'),), nadd=1),
    'two-tail': dict(n=2, sq=((0, 's1'), (0, 's2')), nadd=2),
    # the exe's two signed row gates BOTH release+continue here (no
    # break, unlike 0x46D140) -- ours' abs() formulation must skip on
    # both signs
    'dy-above-skip': dict(n=2, sprites=[dict(pos=(0, -1500))],
                          sq=((0, 's1'), (0, 's2')), nadd=1),
    'dy-below-skip': dict(n=2, sprites=[dict(pos=(0, 1500))],
                          sq=((0, 's1'), (0, 's2')), nadd=1),
    'circle-fail': dict(n=2, sprites=[dict(pos=(6001, 0))],
                        sq=((0, 's1'), (0, 's2')), nadd=1),
    'dead-skip': dict(n=2, sprites=[dict(dead=1)],
                      sq=((0, 's1'), (0, 's2')), nadd=1),
    'non-sprite': dict(n=1, sprites=[dict(typ=0x34)],
                       sq=((0, 's1'),), nadd=1),
    'allegiance-fail': dict(n=2, of_rets=(0, 1),
                            sq=((0, 's1'), (0, 's2')), nadd=1),
    'los-true': dict(n=1, los=1, cl_rets=(1,),
                     sq=((0, 's1'),), nadd=1),
    'los-false': dict(n=2, los=1, cl_rets=(0, 1),
                      sq=((0, 's1'), (0, 's2')), nadd=1),
    'los-off': dict(n=1, los=0, sq=((0, 's1'),), nadd=1),
    'inactive': dict(n=2, sprites=[dict(act=0)],
                     sq=((0, 's1'), (0, 's2')), nadd=1),
    'inactiveai': dict(n=2, sprites=[dict(aai=0)],
                       sq=((0, 's1'), (0, 's2')), nadd=1),
    # above-false: exe pockets take the per-sprite 'ag' cfg, ours'
    # real-body stub takes abg_rets in call order (rets exhaust to 0 --
    # script EVERY call, never rely on the default after a scripted one);
    # the two MUST encode the same per-sprite answers or the exe AddTail
    # count breaks nadd and its freelist faults (loudly)
    'above-false': dict(n=2, sprites=[dict(ag=0)], abg_rets=(0, 1),
                        sq=((0, 's1'), (0, 's2')), nadd=1),
    # derived STATE_DEAD with ignoreDead=0: s1 skips the AddTail at the
    # new ignoreDead gate, s2 (alive) tails
    'derived-dead': dict(n=2, sprites=[dict(dead2=1)],
                         sq=((0, 's1'), (0, 's2')), nadd=1),
    # same dead sprite with ignoreDead=1: the gate short-circuits before
    # the derived read -- BOTH sprites tail
    'ignore-dead': dict(n=2, igd=1, sprites=[dict(dead2=1)],
                        sq=((0, 's1'), (0, 's2')), nadd=2),
    'mixed-walk': dict(n=3, sprites=[dict(dead=1)],
                       sq=((0, 's1'), (0, 's2'), (0, 's3')), nadd=2),
}
