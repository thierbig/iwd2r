"""emu case 0x52D430 CProjectileExploding::AreaEffect (ours 0x6d9e90).

AreaEffect(unsigned char arg) is the exploding-projectile splash
resolver.  Gate m_bPreScan (exe +0x2b0; ours also +0x2b0 post-task-107,
live-asserted): zero -> ret = 1, flag = 1, straight to the round-2
block; non-zero -> round 1
 GetAllInRange + GetAllInRangeBack at the INNER range (m_preCheckRange
0x2a2 both sides), count test (zero -> ret 0 exit past the tail), then
RemoveAll and round 2 at the OUTER range (m_strikeRange 0x2a0 both sides).
Round 2's count -> ret; head test: zero -> tail (flag -> one virtual
0x88 call), non-zero -> the walk: per node GetShare(id) against the
game's object array (SUCCESS static gate), a mask virtual (slot 1)
classifying the shared object (miss -> ReleaseShare, continue), a
second slot-1 sprite test against TYPE_SPRITE (0x31), the position
fetch (cache for sprites / slot-7 virtual for others), then arg == 0
skips the ellipse+LOS gates; otherwise the ellipse test (dy*16, range^2)
and a failing CheckLOS releases and joins the tail.  The spawn join
creates the child via the static DecodeProjectile(childType+1, 0, 0),
copies m_nSpellLevel, m_sourceRes (twice, through the CResRef sret
operator= and the PBD-string ctor), fx WORD, walks this's effect list
(elem slot-1 + CPtrList::AddTail into the child), and fires the child's
slot-27 (0x6c) with [0, 0x32, m_id, walkid, area, x, y]; the walk then
releases the last shared (ReleaseShare) and joins the tail.

Waivers (all listing-verified under /tmp/task97-nsb9f):

 1. Scripted lists: GI/Back are recorded stubs whose rets_writes plant
    {vtable 0, head, tail, count, 0, 0} into the CALLER's own stack
    list local (GI slot 5 / Back slot 4 -- the same local both rounds,
    so round 1 plants count=1 and round 2 plants the walk chain; the
    LAST write before each test wins).  The writes are really performed
    but dropped from comparison (stack target); the exe's count/head
    tests then read the same plants on both sides.

 2. Allocator-safety asymmetry: the exe stack-list ctor 0x7fb239,
    RemoveAll 0x7fb278 and dtor 0x7fb298 run REAL (plex==0 no-ops --
    they do not walk the planted head); ours' inline RemoveAll and its
    real CList dtor (ILT 0x410ca3 -> 0x46b770) DO walk the planted
    list and free nodes through ??3.  ??3 is stubbed inline_ok
    (ours-only extra ??3@YAXPAXI@Z, ILT 0x404bc4 -> 0xb96023
    delete_scalar_size); the walked nodes/list fields live outside the
    compared snapshots (BLK walk nodes are not snapshotted; list
    locals are stack), so the divergence stays invisible.

 3. Stack-placement technique: every fake object (VT_NEW/VT_THIS/
    VT_ELEM/VT_SHARED fake vtables, SHARED, ELEMOBJ, SUB, the factory
    product FP, POS, the ARG cell) lives in the STACK region -- all
    internal offsets normalize to the generic 'STACK*' and writes
    there are dropped by the kept-write predicate, so the exe/ours
    offset divergence (fx WORD new+0x6e/+0x78, fx target SUB+0x9c/
    +0xa0, cache SHARED+0x5362/+0x4a5c) is invisible by construction.

 4. Member-address arguments (GI/Back &center/&type/&terrain and the
    CResRef copy src) are masked 0xFFFF0000: `this` is allocated first
    at BLK_LO, so member addresses fold to 'this' on both sides; the
    old exe/ours member-offset divergence is gone post-task-107 (both
    sides sit at the exe offsets: center +6, type +0x2b4, terrain
    +0xd0, sourceRes +0x18a, live-asserted from ours' PDB).

 5. Object-array alignment: both sides reach the CGameObjectArray at
    game+0x372c (exe literal; ours m_cObjectArray live-asserted).
    The shared array object is placed at BLK_LO+0x8000 ('sent:anim');
    game = A_obj - arr-offset and chitin = game - m_pObjectGame
    (0x1c54, PDB-asserted) PER SIDE, and the per-side chitin global
    (exe 0x8cf6dc / ours g_pBaldurChitin) is planted with it.  BOTH
    exe offsets [chitin+0x1c54] and [chitin+0x1c] are planted because
    the exe release-join deref depth was ambiguous in the listing;
    ours reads its own saved local natively (accessor
    0x40933b -> 0x63a510 lea/ret, left real).  CGameSprite's cache
    m_posOld (0x4a5c, PDB-asserted) hosts the sprite pos cache.

 6. Zero-value neutrality: the fx WORD (new+0x6e/+0x78), m_nSpellLevel,
    m_targetType, m_terrainTable and the sprite-cache dwords are
    planted 0; the image statics the walk compares against
    (TYPE_AIBASE byte 0x01, TYPE_SPRITE byte 0x31, SUCCESS 0x00,
    THREAD_ASYNCH flag 0x00) are byte-identical in both binaries --
    read from each side's own image, no plants.

 7. CResRef plumbing: the PBD-string ctor (exe 0x78a990 /
    ??0CResRef@@QAE@PBD@Z) takes a string LITERAL whose address
    differs per binary (0x8c5cf8 vs 0xc434cb) -> arg_masks [None, 0]
    (zero-width compare).  The ctor stubs plain with ret 'ecx' --
    "ctor returns this": ours' compiled caller takes the CResRef("")
    temp's address from the ctor's EAX (0x708f48 call ctor, 0x708f4d
    push eax; real body 0x71c340 ends `mov ebx,eax` = this) and pushes
    it as operator='s source, while the exe lea's the temp instead
    (0x52d708) and never reads EAX; with ret 0 ours recorded operator=
    sa1=0x0 and DIFFed on every spawn set.  The sret operator= copy
    (exe 0x78ac30 / ??4CResRef@@QAE?AV0@ABV0@@Z, ours both copies go
    through ILT 0x409f98 -> 0x6ebd10) is stubbed plain ret 0; its
    sret results are only ever pushed on as src pointers, never
    dereferenced (the copy's raw arg order is [sret-local, src-member]
    -- src masked 0xFFFF0000 per waiver 4).

 8. The slot-7 position virtual is nargs=0 on both sides; it is
    scripted plain ret POS (shared stack address) so every fetch sees
    the same POSITION.  Per-set call COUNTS stay visible in the record
    (sprite spawn paths fetch twice, non-sprite once -- any mismatch
    surfaces as DIFF, not a silent pass).

 9. One-sided native code: the exe list ctor/RemoveAll/dtor, ours'
    CList dtor and ours' accessor 0x63a510 execute natively (un-stubbed
    callees are never recorded -- machine.py drops only inline_ok
    stubs from the record).

 10. ours calls its helpers through ILT thunks; stubs are placed at the
    map-resolved real bodies and fire when the thunk jmp lands (esp
    still holds the call's retaddr): GI 0x412d32 -> 0x52b530 (the
    __POSITION overload -- ours calls THIS one, not the CPoint-ref
    0x52b2a0), Back 0x410159 -> 0x52b8f0, GetShare 0x404c4b -> 0x59d620,
    CheckLOS 0x40cef5 -> 0x528cf0, ??3 0x404bc4 -> 0xb96023,
    CResRef operator= 0x409f98 -> 0x6ebd10, AddTail 0x41e1ff ->
    0x8fc3f0, CList dtor 0x410ca3 -> 0x46b770.

 11. GI is 8 args in BOTH rounds (exe head dump 0x52d504/0x52d52a
     re-reads [esi+0x16] and re-pushes it for round 2); the factory
     sequence's `movb $1,0x1b(%esp)` writes the caller's own flag
     local, NOT an arg slot -- DecodeProjectile is cdecl nargs=3
     [childType+1 (zero-extended WORD m_childProjectileType + 1), 0, 0]
     returning the child (scripted FP).

 12. Exe slot-27 pushes y,x before area/walkid/m_id so the raw arg
     order is [0, 0x32, m_id, walkid, area, x, y], nargs=7 pop=0x1c.

 13. EH frame: the exe prologue wraps a SEH handler (0x81afd8) around
     fs:[0]; machine.py provides fs and nothing faults in the covered
     sets, so the frame never fires.
"""

