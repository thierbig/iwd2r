"""0x530C90 CProjectile84E030::Fire(this, pArea, source, target, CPoint
targetPos, nHeight, nType) -- the multi-projectile barrage Fire
(evidence docs/evidence/530C90.md; ret 0x1C).

Target GetShare loop (retry while SHARED=4 / DENIED=5; non-SUCCESS ->
return without deleting), pObj->GetPos() vcall, ReleaseShare(target);
source GetShare loop (same retry; non-SUCCESS -> return), m_pos =
source GetPos(), ReleaseShare(source); dx = ptTarget.x - m_pos.x,
dy = ptTarget.y*4/3 - m_pos.y*4/3; dist = (LONG)(sqrt(dx*dx+dy*dy)+0.5);
vx/vy = ((dx<<10)*m_speed)/dist / ((dy<<10)*m_speed)/dist or 1/1 at
dist 0; nVelocity = (LONG)sqrt(vx*vx+vy*vy).  Then the projectile list
walk (m_projectiles head) two at a time: for each child, copy every
effect of this->m_effectList (vtable slot +4 Copy, set copy+0x9C =
WORD child m_projectileType, AddTail into the child's m_effectList),
child m_speed += rand()%20 - 10, copy m_nSpellLevel and m_sourceRes
(CResRef op= real), child virtual Fire(pArea, source, target,
targetPos, 0, nType).  Pairs get drift (k*vy, -k*vx) and
(-k*vy, k*vx), WORD decay = (BYTE k * nVelocity)/40 and track flag =
drift nonzero; an odd leftover child gets zero drift, decay =
this->m_speed (WORD) and track 0.  Tail: m_projectiles.RemoveAll()
and delete this (vtable slot 0 with flag 1).

Fixture: all fake objects (sprites, effect/copy objects, list nodes,
CPoint blocks) live in the fixed blk area at identical addresses both
sides, so call-argument receivers (GetPos this, Copy this/ret, AddTail
copy pointer, GetShare array this via per-side chitin/game alignment)
compare directly; the child projectiles live in the STACK scratch
area so their writes are dropped as stack traffic and their per-side
field offsets cannot pollute the write log.  Their field values are
probed at the function's ret 0x1C into this+PROBE_OFF via _rec_write
(per-child speed/projectileType/spellLevel/sourceRes/driftX/driftY/
driftDecay/track; per-copy m_projectileType) and therefore compare in
final state through the field map.  CGameObjectArray::GetShare is a
scripted rets/rets_writes stream (first SUCCESS writes the target
sprite, second writes the source sprite); ReleaseShare is a plain
compared stub; rand is scripted per set; GEffect::Copy returns
distinct preallocated copy blocks per call; CProjectile::Fire and the
deleting dtor are fake-vtable stubs; CPtrList::AddTail is a compared
stub; ours' inline m_projectiles.RemoveAll() walks the planted node
chain and calls operator delete, stubbed inline_ok on ours only (exe
RemoveAll 0x7FB278 only zeros the list fields with blocks null).
"""

import struct
from pathlib import Path

STUB_PAGE = 0x61000000
COPYSTUB = STUB_PAGE + 0x200
POSSTUB = STUB_PAGE + 0x210
FIRESTUB = STUB_PAGE + 0x220
DELSTUB = STUB_PAGE + 0x230

STACK_LO = 0x10000000
CHILD = STACK_LO + 0x1000
CHILD_STRIDE = 0x300
MAX_CHILDREN = 4
MAX_EFFECTS = 2
MAX_COPIES = 8

PROBE_OFF = 0x370
THIS_SIZE = 0x400

ARG_NAMES = ('pArea', 'source', 'target', 'tpx', 'tpy', 'nHeight', 'nType')

CASE = {
    'name': 'CProjectile84E030::Fire',
    'short': '84E030::Fire',
    'exe': 0x530C90,
    'ours': '?Fire@CProjectile84E030@@UAEXPAVCGameArea@@HHVCPoint@@HF@Z',
    'convention': 'thiscall',
    'this_class': 'CProjectile84E030',
    'this_size': THIS_SIZE,
    'members': ('m_pos', 'm_speed', 'm_effectList', 'm_nSpellLevel',
                'm_sourceRes', 'm_projectiles'),
    'field_mapped': True,
    'vptr_norm': False,
    'extra': {
        'gchitin_orig': 0x8CF6DC,
        'gchitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'gs_orig': 0x599A50,
        'gs_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAV'
                           'CGameObject@@I@Z'),
        'rs_orig': 0x599E70,
        'rs_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'rand_orig': 0x7E8160,
        'rand_ours': ('map', '?iwd2r_rand@@YAHXZ'),
        'at_orig': 0x7FBE4E,
        'at_ours': ('map', '?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z'),
        'del1_ours': ('map', '??3@YAXPAXI@Z'),
        'del2_ours': ('map', '??3@YAXPAX@Z'),
    },
    'returns': 'void',
}

