"""0x46DDC0 CGameArea::sub_46DDC0(x, y, const CAIObjectType& type,
SHORT range, const BYTE* terrainTable, BOOL checkLOS, BOOL seeInvisible,
BYTE nNearest, BOOL summonedOnly) -- nearest-n type search over the
y-sorted list (exe 0x46DDC0-0x46E12D, ret 0x24; ours CGameArea.cpp:1753,
mangled ?sub_46DDC0@CGameArea@@QAEHHHABVCAIObjectType@@FPBEHHEH@Z,
0x5399F0; evidence docs/evidence/46DDC0.md).

Shape, verified instruction-by-instruction against both listings:
  - negative x or y returns INVALID_INDEX (-1) immediately.
  - allocates two nNearest+1 entry tables: distances = range*range + 1,
    ids = -1 (exe stack 12 entries; ours 256).
  - yScaled = 4*y/3; walks m_lVertSort head (exe [this+0x996], ours live
    m_lVertSort+4) over NULL-terminated {+0 next, +8 id} nodes.
  - GetShare(id, THREAD_ASYNCH, &pObj, -1): miss skips to next node
    WITHOUT ReleaseShare; hit reads GetPos (vtable +0x1C) once per
    distance and once per LOS check.
  - y gates on 4*objY/3: yScaled - yObj > range releases and continues;
    yObj - yScaled > range releases and BREAKS the walk.
  - sprite candidates (type == GET_OBJECT_TYPE sprite 0x31) require
    m_active/m_activeAI/m_activeImprisonment all nonzero, then
    GetAnimation()->GetAboveGround() nonzero, then
    IsVisibleToCaller(seeInvisible) nonzero.  Non-sprites skip all of it.
  - every object reaching here must pass GetAIType().OfType(type,0,0)
    and, when summonedOnly, bit 0x10000000 of the DWORD at +0x920.
  - squared distance dx^2+dy^2 compared against each table entry; when
    checkLOS, CheckLOS(CPoint(x,y), pObj->GetPos(), terrainTable, 0) is
    called per slot until it passes (a failure moves to the next slot
    and checks again).  Insertion shifts entries (nNearest - i)*4 bytes
    via memmove and stores distance+id; after the walk, while nNearest>0
    and ids[nNearest]==-1 decrement; return ids[nNearest].
  - shared release tail on every hit (including break arm).

Fixture / layout drift (live PDB offsets on ours, exe literals checked in
objdump):
  - area m_pGame exe +0x234 / ours +0x234 live; m_lVertSort head exe
    +0x996 / ours live m_lVertSort+4 (0x9a4).
  - chitin -> CInfGame -> array: g2.plant_g2 seam; exe inline
    [chitin+0x1C54]+0x372C vs ours real GetObjectGame/GetObjectArray
    (0x40934F -> 0x63A5B0); both compute the same game+0x372C receiver.
  - sprite fields: exe m_active/+0x50A6, m_activeAI/+0x50AA,
    m_activeImprisonment/+0x50AE, m_animation pointer +0x50F0; ours live
    PDB offsets m_active/m_activeAI/m_activeImprisonment and embedded
    m_animation at offs(m_animation); GetAboveGround on ours is the real
    body entry stubbed with this masked (exe's is the per-animation
    vtable +0xBC slot): pointer-vs-embedded CGameAnimation, same pattern
    as c46d140/c47a1c0.  Both sides use the same object/pos/CAIObjectType
    blobs at identical aux/blk addresses.
  - derived general state: exe reads DWORD [obj+0x920] directly; ours
    m_derivedStats.m_generalState live nested offset (also 0x920 today).

Waivers (compiler-shape asymmetries, all listing-verified):
  - GetObjectType vtable +4 stub is inline_ok: exe calls it THREE times
    per visited candidate (active gate, animation gate, visibility gate),
    ours calls it TWICE (active gate, then dwState computation).  Same
    answer per object; branches/return still pin behaviour.
  - GetPos vtable +0x1C stub is inline_ok: exe CSEs one GetPos call for
    both coordinates, ours calls it twice (`GetPos().x`/`GetPos().y`) and
    once more for the LOS arm.  Same posp values; CheckLOS's pos arg is
    still compared in the CheckLOS stub call.
  - GetShare/ReleaseShare flag args masked 0xFF (BYTE THREAD_ASYNCH read
    from each side's image, planted 1 both sides).  &pObj / temp CPoint
    live on each stack -> normalized STACK*.
  - CheckLOS this/args compare unmasked: receiver is area `this` (same
    blk address), &pt is STACK*, terrainTable is the arg block pointer,
    final 0 matches.
  - GetAboveGround `this` masked 0 (see pointer-vs-embedded note);
    answers keyed per object via ret_by_ecx on the side-appropriate
    receiver (exe anim object, ours embedded field address).

KNOWN-DIVERGENCE, excluded from SETS: with summonedOnly=1 on a
NON-sprite object whose memory has bit 0x10000000 set at +0x920, the exe
reads the DWORD from the object directly and accepts, while ours takes
dwState=0 for non-sprite objects and rejects (documented in the evidence
note and the source NOTE).  Not exercised (no non-sprite set plants that
bit); the non-sprite summonedOnly path with state 0 is covered and
agrees.  UNFIXABLE/EXCLUDED: exe's NULL-m_animation UtilAssert 0x844 arm
is not drivable because exe would then NULL-deref the animation vtable;
fixture keeps every sprite animation pointer non-NULL.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CGameArea::sub_46DDC0',
    'short': 'CGameArea::sub_46DDC0',
    'exe': 0x46DDC0,
    'ours': ('map',
             '?sub_46DDC0@CGameArea@@QAEHHHABVCAIObjectType@@FPBEHHEH@Z'),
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
        'oftype_ours': ('map',
                        '?OfType@CAIObjectType@@QBEHABV1@HH@Z'),
        'checklos_orig': 0x46A820,
        'checklos_ours': ('map',
                          '?CheckLOS@CGameArea@@QAEHABVCPoint@@0PBEE@Z'),
        'vis_orig': 0x727B80,
        'vis_ours': ('map',
                     '?IsVisibleToCaller@CGameSprite@@QAEHH@Z'),
        'abg_ours': ('map', '?GetAboveGround@CGameAnimation@@QAEHXZ'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'suc_orig': 0x85186C,
        'suc_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'ta_orig': 0x851873,
        'ta_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
        # ours' table shift calls the memmove import through the
        # in-image thunk 0xbc4519 (IAT slot 0x1031a1c); the exe calls its
        # in-image 0x7E84F0 directly.  emulated with action 'copy' (reads
        # the source before writing, so overlap-safe); inline_ok because
        # the exe's internal call is not a recorded stub.
        'memmove_ours': ('import', 'memmove'),
    },
    'returns': 'u32',
}

# exe literals (objdump 0x46ddc0-0x46e12d)
EXE_M_PGAME = 0x234
EXE_VERTSORT_HEAD = 0x996
EXE_ACTIVE = 0x50A6
EXE_ACTIVEAI = 0x50AA
EXE_ACTIVEIMP = 0x50AE
EXE_ANIM_PTR = 0x50F0
EXE_GENSTATE = 0x920
TYPE_SPRITE = 0x31

VT_OBJT = 0x100
VT_POS = 0x110
VT_AI = 0x120
VT_ABG = 0x130

IDS = (0x4002, 0x4003, 0x4004)
OBJ_SZ = 0x5100


def _cfgs(inp):
    planted = inp.get('objs', [])
    defaults = [(5000, 0), (5200, 0), (5400, 0)]
    out = []
    for i in range(3):
        c = planted[i] if i < len(planted) else {}
        out.append({
            'pos': c.get('pos', defaults[i]),
            'type': c.get('type', TYPE_SPRITE),
            'active': c.get('active', 1),
            'activeai': c.get('activeai', 1),
            'activeimp': c.get('activeimp', 1),
            'ag': c.get('ag', 1),
            'vis': c.get('vis', 1),
            'ai_ok': c.get('ai_ok', 1),
            'state': c.get('state', 0),
        })
    return out


def build(side, inp, pe, addrs, ctx):
    from machine import (BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc)
    import g2

    g2.AUX_PTR[0] = g2.AUX_LO
    BLK_PTR[0] = BLK_LO

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        o_area = layout.our_offsets(pdb, 'CGameArea')
        o_spr = layout.our_offsets(pdb, 'CGameSprite')
        off_mpgame = o_area['m_pGame'][0]
        off_head = o_area['m_lVertSort'][0] + 4
        off_active = o_spr['m_active'][0]
        off_activeai = o_spr['m_activeAI'][0]
        off_activeimp = o_spr['m_activeImprisonment'][0]
        off_anim = o_spr['m_animation'][0]
        off_genstate = layout.nested_offset(
            pdb, 'CGameSprite', ('m_derivedStats', 'm_generalState'))
        assert off_mpgame + 4 <= CASE['this_size']
        assert off_head + 4 <= CASE['this_size']
        assert max(off_active, off_activeai, off_activeimp, off_anim,
                   off_genstate) + 4 <= OBJ_SZ
        g2offs = g2.ours_g2_offsets(pdb)
    else:
        off_mpgame = EXE_M_PGAME
        off_head = EXE_VERTSORT_HEAD
        off_active, off_activeai, off_activeimp = (
            EXE_ACTIVE, EXE_ACTIVEAI, EXE_ACTIVEIMP)
        off_anim = EXE_ANIM_PTR
        off_genstate = EXE_GENSTATE
        g2offs = None

    this = blk_alloc(0x1000)
    listb = blk_alloc(0x18)
    nodes = [blk_alloc(0xC) for _ in range(3)]
    posp = [blk_alloc(8) for _ in range(3)]
    pays = [blk_alloc(0x10) for _ in range(3)]
    vtbl = blk_alloc(0x100)
    anims = [blk_alloc(0x40) for _ in range(3)]
    avtbl = blk_alloc(0x100)
    tybuf = blk_alloc(0x40)
    ttbuf = blk_alloc(4)
    xb = blk_alloc(4)
    yb = blk_alloc(4)
    rbuf = blk_alloc(4)
    lbuf = blk_alloc(4)
    sbuf = blk_alloc(4)
    nbuf = blk_alloc(4)
    sumbuf = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x1000,
                [('x', xb, 4, 'val'),
                 ('y', yb, 4, 'val'),
                 ('type', tybuf, 0x40, 'ref'),
                 ('range', rbuf, 4, 'val'),
                 ('tt', ttbuf, 4, 'ref'),
                 ('los', lbuf, 4, 'val'),
                 ('see', sbuf, 4, 'val'),
                 ('nn', nbuf, 4, 'val'),
                 ('sum', sumbuf, 4, 'val')])
    uc = m.uc

    m.uc.mem_map(g2.AUX_LO, g2.AUX_SZ)
    game = g2.aux_alloc(g2.GAME_SZ)
    chitin = g2.aux_alloc(g2.CHITIN_SZ)
    spr = [g2.aux_alloc(OBJ_SZ) for _ in range(3)]

    # this: m_pGame + walk head
    # g2.plant_g2 returns game_pad AFTER writing chitin; area m_pGame must
    # be game + game_pad on ours (real GetObjectArray adds the live arr
    # offset), game on exe (inline +0x372C).  Compute it from the same
    # live data before planting.
    if side == 'ours':
        game_pad = g2.EXE_ARRAY_OFF - g2offs['arr']
    else:
        game_pad = 0
    game_seed = game + (game_pad if side == 'ours' else 0)
    m.set_this(off_mpgame, struct.pack('<I', game_seed))
    n = inp.get('n', 0)
    m.set_this(off_head, struct.pack('<I',
                                     nodes[0] if n > 0 else 0))

    # args
    uc.mem_write(xb, struct.pack('<i', inp.get('x', 5000)))
    uc.mem_write(yb, struct.pack('<i', inp.get('y', 0)))
    uc.mem_write(rbuf, struct.pack('<I', inp.get('range', 1000) & 0xFFFFFFFF))
    uc.mem_write(ttbuf, struct.pack('<I', 0xA55A0000))  # non-NULL
    uc.mem_write(lbuf, struct.pack('<I', inp.get('los', 0)))
    uc.mem_write(sbuf, struct.pack('<I', inp.get('see', 0)))
    uc.mem_write(nbuf, struct.pack('<I', inp.get('nnearest', 0) & 0xFFFFFFFF))
    uc.mem_write(sumbuf, struct.pack('<I', inp.get('summoned', 0)))

    # walk nodes + share script
    for i, node in enumerate(nodes):
        nxt = nodes[i + 1] if i + 1 < n else 0
        uc.mem_write(node, struct.pack('<IIi', nxt, 0, IDS[i]))

    # g2 seam (also plants chitin); timestop keys unused but required
    g2.plant_g2(m, side, addrs, game, chitin,
                {'tstop': 0, 'tcast': 0}, offs=g2offs)

    cfgs = _cfgs(inp)
    for i in range(3):
        cfg = cfgs[i]
        uc.mem_write(spr[i], struct.pack('<I', vtbl))
        uc.mem_write(spr[i] + off_active, struct.pack('<I', cfg['active']))
        uc.mem_write(spr[i] + off_activeai, struct.pack('<I', cfg['activeai']))
        uc.mem_write(spr[i] + off_activeimp,
                     struct.pack('<I', cfg['activeimp']))
        uc.mem_write(spr[i] + off_genstate,
                     struct.pack('<I', cfg['state'] & 0xFFFFFFFF))
        # exe: m_animation POINTER at +0x50F0 -> anim object with vtable
        # +0xBC; ours' embedded CGameAnimation field address is what the
        # real GetAnimation returns (GetAboveGround stub is keyed on it).
        if side == 'orig':
            uc.mem_write(spr[i] + off_anim, struct.pack('<I', anims[i]))
        uc.mem_write(posp[i], struct.pack('<ii', *cfg['pos']))
    uc.mem_write(vtbl + 0x04, struct.pack('<I', STUB_PAGE + VT_OBJT))
    uc.mem_write(vtbl + 0x10, struct.pack('<I', STUB_PAGE + VT_AI))
    uc.mem_write(vtbl + 0x1C, struct.pack('<I', STUB_PAGE + VT_POS))
    for i in range(3):
        uc.mem_write(anims[i], struct.pack('<I', avtbl))
    uc.mem_write(avtbl + 0xBC, struct.pack('<I', STUB_PAGE + VT_ABG))

    # statics
    uc.mem_write(addrs['suc_' + side], bytes([0]))
    uc.mem_write(addrs['ta_' + side], bytes([1]))

    # --- stubs
    sq = inp.get('sq', ())
    key2spr = {'s1': spr[0], 's2': spr[1], 's3': spr[2]}
    gs = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': addrs['getshare_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16, 'default': {'ret': 2},
          'arg_masks': [None, None, 0xFF, None, None]}
    if sq:
        gs['rets'] = [rc for rc, _k in sq]
        gs['rets_writes'] = [[(2, [key2spr[k]])] if k else []
                             for _rc, k in sq]
    m.add_stub(gs)
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['releaseshare_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0},
                'arg_masks': [None, None, 0xFF, None]})

    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': STUB_PAGE + VT_OBJT, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'ret_by_ecx': {spr[i]: {'ret': cfgs[i]['type']}
                               for i in range(3)},
                'default': {'ret': TYPE_SPRITE}, 'inline_ok': True})
    m.add_stub({'name': 'CGameObject::GetPos', 'kind': 'code',
                'addr': STUB_PAGE + VT_POS, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'ret_by_ecx': {spr[i]: {'ret': posp[i]}
                               for i in range(3)},
                'default': {'ret': posp[0]}, 'inline_ok': True})
    m.add_stub({'name': 'CGameObject::GetAIType', 'kind': 'code',
                'addr': STUB_PAGE + VT_AI, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'ret_by_ecx': {spr[i]: {'ret': pays[i]}
                               for i in range(3)},
                'default': {'ret': pays[0]}})
    m.add_stub({'name': 'CAIObjectType::OfType', 'kind': 'code',
                'addr': addrs['oftype_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'ret_by_ecx': {pays[i]: {'ret': cfgs[i]['ai_ok']}
                               for i in range(3)},
                'default': {'ret': 1}})
    m.add_stub({'name': 'CGameSprite::IsVisibleToCaller', 'kind': 'code',
                'addr': addrs['vis_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'ret_by_ecx': {spr[i]: {'ret': cfgs[i]['vis']}
                               for i in range(3)},
                'default': {'ret': 1}})
    cls = {'name': 'CGameArea::CheckLOS', 'kind': 'code',
           'addr': addrs['checklos_' + side], 'conv': 'thiscall',
           'nargs': 4, 'pop': 16, 'default': {'ret': 1}}
    if inp.get('los_rets') is not None:
        cls['rets'] = list(inp['los_rets'])
    m.add_stub(cls)

    # GetAboveGround: exe at the per-animation vtable +0xBC (this=anim
    # object), ours at its real body entry (this=embedded field addr);
    # one name, answers keyed on each side's actual ECX.
    if side == 'orig':
        abg = {'name': 'CGameAnimation::GetAboveGround', 'kind': 'code',
               'addr': STUB_PAGE + VT_ABG, 'conv': 'thiscall',
               'nargs': 0, 'pop': 0, 'arg_masks': [0],
               'ret_by_ecx': {anims[i]: {'ret': cfgs[i]['ag']}
                              for i in range(3)},
               'default': {'ret': 1}}
    else:
        abg = {'name': 'CGameAnimation::GetAboveGround', 'kind': 'code',
               'addr': addrs['abg_ours'], 'conv': 'thiscall',
               'nargs': 0, 'pop': 0, 'arg_masks': [0],
               'ret_by_ecx': {spr[i] + off_anim: {'ret': cfgs[i]['ag']}
                              for i in range(3)},
               'default': {'ret': 1}}
    m.add_stub(abg)
    if side == 'ours':
        m.add_stub({'name': 'memmove', 'kind': 'iat',
                    'addr': addrs['memmove_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
    return m


SETS = {
    'neg-x': dict(x=-1, y=0, n=0),
    'neg-y': dict(x=0, y=-1, n=0),
    'empty-list': dict(n=0),
    'share-fail-skip': dict(n=1, sq=((2, None),)),
    'single-hit': dict(n=1, sq=((0, 's1'),)),
    'share-miss-then-hit': dict(n=2, sq=((2, None), (0, 's2'))),
    'above-skip-then-hit': dict(
        n=2, objs=[dict(pos=(5000, -1500)), dict(pos=(5100, 0))],
        sq=((0, 's1'), (0, 's2'))),
    'below-break': dict(
        n=2, objs=[dict(pos=(5000, 1500)), dict(pos=(5100, 0))],
        sq=((0, 's1'),)),
    'exact-upper-boundary': dict(
        n=1, objs=[dict(pos=(5000, -750))], sq=((0, 's1'),)),
    'exact-lower-boundary': dict(
        n=1, objs=[dict(pos=(5000, 750))], sq=((0, 's1'),)),
    'too-far': dict(
        n=1, objs=[dict(pos=(7000, 0))], sq=((0, 's1'),)),
    'inactive': dict(n=1, objs=[dict(active=0)], sq=((0, 's1'),)),
    'inactive-ai': dict(n=1, objs=[dict(activeai=0)], sq=((0, 's1'),)),
    'inactive-imprisonment': dict(
        n=1, objs=[dict(activeimp=0)], sq=((0, 's1'),)),
    'aboveground-false': dict(n=1, objs=[dict(ag=0)],
                              sq=((0, 's1'),)),
    'invisible': dict(n=1, objs=[dict(vis=0)], see=1,
                      sq=((0, 's1'),)),
    'visible-see': dict(n=1, see=1, sq=((0, 's1'),)),
    'non-sprite': dict(n=1, objs=[dict(type=0x34)], sq=((0, 's1'),)),
    'oftype-fail': dict(n=1, objs=[dict(ai_ok=0)], sq=((0, 's1'),)),
    'summoned-fail': dict(n=1, objs=[dict(state=0)], summoned=1,
                          sq=((0, 's1'),)),
    'summoned-pass': dict(n=1, objs=[dict(state=0x10000000)],
                          summoned=1, sq=((0, 's1'),)),
    'summoned-nonsprite-fail': dict(
        n=1, objs=[dict(type=0x34, state=0)], summoned=1,
        sq=((0, 's1'),)),
    'nearest1-two-unsorted': dict(
        n=2, objs=[dict(pos=(5200, 0)), dict(pos=(5050, 0))],
        nnearest=1, sq=((0, 's1'), (0, 's2'))),
    # Second object FARTHER than the first: insert lands on the sentinel
    # slot i == nNearest (size-0 memmove, ids[nn] filled), so the tail does
    # NOT decrement and the (nNearest + 1)-th (farther) object is returned.
    'nearest1-farther-second': dict(
        n=2, objs=[dict(pos=(5100, 0)), dict(pos=(5300, 0))],
        nnearest=1, sq=((0, 's1'), (0, 's2'))),
    'nearest1-one-found': dict(n=1, nnearest=1, sq=((0, 's1'),)),
    'nearest2-three-unsorted': dict(
        n=3, objs=[dict(pos=(5300, 0)), dict(pos=(5100, 0)),
                   dict(pos=(5200, 0))],
        nnearest=2, sq=((0, 's1'), (0, 's2'), (0, 's3'))),
    'nearest4-three-found-fallback': dict(
        n=3, objs=[dict(pos=(5300, 0)), dict(pos=(5100, 0)),
                   dict(pos=(5200, 0))],
        nnearest=4, sq=((0, 's1'), (0, 's2'), (0, 's3'))),
    'nearest-highbits-zero': dict(n=1, nnearest=0x100,
                                  sq=((0, 's1'),)),
    'los-pass': dict(n=1, los=1, los_rets=(1,), sq=((0, 's1'),)),
    'los-fail-then-hit': dict(
        n=2, los=1, los_rets=(0, 1),
        sq=((0, 's1'), (0, 's2'))),
    'los-fail-twice-nnearest1': dict(
        n=1, los=1, nnearest=1, los_rets=(0, 0),
        sq=((0, 's1'),)),
    'mixed-invisible-and-nearest1': dict(
        n=3, objs=[dict(vis=0), dict(pos=(5300, 0)),
                   dict(pos=(5400, 0))],
        nnearest=1, sq=((0, 's1'), (0, 's2'), (0, 's3'))),
    'range-zero-same-point': dict(
        n=1, objs=[dict(pos=(5000, 0))], range=0, sq=((0, 's1'),)),
}