import struct
from pathlib import Path

import layout

EXE_POS = 0x6
EXE_VLIST = 0x16
EXE_TERR = 0xD0
EXE_AREA = 0xEA
EXE_MID = 0x5C
EXE_REL = 0x7A
EXE_HEAD = 0x82
EXE_LVL = 0x186
EXE_SRC = 0x18A
EXE_RO = 0x2A0
EXE_RI = 0x2A2
EXE_CNT = 0x2A4
EXE_PRE = 0x2B0
EXE_TYPE = 0x2B4
EXE_NS = 0x2F2
EXE_ARR = 0x372C
EXE_POG = 0x1C54
EXE_CACHE = 0x5362
NID1 = 0xBEEF0
NID2 = 0xBEEF1
MID_V = 0x1234

STUB_PAGE = 0x61000000          # machine.STUB_PAGE
S1 = STUB_PAGE + 0x400          # shared slot 1 (mask / sprite tests)
S7 = STUB_PAGE + 0x410          # shared slot 7 (pos fetch)
S27 = STUB_PAGE + 0x420         # child slot 27 (0x6c)
S34 = STUB_PAGE + 0x430         # this slot 34 (0x88 tail)
E1 = STUB_PAGE + 0x440          # effect element slot 1

STACK_LO = 0x10000000           # machine.STACK_LO
VT_NEW = STACK_LO + 0x000
VT_THIS = STACK_LO + 0x100
VT_ELEM = STACK_LO + 0x1A0
VT_SHARED = STACK_LO + 0x1C0
SHARED = STACK_LO + 0x200
ELEMOBJ = STACK_LO + 0x280
SUB = STACK_LO + 0x300
FP = STACK_LO + 0x400
POS = STACK_LO + 0x600
ARG = STACK_LO + 0x700
A_OBJ = 0x12008000              # BLK_LO + 0x8000 -> 'sent:anim'

