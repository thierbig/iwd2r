"""0x46D140 CGameArea::GetAllInRange(center&, type&, short range, terrain,
targets&, lineOfSight, checkForNonSprites) -- the row-sorted radius walk
(exe 0x46D140, ret 0x1c; ours CGameArea.cpp:1398, post-fix build; evidence
docs/evidence/46d140.md).

Shape, verified instruction-by-instruction against both listings
(/tmp/task97-nsb9e/exe-46d140.txt and ours-52cbf0.txt): precomputes
center.x and 4*center.y/3, walks m_lVertSort (exe [this+0x996]) over
NULL-terminated {+0 next, +8 id} nodes, GetShare(id, THREAD_ASYNCH,
&ppObj, INFINITE) on [this+0x234]+inline add ecx,0x372c (ours real
GetObjectArray with the same folded receiver -- GAME_SHIFT seed),
SUCCESS-gated; per node GetObjectType (+4) == TYPE_SPRITE 0x31 gates the
dead check (exe reads byte [spr+0x838] DIRECTLY -- its GetBaseStats is
inlined onto the embedded stats member; ours runs real GetBaseStats ->
&m_baseStats then compares CCFH field_294 at our own live offset;
0x5A4 + 0x294 = 0x838 reconciles the exe side), GetPos (+0x1c) ->
candidate row 4*y/3, and the FINDING of this row: the exe's TWO SIGNED
row gates -- centerRow - row > range releases and CONTINUES the walk
(0x46d332), row - centerRow > range releases and BREAKS to the epilogue
(0x46d361, the sorted-list early exit our pre-fix abs() port lacked --
fixed at CGameArea.cpp with unit test, commit c059a53e6); circle
square-sum dx^2 + (row-centerRow)^2 vs range^2; GetAIType (+0x10) ->
OfType(&type, cfnS, !cfnS); lineOfSight-gated CheckLOS(&center, &pos,
terrain, FALSE); sprite-gated m_active/m_activeAI (exe dwords at
+0x50A6/+0x50AA, direct; ours live 0x4790/0x4794 via layout); sprite-
gated GetAboveGround (exe asserts the m_animation POINTER [spr+0x50F0]
non-NULL then vtable-calls [anim+0xbc] with this = the anim object;
ours runs real GetAnimation getter then calls its non-virtual
GetAboveGround real body with this = the embedded field address --
divergence note below); AddTail(id) into the caller's MFC CPtrList-
shaped targets (exe real AddTail 0x7FBE4E, ours inlined operator-new +
field stores); shared ReleaseShare tail; loop on next.

Harness: GetShare/ReleaseShare/OfType/CheckLOS and ours' operator new
are stubbed per side on the real entries; GetObjectType/GetAIType/GetPos
are per-sprite fake-vtable pocket stubs at STUB_PAGE (both sides
dispatch the same +4/+0x10/+0x1c slots); GetAboveGround is ONE stub name
on both sides -- exe at a per-sprite pocket vtable +0xbc slot, ours at
its real body entry (non-virtual direct call in our build;
compiled-representation divergence owned by CGameAnimation, same
pattern as c47a1c0's GetPersonalSpace; this arg masked 0 on both sides:
exe's this is the seeded anim object, ours' is the embedded m_animation
field address).  GetObjectArray, GetBaseStats and GetAnimation run REAL
on ours (real calls are not recorded).  The exe's real AddTail pops the
planted free list at 0x11001000 + 16*(k-1) -- exactly the addresses and
stride ours' bump_new hands out, chained to EXACTLY nadd entries so both
sides finish m_pNodeFree ([listb+0x10]) == 0 -- and writes node bytes
{0, oldtail, id} like ours' inlined store sequence (NewNode reads the
[F_k] chain link BEFORE the caller overwrites node+0, hence the exact
nadd chain).  Ours adds the WALK id to targets while the exe adds
[spr+0x5c]; the fixture plants [spr+0x5c] = its node's id (fixed node k
<-> sprite k mapping in every set), so the list bytes converge.

The three sprite objects live at fixed HEAP offsets (0x11040000 stride
0x5100, planted after Machine.__init__ so they never enter the diff
snapshots; BLK usage stays ~0x1e00 of the 0x8000 assert budget; the dead
flag is planted inside the sprite blob itself on both sides (the stats
member is embedded -- no ours-only allocation).  Per-side
seeds absorb the layout divergences: m_pGame exe +0x234 vs ours
(layout), walk head exe +0x996 vs ours m_lVertSort+4 (layout),
m_active/m_activeAI exe +0x50A6/+0x50AA vs ours live (layout),
m_animation exe pointer +0x50F0 vs ours embedded field (layout), dead
flag exe [spr+0x838] vs ours m_baseStats + CCFH field_294 (layout,
nested), object-array base exe inline +0x372c vs ours real
GetObjectArray on m_cObjectArray (layout, GAME_SHIFT folded into ours'
m_pGame seed).  arg_masks: GetShare/ReleaseShare flag args 0xFF (BYTE
read from each side's own image), GetAboveGround this masked 0 (see
above).  All sets keep center.y = 0 (positions carry the dy signal,
each candidate y divisible by 3) so every plausible ours-side row
formulation (pt.y vs centerRow, 4*y/3 rounding) coincides numerically
with the exe's signed gates.

KNOWN-DIVERGENCES (documented, not stepped around):
- assert conditions: the exe asserts terrainTable non-NULL (id 0x7b1 =
  line 1969; reads the terrain arg [esp+0x10] at 0x46d147 -- NOT &center,
  that earlier wording was wrong, corrected 2026-12-29 against the
  listing) AND the m_animation pointer non-NULL (id 0x844) at 0x46d30b;
  ours asserts terrainTable non-NULL too (same condition, so no
  divergence there) and has no animation-pointer assert (embedded
  object).  None of these arms is reachable in these sets (all pointers
  planted non-NULL); the remaining divergence is in the ported source
  and recorded here, not masked.
- pointer-vs-embedded m_animation and virtual-vs-direct GetAboveGround
  (Bart-lane CGameSprite/CGameAnimation properties); the port calls
  GetAnimation()->GetAboveGround() faithfully on both sides.
- NOT a divergence (earlier note was a misdiagnosis, corrected
  2026-12-29 against /tmp/w-p3-emu-w123/46d390.txt): the exe's
  GetCountInRange (0x46D390) genuinely abs-gates |dy| (0x46d43e) AND
  |dx| (0x46d44d) with no break -- both skip to the release at
  0x46d48c and the walk continues.  Ours keeps abs(dy) and drops the
  separate |dx| gate, which the circle test implies (dx^2+dy^2 <=
  range^2 already bounds |dx| and |dy| by range), so both sides count
  identically; no early exit exists on either side.

UNDROIVABLE, excluded: the assert arms themselves (NULL center /
NULL terrainTable / NULL m_animation) -- each side faults in its own
assert path with different messages, the ApplyToTargets junk-sentinel
pattern.

MEASURED (oracle emu, 2026-12-07): see docs/evidence/46d140.md.
"""

