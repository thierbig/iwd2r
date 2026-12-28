"""0x57F390 CProjectile85133C::Fire(CGameArea*, int, int, CPoint, int,
short) -- the parent lightning-arrow Fire: shares the caster, reads the
caster pos, computes nDistance + the four launch points, then builds a
CProjectileLightningBolt per point and launches it (evidence row for the
FixProjectileLightning family; the bolt's own Fire 0x580B30 is c580b30).

Vanilla (exe disasm, /tmp listing): SEH frame; chitin chain
`mov eax,[0x8cf6dc]; mov eax,[eax+0x1c54]` INLINED; dl = THREAD_ASYNCH
(0x851873); GetShare 0x599a50(source, dl, &S, -1); `cmp al,[0x85186c]`
(SUCCESS) -- miss arm jumps STRAIGHT to the epilogue (0x57f3e1 ->
0x57f62b): NO GetPos, NO helper, NO bolt, NO ReleaseShare.  Hit:
GetPos `call [edx+0x1c]` on the shared sprite; dx/ty deltas;
CUtil_Hypotenuse 0x7e8034 + __ftol 0x7e812c -> ebx = nDistance
(NATIVE, in-image); targetPos.y reloaded under the pushed double
(0x57f43b) and stored as points[0].y (0x57f45a; points[0].x came off ebp
0x57f443) -- nHeight/nType are NEVER read; three NATIVE sub_5847B0 0x5847b0
calls build points[1..3] from the perpendicular/anti-parallel deltas
with radius = nDistance; points[0] = targetPos.  Loop 4x
(0x57f4d0): operator_new 0x7fc95b(0x2e8); CResRef("LightnT" 0x8acfd4)
temp 0x78a9d0; CProjectileSingleTarget ctor 0x578110(CResRef BY VALUE,
ret 8); IcewindCProjectileTargetMap ctor 0x55acc0; inline vptr store
0x8513bc + field inits (all into the bolt blob); word[+0x70]=0x14;
word[+0x1d8]=0x10; sub_586A90(1) 0x586a90; CResRef("TRA_09") +
operator= 0x78ac30 -> [+0x152]; byte[+0x16a]=1; [+0x1c2]=1; effect
walk [this+0x82] -> node data [node+8] -> Copy `call [edx+4]` ->
AddEffect 0x51ea90; launch `call [edx+0x6c]`(pArea=[S+0x12],
source=[S+0x5c], target=[0x851878]=INVALID, pt, 0, 0) ret 0x1c;
ReleaseShare 0x599e70(id, flag, -1); `ret 0x1c`.  Ours
(src/CProjectile.cpp:5984): identical shape -- real
GetObjectGame/GetObjectArray, same GetPos/Copy vtable slots (+0x1c,
+4), inline sqrt for the distance, points[] then the same per-bolt
construction, AddEffect of effect->Copy(), child Fire with
CGameObjectArray::INVALID_INDEX, ReleaseShare tail.

Differential payload: the CHILD FIRE STUB LOG.  All seven args of every
launch compare unmasked (default {}): this=bolt, pArea (the planted
area blob), source (the planted sprite m_id), INVALID (exe image
constant [0x851878] vs ours' own constant -- a mismatch here is a REAL
finding), and the four computed point pairs = the whole numeric result
of the row; plus the per-iteration stub sequence new/ctor/vfx and the
effect-walk Copy/AddEffect pairs and their counts.  The child Fire stub
also carries arg_dwords on `this` (build()): at every launch the bolt's
m_speed, m_fireSoundRef (8 bytes), m_bHasHeight, field_1C2, field_1D8,
m_beamRange and m_targetMap.m_nRange are recorded exe-offset vs PDB
offset and compared -- Fire's own per-bolt stores (0x57f546/0x57f550/
0x57f569/0x57f56f/0x57f5a3/0x57f586/0x57f58c) sit in the dropped bolt
blob of waiver 1 and are visible ONLY here.

WAIVERS (standing layout drift, c5806c0 covers the bolt ctor bytes):
1. The bolt blob lives at STACK_LO+0x2000 -- a constant STACK-region
   address both sides -- so every inline bolt-construction write (vptr,
   [+0x2ae]/[+0x2b2]/[+0x2b6]/[+0x2ca]/[+0x2d2]/[+0x2e4], word
   [+0x70]/[+0x1d8], the TRA_09 CResRef at [+0x152], targetMap ctor
   0x55acc0, and ours' drifted equivalents m_speed/m_effectList/
   m_fireSoundRef/m_bHasHeight/field_1C2/field_1D8/m_visualEffect/
   m_beamRange/m_targetMap at exe 0x70/0x7e/0x152/0x16a/0x1c2/0x1d8/
   0x2a2/0x2ae/0x2b2 vs ours 0x7a/0x88/0x170/0x188/0x1e4/0x1f2/0x2bc/
   0x2c8/0x2cc) drops from BOTH lanes' write-seq and final_state via
   machine keep().  The compared state stays: this (m_effectList head),
   the arg blocks, and the fixture blobs.
2. BoltCtor is an ASYMMETRIC dual stub under one name: exe 0x578110
   takes CResRef by VALUE (2 stack slots, pop 8), ours 0x6b8c60 takes
   const char* (1 slot, pop 4).  Both record nargs 1 with the value
   arg masked to 0 (incommensurate payloads: exe inlined ref bytes vs
   ours' literal VA); the exe's second dword stays on the stack and is
   popped by pop 8.  The bolt VPTR is PRE-PLANTED at bolt+0 both
   sides: the exe's inline store 0x57f522 overwrites the plant into
   the dropped stack region (and its dispatch [edx+0x6c] then reads
   the inline store), ours' stubbed ctor leaves the plant in place
   and [edx+0x6c] dispatches off it.
3. operator_new's size arg is masked (exe 0x2E8 vs ours' drifted
   sizeof >= 0x2F8); the returned pointer is the same bolt constant
   both sides, so every receiver taken off it compares unmasked.
4. sub_586A90 (IcewindCVisualEffect) is stubbed (video internals):
   receiver masked (drifted bolt offsets 0x2a2 vs 0x2bc), the BOOL arg
   compares.
5. GetPos and the effect Copy ride fake vtables planted at the SAME
   heap addresses both sides (sprite slot +0x1C -> GetPos pocket
   returning the caster CPoint blob; effect slot +4 -> Copy pocket
   returning a fixed copy blob) -- c580b30 / c46e130 precedent; the
   caster coords travel through the GetPos stub log (compared).
6. nHeight/nType are never read in the exe and (void)-cast in ours; the
   launch constants (0, 0) still compare in the child stub args.
7. sub_5847B0/CUtil_Hypotenuse/__ftol run NATIVE both sides; the exe
   chain is x87 double and, since the 7930139d0 fix (this case's
   hit-edge-args set caught the old delta-truncating port), ours is
   too: one truncation of the coordinate SUM.  The exe still truncates
   at x87 64-bit mantissa where ours truncates 53-bit doubles (both
   round toward zero), so every set is chosen with fractional parts
   >= 0.06 from a truncation boundary (all perpendicular scales are
   the exact 1.0 except 'happy' 721/721.11 and 'hit-edge-args'
   28/28.28).
8. The exe's inlined IcewindCProjectileTargetMap ctor 0x55acc0 (call
   site 0x57f51d) is stubbed ORIG-ONLY with inline_ok: ours has no
   out-of-line counterpart (our bolt-ctor stub swallows the whole
   construction), and run natively it builds a real CString-keyed map
   through the native allocator/CString/insert machinery, which dies
   in std::_Tree under the stubbed operator_new.  Its writes land in
   the dropped STACK region (waiver 1) and nothing in the compared
   window reads the map (child Fire is stubbed).

SETS cover: the GetShare miss arm (all-zero stub log is the detector:
no GetPos/new/ctor/vfx/Copy/AddEffect/child-Fire/ReleaseShare may
fire), the happy 4-bolt launch with one listed effect, the exact-3-4-5
and whirlwind-style geometry, pure negative deltas, a negative-coords
diagonal, an EMPTY effect list (no Copy/AddEffect), and pass-through
edges (nHeight 0, nType -1, source 0, target -1), and TWO / THREE listed
effects (the later rounds of the effect walk: exe back edge 0x57f5cc ->
0x57f5b6, ours' while -- each listed effect has its own Copy pocket
returning its own copy blob, so the pairing Copy(eff_i) -> AddEffect is
in the log per bolt).
Zero delta is deliberately NOT driven: radius = nDistance = 0 makes the helper scale
0/0 -> NaN -> ftol/cvttts2si integer-indefinite (never copy UB).

NOT TESTED (never driven, all UB or emu-only limits):
- the failed-new arm: `test esi,esi; je 0x57f544` -> esi = 0 and the very
  next store `mov [esi+0x2ae],0x12c` (0x57f546) writes NULL+0x12C (exe
  UB; ours' `new` throws instead of returning NULL, so the arm does not
  exist in ours).  Only reachable through operator_new returning NULL.
- a NULL pObject after a successful GetShare: the exe calls GetPos
  through it at once (0x57f3ed, UB; ours derefs the same way).
- dx*dx + dy*dy as 32-bit imul (0x57f40b-0x57f415) overflows for deltas
  beyond 46340: wraps/negative in the exe, int overflow in ours.
- the x87-vs-double truncation boundary (waiver 7).
- the inlined base-ctor tail 0x57f50f-0x57f538 (vptr/owner/strike
  interval/service period) and the exe-only target-map ctor 0x55acc0
  (stubbed, waiver 8): nothing compared reads them here.
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (evidence 57F390.md)
EXE_G_GAME_MEMBER = 0x1C54
EXE_ARRAY_OFF = 0x372C
EXE_BOLT_VTBL = 0x8513BC
EXE_SPRITE_M_AREA = 0x12
EXE_SPRITE_M_ID = 0x5C

CASE = {
    'name': 'CProjectile85133C::Fire',
    'short': 'CProjectile85133C::Fire',
    'exe': 0x57F390,
    'ours': 'CProjectile85133C::Fire',
    'convention': 'thiscall',
    'this_class': 'CProjectile85133C',
    'this_size': 0x1B0,
    'members': ('m_effectList',),
    'field_mapped': False,
    'extra': {
        'share_orig': 0x599A50,
        'share_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'release_orig': 0x599E70,
        'release_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'childfire_orig': 0x580B30,
        'childfire_ours': ('map',
                           '?Fire@CProjectileLightningBolt@@UAEXPAVCGameArea@@HHVCPoint@@HF@Z'),
        'addeffect_orig': 0x51EA90,
        'addeffect_ours': ('map', '?AddEffect@CProjectile@@QAEXPAVCGameEffect@@@Z'),
        'new_orig': 0x7FC95B,
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'boltctor_orig': 0x578110,
        'boltctor_ours': ('map', '??0CProjectileLightningBolt@@QAE@PBD@Z'),
        'vfx_orig': 0x586A90,
        'vfx_ours': ('map', '?sub_586A90@IcewindCVisualEffect@@QAEXE@Z'),
        'targetmap_orig': 0x55ACC0,
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'boltvtbl_ours': ('map', '??_7CProjectileLightningBolt@@6B@'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STACK_LO, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    # Fire's seven stack slots, C++ order: pArea, source, target,
    # targetPos.x, targetPos.y, nHeight, nType
    area = blk_alloc(0x40)
    srcb = blk_alloc(4)
    m.uc.mem_write(srcb, struct.pack('<i', inp['source']))
    tgtb = blk_alloc(4)
    m.uc.mem_write(tgtb, struct.pack('<i', inp['target']))
    txb = blk_alloc(4)
    m.uc.mem_write(txb, struct.pack('<i', inp['tx']))
    tyb = blk_alloc(4)
    m.uc.mem_write(tyb, struct.pack('<i', inp['ty']))
    hgtb = blk_alloc(4)
    m.uc.mem_write(hgtb, struct.pack('<i', inp['nHeight']))
    typb = blk_alloc(4)
    m.uc.mem_write(typb, struct.pack('<i', inp['nType']))
    m.arg_blocks = [('pArea', area, 0x40, 'ref'),
                    ('source', srcb, 4, 'val'),
                    ('target', tgtb, 4, 'val'),
                    ('tpos_x', txb, 4, 'val'),
                    ('tpos_y', tyb, 4, 'val'),
                    ('nHeight', hgtb, 4, 'val'),
                    ('nType', typb, 4, 'val')]

    # deterministic blob order -- IDENTICAL on both sides so every
    # compared address matches
    effvt = blk_alloc(0x40)
    eff = blk_alloc(0x20)
    copy = blk_alloc(0x20)
    node = blk_alloc(0x10)
    cpt = blk_alloc(8)
    pobj = blk_alloc(0x80)   # 0x40 vtable+planted fields, id/area plants sit past 0x40
    sprvt = blk_alloc(0x40)

    # one listed effect: node {pNext=0, pPrev=0, data=eff}, eff's fake
    # vtable slot +4 = Copy pocket (exe walks [node+8] / [edx+4],
    # 0x57f5b8/0x57f5bf)
    m.uc.mem_write(effvt + 4, struct.pack('<I', STUB_PAGE + 0x440))
    m.uc.mem_write(eff, struct.pack('<I', effvt))
    m.uc.mem_write(node, struct.pack('<II', 0, 0))
    m.uc.mem_write(node + 8, struct.pack('<I', eff))
    head = node if inp.get('head', 1) else 0

    # the effect-list head pointer sits at m_effectList + 4 BOTH sides
    # (CObject-vptr CList: exe m_effectList 0x7e -> head 0x82 read
    # 0x57f5ac; ours 0x88 -> 0x8C)
    off = ctx['off'][side]
    m.set_this(off['m_effectList'] + 4, struct.pack('<I', head))

    # the shared sprite: fake vtable slot +0x1C = GetPos pocket (same
    # mechanism as c580b30)
    m.uc.mem_write(cpt, struct.pack('<ii', inp['cx'], inp['cy']))
    m.uc.mem_write(sprvt + 0x1C, struct.pack('<I', STUB_PAGE + 0x100))
    m.uc.mem_write(pobj, struct.pack('<I', sprvt))
    # CGameObject plants: exe m_pArea +0x12 / m_id +0x5c (listing
    # 0x57f5e9/0x57f5e6); ours live via the PDB
    if side == 'orig':
        id_off, area_off = EXE_SPRITE_M_ID, EXE_SPRITE_M_AREA
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        goff = layout.our_offsets(pdb, 'CGameObject')
        id_off = goff['m_id'][0]
        area_off = goff['m_pArea'][0]
    m.uc.mem_write(pobj + id_off, struct.pack('<I', inp['source'] & 0xFFFFFFFF))
    m.uc.mem_write(pobj + area_off, struct.pack('<I', area))

    # the bolt blob: constant STACK-region address both sides (waiver 1)
    bolt = STACK_LO + 0x2000
    m.uc.mem_write(bolt, struct.pack(
        '<I', EXE_BOLT_VTBL if side == 'orig' else addrs['boltvtbl_ours']))

    # G2 seam: chitin -> game -> CGameObjectArray, one absolute address
    # both sides (c405f60 / c580b30)
    game = blk_alloc(0x4000)
    chitin = blk_alloc(0x2000)
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    if side == 'orig':
        m.uc.mem_write(chitin + EXE_G_GAME_MEMBER,
                       struct.pack('<I', game))
        game_pad = 0
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        gog = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        arr = layout.our_offsets(pdb, 'CInfGame')['m_cObjectArray'][0]
        game_pad = EXE_ARRAY_OFF - arr
        m.uc.mem_write(chitin + gog,
                       struct.pack('<I', game + game_pad))
    arrobj = game + EXE_ARRAY_OFF        # self-referential: load or lea agree
    m.uc.mem_write(game + EXE_ARRAY_OFF, struct.pack('<I', arrobj))

    # LATER ROUNDS of the effect walk (exe back edge 0x57f5cc -> 0x57f5b6,
    # ours' while): nodes=2/3 chain further nodes after node0, each with
    # its OWN effect object and its OWN Copy pocket returning its OWN copy
    # blob, so the stub log shows which effect every Copy/AddEffect pair
    # carried (a side that re-walked node0 or stopped early shows it).
    # Allocated after game/chitin: every one-node set keeps its addresses.
    chain = [(node, eff, copy)]
    for i in range(1, inp.get('nodes', 1)):
        evt_i = blk_alloc(0x40)
        eff_i = blk_alloc(0x20)
        copy_i = blk_alloc(0x20)
        node_i = blk_alloc(0x10)
        m.uc.mem_write(evt_i + 4, struct.pack('<I', STUB_PAGE + 0x440 + 8 * i))
        m.uc.mem_write(eff_i, struct.pack('<I', evt_i))
        m.uc.mem_write(node_i, struct.pack('<II', 0, 0))
        m.uc.mem_write(node_i + 8, struct.pack('<I', eff_i))
        prev_node = chain[-1][0]
        m.uc.mem_write(prev_node, struct.pack('<I', node_i))      # pNext
        m.uc.mem_write(node_i + 4, struct.pack('<I', prev_node))  # pPrev
        chain.append((node_i, eff_i, copy_i))

    # the PER-BOLT STORES made visible: the bolt blob sits in the dropped
    # STACK region (waiver 1), so its fields ride the child Fire stub log
    # instead -- arg_dwords records, at every launch, the dwords behind
    # `this` (the bolt): exe offsets vs ours' PDB offsets, paired by
    # meaning: m_speed, m_fireSoundRef (both dwords), m_bHasHeight,
    # field_1C2, field_1D8, m_beamRange, m_targetMap.m_nRange (the exe
    # stores the range as a DWORD, 0x57f550: word + the two pad bytes
    # after it).  The high halves of the byte/word fields are 0 on both
    # sides before Fire's stores: ours' ctor is stubbed, and the exe's
    # inlined ctor tail (0x57f50f-0x57f538) touches none of them.
    if side == 'orig':
        bolt_dw = [0x70, 0x152, 0x156, 0x16A, 0x1C2, 0x1D8, 0x2AE, 0x2E4]
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        boff = layout.our_offsets(pdb, 'CProjectileLightningBolt')
        rng = layout.nested_offset(pdb, 'CProjectileLightningBolt',
                                   ['m_targetMap', 'm_nRange'])
        # a stale (first-wins) PDB record would fake an EQUAL: order check
        assert (boff['m_speed'][0] < boff['m_fireSoundRef'][0]
                < boff['m_bHasHeight'][0] < boff['field_1C2'][0]
                < boff['field_1D8'][0] < boff['m_beamRange'][0]
                < boff['m_targetMap'][0] < rng
                <= boff['m_targetMap'][0] + 0x32), ('bolt layout', boff, rng)
        bolt_dw = [boff['m_speed'][0], boff['m_fireSoundRef'][0],
                   boff['m_fireSoundRef'][0] + 4, boff['m_bHasHeight'][0],
                   boff['field_1C2'][0], boff['field_1D8'][0],
                   boff['m_beamRange'][0], rng]

    # GetShare(source, THREAD_ASYNCH, &S, INFINITE): exe pushes -1, &S,
    # flag, source (source LAST = slot1, &S = slot3, listing
    # 0x57f3c3-0x57f3d0); hit writes pobj over slot3 (&S); miss leaves it
    # and the fail arm runs bare
    m.add_stub({'name': 'CGameObjectArray::GetShare', 'kind': 'code',
                'addr': addrs['share_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, 0xFF, 0, None],
                'default': ({'ret': 2} if inp.get('miss') else
                            {'writes': [(2, [pobj])], 'ret': 0})})
    # vstub GetPos on the shared sprite
    m.add_stub({'name': 'CGameObject::GetPos', 'kind': 'code',
                'addr': STUB_PAGE + 0x100, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'default': {'ret': cpt}})
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['release_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, 0xFF, None],
                'default': {'ret': 0}})
    # the CHILD FIRE -- all args compare (the differential payload), and
    # the bolt fields behind `this` ride along (arg_dwords, see above)
    m.add_stub({'name': 'CProjectileLightningBolt::Fire', 'kind': 'code',
                'addr': addrs['childfire_' + side], 'conv': 'thiscall',
                'nargs': 7, 'pop': 28, 'arg_dwords': {0: bolt_dw},
                'default': {}})
    m.add_stub({'name': 'CProjectile::AddEffect', 'kind': 'code',
                'addr': addrs['addeffect_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {}})
    # operator new: size masked (waiver 3), returns the bolt constant
    m.add_stub({'name': 'operator_new', 'kind': 'code',
                'addr': addrs['new_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': bolt}})
    # the bolt ctor: ASYMMETRIC dual stub under one name (waiver 2).
    # nargs 1 BOTH sides (recorded count must match): the exe's second
    # by-value CResRef dword stays on the stack and is popped via pop 8,
    # the arg VALUE is masked to 0 both sides (incommensurate payloads:
    # exe inlined ref bytes vs ours' literal VA).
    m.add_stub({'name': 'CProjectileLightningBolt::ctor', 'kind': 'code',
                'addr': addrs['boltctor_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': (8 if side == 'orig' else 4),
                'arg_masks': [None, 0],
                'ret': 'ecx', 'default': {}})
    # IcewindCVisualEffect::sub_586A90: receiver masked (waiver 4)
    m.add_stub({'name': 'IcewindCVisualEffect::sub_586A90', 'kind': 'code',
                'addr': addrs['vfx_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [0, None],
                'default': {'ret': 0}})
    # exe-only: the inlined target-map ctor, stubbed (waiver 8)
    if side == 'orig':
        m.add_stub({'name': 'IcewindCProjectileTargetMap::ctor',
                    'kind': 'code', 'addr': addrs['targetmap_orig'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'ret': 'ecx', 'inline_ok': True, 'default': {}})
    # vstub CGameEffect::Copy off the fake effect vtable slot +4
    m.add_stub({'name': 'CGameEffect::Copy', 'kind': 'code',
                'addr': STUB_PAGE + 0x440, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'default': {'ret': copy}})
    # one Copy pocket per further listed effect (same stub name, own slot)
    for i in range(1, len(chain)):
        m.add_stub({'name': 'CGameEffect::Copy', 'kind': 'code',
                    'addr': STUB_PAGE + 0x440 + 8 * i, 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0,
                    'default': {'ret': chain[i][2]}})
    # sub_5847B0 (exe 0x5847B0) + CUtil_Hypotenuse 0x7e8034 + __ftol
    # 0x7e812c run NATIVE both sides (waiver 7)
    return m


W = dict(cx=100, cy=80, tx=700, ty=480, source=0x1234,
         target=0x5678, nHeight=0x20, nType=3)

SETS = {
    # GetShare misses (ret 2): the stub log must show NO GetPos, NO new,
    # NO ctor, NO child Fire, NO ReleaseShare on either side
    'share-miss': dict(W, miss=True),
    # happy launch: |d| = sqrt(600^2+400^2) = 721.11 -> nDistance 721,
    # four bolts from targetPos + 3 perpendicular points
    'happy': dict(W),
    # d = (3,4), |d| = 5 exactly -> perpendicular scales exactly 1.0
    'hit-exact': dict(W, cx=1000, cy=2000, tx=1003, ty=2004),
    # the whirlwind-style geometry (300,400), |d| = 500 exactly
    'hit-whirlwind-300': dict(W, cx=0, cy=0, tx=300, ty=400),
    # pure negative deltas, |d| = 500 exactly
    'hit-beyond': dict(W, cx=0, cy=0, tx=-300, ty=-400),
    # pure negative x delta (dy = 0), |d| = 600 exactly
    'hit-neg-x': dict(W, cx=500, cy=200, tx=-100, ty=200),
    # pure negative y delta (dx = 0), |d| = 300 exactly
    'hit-neg-y': dict(W, cx=0, cy=0, tx=0, ty=-300),
    # negative-coords diagonal d = (3,-4), |d| = 5 exactly
    'hit-diag-tiny': dict(W, cx=-500, cy=-1000, tx=-497, ty=-1004),
    # EMPTY effect list: no Copy / no AddEffect may appear
    'no-effects': dict(W, head=0),
    # LATER ROUNDS of the effect walk: two / three listed effects -> per
    # bolt one Copy + one AddEffect per effect, each Copy handing its own
    # effect to its own copy blob (8+8 and 12+12 calls over the four bolts)
    'two-effects': dict(W, nodes=2),
    'three-effects': dict(W, cx=0, cy=0, tx=300, ty=400, nodes=3),
    # pass-through edges: height 0, type -1, source 0, target -1
    # (scale 28/28.28, >= 0.06 from a truncation boundary)
    'hit-edge-args': dict(W, cx=10, cy=20, tx=30, ty=40,
                          nHeight=0, nType=-1, source=0, target=-1),
}