CASE = {
    'name': 'CProjectileExploding::AreaEffect',
    'short': 'ProjExpAreaEffect',
    'exe': 0x52D430,
    'size': 0x5C0,              # 0x52D430..0x52D9F0, 1472 bytes
    'ours': ('map', '?AreaEffect@CProjectileExploding@@QAEHE@Z'),
    'convention': 'thiscall',
    'object': None,               # custom build(): world.assemble/settle need the key
    'this_class': 'CProjectileExploding',
    'this_size': 0x420,         # exe extent 0x408 + 4
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'extra': {
        'gi_orig': 0x46CD20,
        'gi_ours': ('map', '?GetAllInRange@CGameArea@@QAEXPAU__POSITION@@'
                          'ABVCPoint@@ABVCAIObjectType@@FPBEAAV?$CTypedPtr'
                          'List@VCPtrList@@PAH@@HH@Z'),
        'back_orig': 0x46D590,
        'back_ours': ('map', '?GetAllInRangeBack@CGameArea@@QAEXABVCPoint@@'
                             'ABVCAIObjectType@@FPBEAAV?$CTypedPtrList@'
                             'VCPtrList@@PAH@@HHH@Z'),
        'los_orig': 0x46A820,
        'los_ours': ('map', '?CheckLOS@CGameArea@@QAEHABVCPoint@@0PBEE@Z'),
        'gs_orig': 0x599A50,
        'gs_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAV'
                           'CGameObject@@I@Z'),
        'rs_orig': 0x599E70,
        'rs_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'dec_orig': 0x51EAF0,
        'dec_ours': ('map', '?DecodeProjectile@CProjectile@@SAPAV1@GPAV'
                            'CGameAIBase@@E@Z'),
        'copy_orig': 0x78AC30,
        'copy_ours': ('map', '??4CResRef@@QAE?AV0@ABV0@@Z'),
        'pbd_orig': 0x78A990,
        'pbd_ours': ('map', '??0CResRef@@QAE@PBD@Z'),
        'at_orig': 0x7FBE4E,
        'at_ours': ('map', '?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z'),
        'dl_ours': ('map', '??3@YAXPAXI@Z'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        # world.py search() requires both chitin_ours and base_ours in
        # extra (it replaces hand-written tables that lack either with a
        # generated default, which needs a sizes.tsv row this address has
        # no entry for); base_* mirrors the g_pChitin pair world.py's own
        # preset uses and is inert on the oracle.py emu path
        'base_orig': 0x8CF6D8,
        'base_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
    'returns': 'u32',
}

_GEO = {}


def _geo(side, pe):
    if side == 'orig':
        assert EXE_POS + 4 == 0xA
        assert EXE_RI - EXE_RO == 2
        assert EXE_CACHE + 4 == 0x5366
        assert EXE_HEAD == 0x82
        return {'pos': EXE_POS, 'vlist': EXE_VLIST, 'terr': EXE_TERR,
                'area': EXE_AREA, 'mid': EXE_MID, 'rel': EXE_REL,
                'head': EXE_HEAD, 'lvl': EXE_LVL, 'src': EXE_SRC,
                'ro': EXE_RO, 'ri': EXE_RI, 'cnt': EXE_CNT,
                'pre': EXE_PRE, 'type': EXE_TYPE, 'ns': EXE_NS,
                'arr': EXE_ARR, 'pog': EXE_POG, 'cache': EXE_CACHE}
    pdb = Path(pe.path).with_suffix('.pdb')
    tr = layout.our_offsets(pdb, 'CProjectileExploding')
    sp = layout.our_offsets(pdb, 'CGameSprite')
    ig = layout.our_offsets(pdb, 'CInfGame')
    ch = layout.our_offsets(pdb, 'CBaldurChitin')
    # post-task-107 ours' CProjectileExploding sits AT the exe offsets -
    # the old ours-vs-exe drift (center/type/terrain/sourceRes/...) is
    # gone, so the live reads assert against the exe listing literals
    assert tr['m_pos'][0] == EXE_POS
    assert tr['m_posVertList'][0] == EXE_VLIST
    assert tr['m_id'][0] == EXE_MID
    assert tr['m_callBackProjectile'][0] == EXE_REL
    assert tr['m_effectList'][0] == EXE_HEAD - 4
    assert tr['m_terrainTable'][0] == EXE_TERR
    assert tr['m_pArea'][0] == EXE_AREA
    assert tr['m_nSpellLevel'][0] == EXE_LVL
    assert tr['m_sourceRes'][0] == EXE_SRC
    assert tr['m_strikeRange'][0] == EXE_RO
    assert tr['m_preCheckRange'][0] == EXE_RI
    assert tr['m_childProjectileType'][0] == EXE_CNT
    assert tr['m_bPreScan'][0] == EXE_PRE
    assert tr['m_targetType'][0] == EXE_TYPE
    assert tr['m_bCheckNonSprites'][0] == EXE_NS
    assert ig['m_cObjectArray'][0] == EXE_ARR
    assert ch['m_pObjectGame'][0] == EXE_POG
    assert sp['m_posOld'][0] == EXE_CACHE
    return {'pos': tr['m_pos'][0], 'vlist': tr['m_posVertList'][0],
            'terr': tr['m_terrainTable'][0], 'area': tr['m_pArea'][0],
            'mid': tr['m_id'][0],
            'rel': tr['m_callBackProjectile'][0],
            'head': tr['m_effectList'][0] + 4,
            'lvl': tr['m_nSpellLevel'][0], 'src': tr['m_sourceRes'][0],
            'ro': tr['m_strikeRange'][0],
            'ri': tr['m_preCheckRange'][0],
            'cnt': tr['m_childProjectileType'][0],
            'pre': tr['m_bPreScan'][0], 'type': tr['m_targetType'][0],
            'ns': tr['m_bCheckNonSprites'][0],
            'arr': ig['m_cObjectArray'][0],
            'pog': ch['m_pObjectGame'][0], 'cache': sp['m_posOld'][0]}


def _rw(slot, head, tail, cnt):
    return [(slot, [0, head, tail, cnt, 0, 0])]


def _node(m, addr, nxt, ident, obj=0):
    m.uc.mem_write(addr, struct.pack('<III', nxt, 0, ident))
    if obj:
        m.uc.mem_write(addr + 8, struct.pack('<I', obj))


def build(side, inp, pe, addrs, ctx):
    from machine import (BLK_LO, BLK_PTR, Machine, blk_alloc)
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    n1 = blk_alloc(0x20)
    n2 = blk_alloc(0x20)
    enode = blk_alloc(0x20)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('arg', ARG, 4, 'val')])
    geo = _geo(side, pe)

    # projectile state
    m.uc.mem_write(this, struct.pack('<I', VT_THIS))
    m.uc.mem_write(this + geo['pre'],
                   struct.pack('<I', inp.get('scan', 1)))
    m.uc.mem_write(this + geo['pos'], struct.pack('<II', 0, 0))
    m.uc.mem_write(this + geo['vlist'],
                   struct.pack('<I', this + 0x30))
    m.uc.mem_write(this + geo['ro'], struct.pack('<H', 100))
    m.uc.mem_write(this + geo['ri'], struct.pack('<H', 100))
    m.uc.mem_write(this + geo['cnt'], struct.pack('<H', 0x2A))
    m.uc.mem_write(this + geo['area'], struct.pack('<I', A_OBJ))
    m.uc.mem_write(this + geo['ns'], struct.pack('<I', 1))
    m.uc.mem_write(this + geo['mid'], struct.pack('<I', MID_V))
    m.uc.mem_write(this + geo['rel'], struct.pack('<I', MID_V))
    m.uc.mem_write(this + geo['head'],
                   struct.pack('<I', enode if inp.get('child') else 0))
    m.uc.mem_write(ARG, struct.pack('<I', inp.get('arg', 1)))
    px, py = inp.get('posxy', (0, 0))
    m.uc.mem_write(POS, struct.pack('<II', px, py))
    if 'cache' in inp:
        m.uc.mem_write(SHARED + geo['cache'],
                       struct.pack('<II', *inp['cache']))

    # walk chain (round-2 list)
    m.uc.mem_write(n1, struct.pack('<III',
                                   n2 if inp.get('nodes') == 2 else 0,
                                   0, NID1))
    m.uc.mem_write(n2, struct.pack('<III', 0, 0, NID2))
    _node(m, enode, 0, 0, obj=ELEMOBJ)

    # chitin -> game -> object-array alignment (waiver 5)
    game = A_OBJ - geo['arr']
    chitin = game - geo['pog']
    assert BLK_LO <= chitin < A_OBJ, hex(chitin)
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + geo['pog'], struct.pack('<I', game))
    m.uc.mem_write(chitin + 0x1C, struct.pack('<I', game))

    # fake vtables (waivers 3/8)
    m.uc.mem_write(VT_SHARED + 4, struct.pack('<I', S1))
    m.uc.mem_write(VT_SHARED + 0x1C, struct.pack('<I', S7))
    m.uc.mem_write(SHARED, struct.pack('<I', VT_SHARED))
    m.uc.mem_write(ELEMOBJ, struct.pack('<I', VT_ELEM))
    m.uc.mem_write(VT_ELEM + 4, struct.pack('<I', E1))
    m.uc.mem_write(VT_NEW + 0x6C, struct.pack('<I', S27))
    m.uc.mem_write(VT_THIS + 0x88, struct.pack('<I', S34))
    m.uc.mem_write(FP, struct.pack('<I', VT_NEW))

    # round-shaped GI/Back rets (waiver 1)
    if not inp.get('scan') or inp.get('r1zero'):
        gi_rets, gi_rw = [0], [_rw(5, 0, 0, 0)]
        bk_rets, bk_rw = [0], [_rw(4, 0, 0, 0)]
    else:
        cnt = inp.get('nodes', 1)
        gi_rets, gi_rw = [0, 0], [_rw(5, 0, 0, 1),
                                  _rw(5, n1, n2 if cnt == 2 else n1, cnt)]
        bk_rets, bk_rw = [0, 0], [_rw(4, 0, 0, 1),
                                  _rw(4, n1, n2 if cnt == 2 else n1, cnt)]

    m.add_stub({'name': 'CGameArea::GetAllInRange', 'kind': 'code',
                'addr': addrs['gi_' + side], 'conv': 'thiscall',
                'nargs': 8, 'pop': 32, 'action': 'plain', 'ret': 0,
                'arg_masks': [None, None, 0xFFFF0000, 0xFFFF0000, None,
                              0xFFFF0000, None, None, None],
                'rets': gi_rets, 'rets_writes': gi_rw})
    m.add_stub({'name': 'CGameArea::GetAllInRangeBack', 'kind': 'code',
                'addr': addrs['back_' + side], 'conv': 'thiscall',
                'nargs': 8, 'pop': 32, 'action': 'plain', 'ret': 0,
                'arg_masks': [None, 0xFFFF0000, 0xFFFF0000, None,
                              0xFFFF0000, None, None, None, None],
                'rets': bk_rets, 'rets_writes': bk_rw})

    # walk support
    gs = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': addrs['gs_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16, 'action': 'plain', 'ret': 0,
          'arg_masks': [None, None, 0xFF, None, None]}
    if inp.get('gs_fail'):
        gs['rets'] = [1]
    elif inp.get('nodes'):
        k = 2 if inp['nodes'] == 2 else 1
        gs['rets'] = [0] * k
        gs['rets_writes'] = [[(2, [SHARED])]] * k
    m.add_stub(gs)
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['rs_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'action': 'plain', 'ret': 0,
                'arg_masks': [None, None, 0xFF, None]})
    los = {'name': 'CGameArea::CheckLOS', 'kind': 'code',
           'addr': addrs['los_' + side], 'conv': 'thiscall',
           'nargs': 4, 'pop': 16, 'action': 'plain', 'ret': 0,
           'arg_masks': [None, 0xFFFF0000, None, 0xFFFF0000, None]}
    if 'los' in inp:
        los['rets'] = [inp['los']]
    m.add_stub(los)

    # spawn plumbing
    dec = {'name': 'CProjectile::DecodeProjectile', 'kind': 'code',
           'addr': addrs['dec_' + side], 'conv': 'cdecl',
           'nargs': 3, 'pop': 0, 'action': 'plain', 'ret': 0}
    if inp.get('spawn'):
        dec['rets'] = [FP]
    m.add_stub(dec)
    m.add_stub({'name': 'CResRef::operator=(sret)', 'kind': 'code',
                'addr': addrs['copy_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'action': 'plain', 'ret': 0,
                'arg_masks': [None, None, 0xFFFF0000]})
    # ret 'ecx' = "ctor returns this": ours' compiled caller pushes the
    # ctor's EAX as operator='s source arg (0x708f48 call ctor, 0x708f4d
    # push eax; real ctor 0x71c340 epilogue `mov ebx,eax` returns this),
    # the exe lea's the temp instead (0x52d708) and never reads EAX --
    # with ret 0 ours recorded operator= sa1=0x0 and DIFFed.
    m.add_stub({'name': 'CResRef::CResRef(PBD)', 'kind': 'code',
                'addr': addrs['pbd_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'plain', 'ret': 'ecx',
                'arg_masks': [None, 0]})
    m.add_stub({'name': 'CPtrList::AddTail', 'kind': 'code',
                'addr': addrs['at_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'plain', 'ret': 0})
    if side == 'ours':
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs['dl_ours'], 'conv': 'cdecl',
                    'nargs': 2, 'pop': 0, 'action': 'plain', 'ret': 0,
                    'inline_ok': True})

    # shared/child virtual slots (waivers 3/8)
    s1 = {'name': 'shared slot1 (type mask)', 'kind': 'code',
          'addr': S1, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
          'action': 'plain', 'ret': 0}
    if inp.get('sh1'):
        s1['rets'] = list(inp['sh1'])
    m.add_stub(s1)
    m.add_stub({'name': 'shared slot7 (pos)', 'kind': 'code',
                'addr': S7, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'action': 'plain', 'default': {'ret': POS}})
    m.add_stub({'name': 'child slot27', 'kind': 'code',
                'addr': S27, 'conv': 'thiscall', 'nargs': 7,
                'pop': 0x1C, 'action': 'plain', 'ret': 0})
    m.add_stub({'name': 'this slot34 (tail)', 'kind': 'code',
                'addr': S34, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'action': 'plain', 'ret': 0})
    e1 = {'name': 'element slot1', 'kind': 'code',
          'addr': E1, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
          'action': 'plain', 'ret': 0}
    if inp.get('child'):
        e1['rets'] = [SUB]
    m.add_stub(e1)
    return m


SET_T = 0x01                # TYPE_AIBASE mask hit, non-sprite
SET_SPR = 0x31              # TYPE_SPRITE

SETS = {
    # m_bPreScan == 0: ret = 1, flag = 1, RemoveAll, round 2 only
    # (empty list) -> head 0 -> tail -> slot-34.
    'gate-zero': dict(scan=0),
    # round-1 count 0 -> ret 0, exit before RemoveAll: no round 2, no
    # tail slot-34, flag stays 0.
    'count-zero': dict(r1zero=1),
    # walk starts, GetShare fails (ret != SUCCESS) -> exit past the
    # tail: no slot-1, no release, no slot-34.
    'walk-share-fail': dict(scan=1, nodes=1, gs_fail=1),
    # two nodes, both mask-test misses -> two ReleaseShare, then tail
    # -> slot-34.
    'walk-miss-loop': dict(scan=1, nodes=2, sh1=[0, 0]),
    # non-sprite shared, pos (0,0) inside the ellipse -> full spawn, no
    # CheckLOS, release join, tail -> slot-34.
    'spawn-basic': dict(scan=1, nodes=1, sh1=[SET_T] * 3, spawn=1),
    # sprite shared, cache (0,0) inside -> spawn; the sprite path takes
    # its cache pos and the join/slot-27 fetches.
    'spawn-sprite': dict(scan=1, nodes=1, sh1=[SET_SPR] * 3, spawn=1,
                         cache=(0, 0)),
    # sprite shared, cache (0,1000) outside -> CheckLOS fails ->
    # release join, no spawn.
    'spawn-sprite-los-fail': dict(scan=1, nodes=1, sh1=[SET_SPR, SET_SPR],
                                  cache=(0, 1000), los=0),
    # non-sprite, pos (0,1000) outside -> CheckLOS fails -> release
    # join, no spawn.
    'outside-los-fail': dict(scan=1, nodes=1, sh1=[SET_T, SET_T],
                             posxy=(0, 1000), los=0),
    # arg == 0: ellipse+LOS skipped entirely (CheckLOS scripted 1 but
    # unconsumed), straight to spawn.
    'arg-zero': dict(scan=1, nodes=1, sh1=[SET_T] * 3, spawn=1, arg=0,
                     posxy=(0, 1000), los=1),
    # full spawn with a one-element effect list: elem slot-1 -> SUB, fx
    # WORD copy, AddTail into the child.
    'spawn-children': dict(scan=1, nodes=1, sh1=[SET_T] * 3, spawn=1,
                           child=1),
    # ellipse boundary EQUALITY: dx=100, dy=0 -> dy^2*16/9 + dx^2 ==
    # range^2 (100*100) -> the exe's `jl` (strict, 0x52D668) is NOT
    # taken -> CheckLOS runs (scripted 1) and the spawn still happens;
    # proves ours' `<` is strict (a `<=` would skip CheckLOS -> DIFF).
    'boundary-equal': dict(scan=1, nodes=1, sh1=[SET_T] * 3, spawn=1,
                           posxy=(100, 0), los=1),
}