import struct

CASE = {
    'name': 'CGameArea::GetAllInRange',
    'short': 'CGameArea::GetAllInRange',
    'exe': 0x46D140,
    'ours': ('map',
             '?GetAllInRange@CGameArea@@QAEXABVCPoint@@ABVCAIObjectType@'
             '@FPBEAAV?$CTypedPtrList@VCPtrList@@PAH@@HH@Z'),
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

# exe literals, verified in /tmp/task97-nsb9e/exe-46d140.txt
EXE_M_PGAME = 0x234        # [this+0x234] -> CInfGame*
EXE_VERTSORT = 0x992       # m_lVertSort; head pointer read at +4
EXE_ARRAY_OFF = 0x372C     # inline add ecx,0x372c on m_pGame
EXE_SPR_ID = 0x5C          # AddTail value source
EXE_SPR_DEAD = 0x838       # dead byte, read directly on the sprite
EXE_SPR_ACTIVE = 0x50A6    # m_active dword
EXE_SPR_ACTIVEAI = 0x50AA  # m_activeAI dword
EXE_SPR_ANIM = 0x50F0      # m_animation pointer
EXE_BSTATS = 0x5A4         # exe embedded stats member
EXE_CCFH_DEAD = 0x294      # exe stats field: 0x5A4 + 0x294 = 0x838
TYPE_SPRITE = 0x31

# ours' m_pGame seed folds the object-array offset: the exe hands
# game+0x372C to GetShare via `add ecx,0x372c`, ours via real
# GetObjectArray (lea ecx,[game + off(m_cObjectArray)]), so ours' seed is
# game + (0x372C - live offset).  Never a literal on the ours side.
GAME_SHIFT = EXE_ARRAY_OFF

# sprite objects on the heap, above any bump traffic (ours' bumps stay
# under 0x11001080: three 0xc-byte AddTail nodes)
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
        off_mpgame = o_area['m_pGame'][0]
        off_head = o_area['m_lVertSort'][0] + 4
        off_active = o_spr['m_active'][0]
        off_activeai = o_spr['m_activeAI'][0]
        off_anim = o_spr['m_animation'][0]
        off_bstats = layout.nested_offset(pdb, 'CGameSprite',
                                          ('m_baseStats',))
        off_ccfh_dead = o_ccfh['field_294'][0]
        off_objarray = o_cinf['m_cObjectArray'][0]
        # every ours-side plant must land inside its block -- loud if the
        # PDB layout drifts past the fixture's sizes
        assert off_mpgame + 4 <= CASE['this_size']
        assert off_head + 4 <= CASE['this_size']
        assert max(off_active, off_activeai, off_anim) < SPR_STRIDE
        assert off_bstats + off_ccfh_dead < SPR_STRIDE
    else:
        off_mpgame, off_head = EXE_M_PGAME, EXE_VERTSORT + 4
        off_active, off_activeai, off_anim = (EXE_SPR_ACTIVE,
                                              EXE_SPR_ACTIVEAI,
                                              EXE_SPR_ANIM)
        off_bstats, off_ccfh_dead = EXE_BSTATS, EXE_CCFH_DEAD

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
        # dead flag: the stats member is EMBEDDED on both sides -- ours'
        # real GetBaseStats returns &m_baseStats (spr+off_bstats) and the
        # exe inlined the identical read to [spr+0x838]
        assert EXE_BSTATS + EXE_CCFH_DEAD == EXE_SPR_DEAD
        m.uc.mem_write(spr[i] + off_bstats + off_ccfh_dead,
                       bytes([cfg['dead']]))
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
    'dy-above-skip': dict(n=2, sprites=[dict(pos=(0, -1500))],
                          sq=((0, 's1'), (0, 's2')), nadd=1),
    'dy-below-break': dict(n=2, sprites=[dict(pos=(0, 1500))],
                           sq=((0, 's1'),), nadd=0),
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
    'mixed-walk': dict(n=3, sprites=[dict(dead=1)],
                       sq=((0, 's1'), (0, 's2'), (0, 's3')), nadd=2),
}