EXE_ARR = 0x372C
EXE_POG = 0x1C54


def _base(v):
    return v[0] if isinstance(v, tuple) else v


def _ret_sites(m, entry, retbytes):
    code = bytes(m.uc.mem_read(entry, 0x1000))
    sites = []
    for i in range(len(code) - 3):
        if code[i:i + 3] == retbytes:
            sites.append(entry + i)
    return sites


def build(side, inp, pe, addrs, ctx):
    from unicorn import UC_HOOK_CODE
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    argblk = {n: blk_alloc(4) for n in ARG_NAMES}
    # fixed-order fixture allocations at identical addresses both sides
    area = blk_alloc(0x40)
    vt_spr = blk_alloc(0x40)
    vt_this = blk_alloc(0x40)
    vt_eff = blk_alloc(0x40)
    vt_child = blk_alloc(0x80)
    tgt = blk_alloc(0x40)
    src = blk_alloc(0x40)
    cpt_t = blk_alloc(8)
    cpt_s = blk_alloc(8)
    eff = [blk_alloc(0x40) for _ in range(MAX_EFFECTS)]
    copies = [blk_alloc(0x100) for _ in range(MAX_COPIES)]
    nodes_e = [blk_alloc(0x20) for _ in range(MAX_EFFECTS)]
    nodes_p = [blk_alloc(0x20) for _ in range(MAX_CHILDREN)]

    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [(n, argblk[n], 4, 'val') for n in ARG_NAMES])
    m.set_arg('pArea', 0, struct.pack('<I', area))
    m.set_arg('source', 0, struct.pack('<i', inp.get('source', 0x1111)))
    m.set_arg('target', 0, struct.pack('<i', inp.get('target', 0x2222)))
    m.set_arg('tpx', 0, struct.pack('<i', inp['tpos'][0]))
    m.set_arg('tpy', 0, struct.pack('<i', inp['tpos'][1]))
    m.set_arg('nHeight', 0, struct.pack('<i', inp.get('nheight', 33)))
    m.set_arg('nType', 0, struct.pack('<I', inp.get('ntype', 7) & 0xFFFF))

    off = ctx['off'][side]
    if side == 'orig':
        arr, pog = EXE_ARR, EXE_POG
        gchitin = addrs['gchitin_orig']
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        arr = layout.our_offsets(pdb, 'CInfGame')['m_cObjectArray'][0]
        pog = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        gchitin = addrs['gchitin_ours']
    if ctx.get('field_map'):
        fm = ctx['field_map']
        assert not any(PROBE_OFF <= k < PROBE_OFF + 0x80 for k in fm), \
            'probe range overlaps field_map'

    def O(name):
        return _base(off[name])

    # chitin -> game -> array alignment (same array A_OBJ both sides)
    A_OBJ = BLK_LO + 0x8000
    game = A_OBJ - arr
    chitin = game - pog
    assert BLK_LO <= chitin < A_OBJ, hex(chitin)
    m.uc.mem_write(gchitin, struct.pack('<I', chitin))
    m.uc.mem_write(chitin + pog, struct.pack('<I', game))

    n_eff = inp.get('neffects', 0)
    n_child = inp.get('nchildren', 0)
    assert 0 <= n_eff <= MAX_EFFECTS and 0 <= n_child <= MAX_CHILDREN

    # parent fields
    m.set_this(O('m_speed'), struct.pack('<H', inp.get('speed', 100) & 0xFFFF))
    m.set_this(O('m_nSpellLevel'), struct.pack('<I', inp.get('spell', 0x55667788)))
    m.set_this(O('m_sourceRes'), inp.get('srcres', b'ABCDEFGH')[:8].ljust(8, b'\0'))
    # effect list chain (parent m_effectList head/tail/count)
    me = O('m_effectList')
    for i in range(n_eff):
        nxt = nodes_e[i + 1] if i + 1 < n_eff else 0
        m.uc.mem_write(nodes_e[i], struct.pack('<III', nxt, 0, eff[i]))
        m.uc.mem_write(eff[i], struct.pack('<I', vt_eff))
    m.set_this(me + 4, struct.pack('<I', nodes_e[0] if n_eff else 0))
    m.set_this(me + 8, struct.pack('<I', nodes_e[n_eff - 1] if n_eff else 0))
    m.set_this(me + 12, struct.pack('<I', n_eff))
    # projectile list chain
    mp = O('m_projectiles')
    for i in range(n_child):
        nxt = nodes_p[i + 1] if i + 1 < n_child else 0
        caddr = CHILD + i * CHILD_STRIDE
        m.uc.mem_write(nodes_p[i], struct.pack('<III', nxt, 0, caddr))
        m.uc.mem_write(caddr, struct.pack('<I', vt_child))
        ptypes = inp.get('ptypes', [0x1234 + i for i in range(MAX_CHILDREN)])
        speeds = inp.get('cspeeds', [20 + i for i in range(MAX_CHILDREN)])
        m.uc.mem_write(caddr + O('m_projectileType'),
                       struct.pack('<H', ptypes[i] & 0xFFFF))
        m.uc.mem_write(caddr + O('m_speed'),
                       struct.pack('<H', speeds[i] & 0xFFFF))
        m.uc.mem_write(caddr + O('m_nSpellLevel'),
                       struct.pack('<I', 0xDEAD0000 + i))
        m.uc.mem_write(caddr + O('m_sourceRes'), b'\xEE' * 8)
        m.uc.mem_write(caddr + O('m_driftX'), struct.pack('<I', 0x11111111))
        m.uc.mem_write(caddr + O('m_driftY'), struct.pack('<I', 0x22222222))
        m.uc.mem_write(caddr + O('m_driftDecay'), struct.pack('<H', 0xBEEF))
        m.uc.mem_write(caddr + O('m_bTrackTargetHeight'),
                       struct.pack('<I', 0x33333333))
    m.set_this(mp + 4, struct.pack('<I', nodes_p[0] if n_child else 0))
    m.set_this(mp + 8,
               struct.pack('<I', nodes_p[n_child - 1] if n_child else 0))
    m.set_this(mp + 12, struct.pack('<I', n_child))

    # sprites / vtables / CPoints
    m.uc.mem_write(tgt, struct.pack('<I', vt_spr))
    m.uc.mem_write(src, struct.pack('<I', vt_spr))
    m.uc.mem_write(vt_spr + 0x1C, struct.pack('<I', POSSTUB))
    m.uc.mem_write(cpt_t, struct.pack('<ii', *inp['tgt_pos']))
    m.uc.mem_write(cpt_s, struct.pack('<ii', *inp['src_pos']))
    m.uc.mem_write(vt_this, struct.pack('<I', DELSTUB) + b'\0' * 0x3C)
    m.uc.mem_write(this, struct.pack('<I', vt_this))
    m.uc.mem_write(vt_eff + 4, struct.pack('<I', COPYSTUB))
    m.uc.mem_write(vt_child + 0x6C, struct.pack('<I', FIRESTUB))

    # GetShare scripted stream
    gs_rets, gs_writes = [], []
    succ = 0
    for rc in inp['gs']:
        w = []
        if rc == 0:
            obj = tgt if succ == 0 else src
            if succ < 2:
                w = [(2, [obj])]
            succ += 1
        gs_rets.append(rc)
        gs_writes.append(w)
    m.add_stub({'name': 'CGameObjectArray::GetShare', 'kind': 'code',
                'addr': addrs['gs_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, 0xFF, 0, None],
                'rets': gs_rets, 'rets_writes': gs_writes})
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['rs_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, 0xFF, None],
                'default': {'ret': 0}})
    rands = list(inp.get('rands', [0] * n_child))
    m.add_stub({'name': 'iwd2r_rand', 'kind': 'code',
                'addr': addrs['rand_' + side], 'conv': 'cdecl',
                'nargs': 0, 'pop': 0,
                'rets': rands if rands else [0],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CGameObject::GetPos', 'kind': 'code',
                'addr': POSSTUB, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'ret_by_ecx': {tgt: {'ret': cpt_t},
                               src: {'ret': cpt_s}}})
    m.add_stub({'name': 'CGameEffect::Copy', 'kind': 'code',
                'addr': COPYSTUB, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'rets': copies[:n_eff * n_child] if n_eff * n_child else [0],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CPtrList::AddTail', 'kind': 'code',
                'addr': addrs['at_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    m.add_stub({'name': 'CProjectile::Fire', 'kind': 'code',
                'addr': FIRESTUB, 'conv': 'thiscall', 'nargs': 7,
                'pop': 0x1C,
                'arg_masks': [None, None, None, None, None, None, None,
                              0xFFFF],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CProjectile84E030::~CProjectile84E030 (deleting)',
                'kind': 'code', 'addr': DELSTUB, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    if side == 'ours':
        for key in ('del1_ours', 'del2_ours'):
            m.add_stub({'name': 'operator delete', 'kind': 'code',
                        'addr': addrs[key], 'conv': 'cdecl', 'nargs': 2,
                        'pop': 0, 'action': 'plain', 'ret': 0,
                        'inline_ok': True})

    # final-state probe at the function's ret 0x1c: child projectile fields
    # and copy m_projectileType into this+PROBE_OFF
    sites = _ret_sites(m, addrs[side], b'\xc2\x1c\x00')
    assert sites, 'no ret 0x1c found'

    def probe(uc, addr, sz, _ud):
        k = 0
        def rec(val):
            nonlocal k
            m._rec_write(this + PROBE_OFF + 4 * k, 4, val & 0xFFFFFFFF)
            k += 1
        for i in range(n_child):
            c = CHILD + i * CHILD_STRIDE
            rd = lambda o, n: int.from_bytes(
                bytes(uc.mem_read(c + o, n)), 'little')
            rec(rd(O('m_speed'), 2))
            rec(rd(O('m_projectileType'), 2))
            rec(rd(O('m_nSpellLevel'), 4))
            rec(rd(O('m_sourceRes'), 4))
            rec(rd(O('m_sourceRes') + 4, 4))
            rec(rd(O('m_driftX'), 4))
            rec(rd(O('m_driftY'), 4))
            rec(rd(O('m_driftDecay'), 2))
            rec(rd(O('m_bTrackTargetHeight'), 4))
        for j in range(n_eff * n_child):
            rec(int.from_bytes(bytes(uc.mem_read(copies[j] + 0x9C, 4)),
                               'little'))
    for a in sites:
        m.uc.hook_add(UC_HOOK_CODE, probe, begin=a, end=a)
    return m


SETS = {
    # target/source success, zero children: straight to RemoveAll + delete
    's01-no-children': dict(neffects=0, nchildren=0, gs=[0, 0],
                            tpos=(35, 77), tgt_pos=(3, 3), src_pos=(0, 0)),
    # one child (odd leftover: zero drift, decay=parent speed), no effects
    's02-single-child': dict(neffects=0, nchildren=1, gs=[0, 0],
                             tpos=(35, 77), tgt_pos=(3, 3), src_pos=(0, 0), rands=[7]),
    # two children pair, one effect copied to both: k=1 drift, decays
    's03-pair-effect': dict(neffects=1, nchildren=2, gs=[0, 0],
                            tpos=(35, 77), tgt_pos=(3, 3), src_pos=(0, 0),
                            rands=[0, 19], ptypes=[0x1234, 0x8001]),
    # three children: pair + leftover; two effects x copies
    's04-pair-plus-odd': dict(neffects=2, nchildren=3, gs=[0, 0],
                              tpos=(35, 77), tgt_pos=(3, 3), src_pos=(0, 0),
                              rands=[5, 14, 10],
                              ptypes=[0x8001, 0xFFFF, 0x0000]),
    # four children: two pairs (k=1 and k=2), negative speed/odd coords
    # (speed -30 keeps vx^2+vy^2 = 943718400 < INT_MAX; signed overflow
    # into FSQRT's negative domain is the CRT-error undrivable arm)
    's05-two-pairs': dict(neffects=1, nchildren=4, gs=[0, 0],
                          tpos=(35, 77), tgt_pos=(-3, -3), src_pos=(0, 0),
                          speed=-30, rands=[-7, 3, 11, 19],
                          cspeeds=[0x8000, 0xFFFF, 0, 1]),
    # dist==0 (target == source): vx=vy=1, length=1
    's06-dist0': dict(neffects=1, nchildren=2, gs=[0, 0],
                      tpos=(35, 77), tgt_pos=(10, 6), src_pos=(10, 6),
                      rands=[1, 2]),
    # nonzero source position, 5-12-13 triangle, speed 0 -> zero drifts
    's07-speed0': dict(neffects=0, nchildren=2, gs=[0, 0],
                       tpos=(35, 77), tgt_pos=(5, 9), src_pos=(0, 0),
                       speed=0, rands=[0, 0]),
    # retry loops: SHARED/DENIED target then success; SHARED source then success
    's08-share-retry': dict(neffects=0, nchildren=2,
                            gs=[4, 5, 0, 5, 0], tpos=(35, 77),
                            tgt_pos=(3, 3), src_pos=(0, 0), rands=[3, 4]),
    # target fail immediately (rc 2): early return, no release/delete
    's09-target-fail': dict(neffects=1, nchildren=2, gs=[2],
                            tpos=(35, 77), tgt_pos=(3, 3), src_pos=(0, 0)),
    # target retries then fail (rc 3): early return
    's10-target-retry-fail': dict(neffects=1, nchildren=2,
                                  gs=[4, 5, 3], tpos=(35, 77),
                                  tgt_pos=(3, 3), src_pos=(0, 0)),
    # source fail after target success: early return after target release
    's11-source-fail': dict(neffects=1, nchildren=2, gs=[0, 1],
                            tpos=(35, 77), tgt_pos=(3, 3), src_pos=(0, 0)),
}
