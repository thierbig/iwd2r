"""0x57B210 IcewindCProjectileScorcher::AIUpdate(this) -- one tick of the
Scorcher wave (imported from Deoroot/iwd2-re; ours src/CProjectile.cpp).

Exe 0x57B210 (thiscall): ++m_tickCount (+0x2C6); time stop (game +0x4B40,
caster +0x4B44) for another caster returns.  Life span (+0x2AE) 0:
RemoveFromArea (slot 0x48), Delete(m_id) (0x59A530), SUCCESS -> slot-0
delete this.  Else --life span, cell FrameAdvance (cell slot 0).
m_targetId (+0x76) -1 -> m_deltaZ (+0x2B0) = 0; else GetShare miss ->
RemoveSelf (slot 0x74); area (+0xEA) != obj+0x12 -> RemoveSelf +
ReleaseShare; else m_targetPos (+0xC8) = *GetPos(), m_deltaZ = obj+0xE -
m_posZ, ReleaseShare.  GetDeny(m_sourceId) loops on SHARED, other
failures return; sprite (0x31) -> CGameSprite::GetDirection 0x706D50 +
SetDirection 0x706C80, else CProjectile::GetDirection 0x52A480; the
direction to +0x1DC; SetSequenceDirection(NULL) 0x579860; ReleaseDeny;
GetSourcePosition(m_sourceId, &m_pos, 1) 0x52A640.  tick % m_clearPeriod
== 1 clears the struck set (inlined); tick % m_strikePeriod == 1: a
strike target absent from the set is struck (slot 0x8C) and inserted
(_Insert 0x55C510), then GatherTargets (slot 0x88).  Exact position, distance
(CUtil_Hypotenuse + 0.5, __ftol), segments and steps; SetCoordinates.

Fixture: chitin -> game seam and dual-planted target object as c578ab0
(game/chitin/object are aux blobs, per-side offsets from the PDB).  The
struck std::set (exe VC6 at +0x2B6, NIL global 0x8E28C8; ours MSVC at the
same offset) is planted with the SAME content in each side's own layout
and everything runs REAL: the finds, the insert of a NEW id (exe: the
out-of-line _Insert 0x55C510, called at 0x57B5C3 / 0x57B602 / 0x57B638;
ours: the MSVC insert) and the clear (exe: inlined erase 0x57B47A-0x57B4FA;
ours: _Erase_tree).  operator new / delete are stubbed with a node arena
common to both sides (0x14-byte slots, the same slot numbers).  The set is
compared BY CONTENT at return (in-order walk, size) and the node new /
delete order by slot; the raw stores into the set member and the node
arena are dropped from the write lists (tree representation only: VC6
and MSVC balance differently).  Not driven: a zero m_speed (0x57B724) or
a segment count wrapping to 0 (0x57B73F) -- the exe faults there, ours
guards both (NOTE), so no set drives them.  returns 'void'.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'IcewindCProjectileScorcher::AIUpdate',
    'short': 'Scorcher::AIUpdate',
    'exe': 0x57B210,
    'ours': ('map', '?AIUpdate@IcewindCProjectileScorcher@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'IcewindCProjectileScorcher',
    'this_size': 0x2D6,
    'members': ('m_pos', 'm_posZ', 'm_id', 'm_speed', 'm_sourceId',
                'm_targetId', 'm_posExactX', 'm_posExactY', 'm_deltaX',
                'm_deltaY', 'm_targetPos', 'm_pArea', 'm_sound',
                'm_animation', 'm_nDirection', 'm_lifeSpan', 'm_nSegments',
                'm_deltaZ', 'm_struckTargets', 'm_tickCount',
                'm_strikePeriod', 'm_clearPeriod', 'm_strikeTarget'),
    'field_mapped': True,
    'vptr_norm': True,
    'extra': {
        'del_orig': 0x59A530,
        'del_ours': ('map', '?Delete@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'share_orig': 0x599A50,
        'share_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'release_orig': 0x599E70,
        'release_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'deny_orig': 0x599C70,
        'deny_ours': ('map', '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'releasedeny_orig': 0x59A010,
        'releasedeny_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'sgd_orig': 0x706D50,
        'sgd_ours': ('map', '?GetDirection@CGameSprite@@QAEFABVCPoint@@@Z'),
        'ssd_orig': 0x706C80,
        'ssd_ours': ('map', '?SetDirection@CGameSprite@@QAEXF@Z'),
        'pgd_orig': 0x52A480,
        'pgd_ours': ('map', '?GetDirection@CProjectile@@QAEFVCPoint@@@Z'),
        'seq_orig': 0x579860,
        'seq_ours': ('map', '?SetSequenceDirection@CProjectileSingleTarget@@QAEXPAVCVidCell@@@Z'),
        'gsp_orig': 0x52A640,
        'gsp_ours': ('map', '?GetSourcePosition@CProjectile@@SAXHAAVCPoint@@E@Z'),
        'setcoords_orig': 0x7AA5E0,
        'setcoords_ours': ('map', '?SetCoordinates@CSound@@QAEXHHH@Z'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'new_orig': 0x7FC95B,
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'delete_orig': 0x7FC984,
        'delete_ours': ('map', '??3@YAXPAXI@Z'),
    },
    'returns': 'void',
}

EXE_NIL = 0x8E28C8
EXE_G_GAME_MEMBER = 0x1C54
EXE_ARRAY_OFF = 0x372C
EXE_TIMESTOP = 0x4B40
EXE_TIMESTOP_CASTER = 0x4B44
EXE_POBJ_AREA = 0x12
EXE_POBJ_POSZ = 0xE

V_DTOR, V_RFA, V_RSELF, V_GATHER, V_STRIKE = 0x100, 0x110, 0x120, 0x130, 0x140
V_FRAMEADV, V_GETOBJTYPE, V_GETPOS = 0x150, 0x160, 0x170

AUX_LO, AUX_SZ = 0x13000000, 0x20000
AUX_PTR = [AUX_LO]
GAME_SZ = 0x4B60
CHITIN_SZ = 0x1C60
POBJ_SZ = 0x400


def aux_alloc(size):
    size = (size + 0xF) & ~0xF
    assert AUX_PTR[0] + size <= AUX_LO + AUX_SZ, hex(AUX_PTR[0])
    out = AUX_PTR[0]
    AUX_PTR[0] += size
    return out


# Node arena (inside the aux map): slot N is the same address on both sides,
# so the planted nodes AND the blocks operator new hands out during the run
# can be named by slot.  Slot 0 = the nil node, slot 1 = the head node.
NODE_LO, NODE_SZ, NODE_STEP = AUX_LO + 0x1C000, 0x1000, 0x40


def node_new(m, st):
    """One zeroed node block from the arena (st['next'] = next free slot),
    counted live in st."""
    assert (st['next'] + 1) * NODE_STEP <= NODE_SZ, 'node arena full'
    at = NODE_LO + NODE_STEP * st['next']
    st['next'] += 1
    m.uc.mem_write(at, bytes(NODE_STEP))
    st['live'].add(at)
    return at


def node_idx(a):
    return (a - NODE_LO) // NODE_STEP


def _shape(m, st, ids, nil):
    """Head node and nodes for the ids.  Chain form (values in rising order):
    the next id is this one's right child, or with 'L' its parent; an id is a
    value (black node), (value, 'r') for a red one, or (value, 'r' | 'b', 'L').
    Tree form: (value, parent value | None, 'L' | 'R', 'r' | 'b') for every
    node.  Colour 0 red, 1 black on both sides; the tree must be a valid
    red-black tree (black root, no red parent above a red child)."""
    head = node_new(m, st)
    nodes = [node_new(m, st) for _ in ids]
    n = len(nodes)
    left, right, parent = [nil] * n, [nil] * n, [head] * n
    if n and isinstance(ids[0], tuple) and len(ids[0]) == 4:
        vals = [e[0] for e in ids]
        for i, (v, pv, sd, c) in enumerate(ids):
            if pv is not None:
                j = vals.index(pv)
                parent[i] = nodes[j]
                if sd == 'L':
                    left[j] = nodes[i]
                else:
                    right[j] = nodes[i]
        col = [0 if e[3] == 'r' else 1 for e in ids]
    else:
        ent = [(v, 1, 'R') if isinstance(v, int) else
               (v[0], 0 if v[1] == 'r' else 1, v[2] if len(v) > 2 else 'R') for v in ids]
        for i in range(n - 1):
            if ent[i + 1][2] == 'L':         # the next node is this one's parent
                parent[i], left[i + 1] = nodes[i + 1], nodes[i]
            else:                            # the next node is this one's right child
                right[i], parent[i + 1] = nodes[i + 1], nodes[i]
        col = [e[1] for e in ent]
    return head, nodes, left, right, parent, col


def _plant_vc6(m, st, setaddr, ids):
    """VC6 set {head @+4, multi @+8, size @+0xC}; node {left, parent, right,
    value @+0xC, colour @+0x10 (0 red, 1 black)}; nil = the node the global
    0x8E28C8 points at (black)."""
    p = struct.pack
    nil = node_new(m, st)
    m.uc.mem_write(nil, p('<IIIII', nil, nil, nil, 0, 1))
    m.uc.mem_write(EXE_NIL, p('<I', nil))
    head, nodes, left, right, parent, col = _shape(m, st, ids, nil)
    for v, n, l, r, pt, c in zip(ids, nodes, left, right, parent, col):
        m.uc.mem_write(n, p('<IIIII', l, pt, r, v[0] if isinstance(v, tuple) else v, c))
    root = next((n for n, pt in zip(nodes, parent) if pt == head), nil)
    m.uc.mem_write(head, p('<III', nodes[0] if nodes else head, root,
                           nodes[-1] if nodes else head))
    m.uc.mem_write(setaddr + 4, p('<IiI', head, 0, len(ids)))


def _plant_msvc(m, st, setaddr, ids):
    """MSVC set {head @+0, size @+4}; node {left, parent, right, colour @+0xC
    (0 red, 1 black), isnil byte @+0xD, value @+0x10}; nil = the head node."""
    p = struct.pack
    node_new(m, st)                 # the exe's nil slot: keeps the slots equal
    head, nodes, left, right, parent, col = _shape(m, st, ids, NODE_LO + NODE_STEP)
    assert head == NODE_LO + NODE_STEP
    for v, n, l, r, pt, c in zip(ids, nodes, left, right, parent, col):
        m.uc.mem_write(n, p('<IIIBBxxI', l, pt, r, c, 0, v[0] if isinstance(v, tuple) else v))
    root = next((n for n, pt in zip(nodes, parent) if pt == head), head)
    m.uc.mem_write(head, p('<IIIBB', nodes[0] if nodes else head, root,
                           nodes[-1] if nodes else head, 1, 1))
    m.uc.mem_write(setaddr, p('<II', head, len(ids)))


def _struck_lane(m, side, setaddr, st):
    """At return: the struck set is read back BY CONTENT -- in order, not
    sorted, so a broken tree shows -- and the node blocks operator new handed
    out / operator delete took back are listed by slot.  The raw stores into
    the set member and into the node arena are dropped from the write stream
    first (tree representation only, VC6 against MSVC nodes; the contract of
    the string lane).  Nothing else is dropped."""
    def u32(a):
        return struct.unpack('<I', m.uc.mem_read(a, 4))[0]

    def struck():
        if side == 'orig':
            head, size, nil = u32(setaddr + 4), u32(setaddr + 0xC), u32(EXE_NIL)

            def stop(n):
                return n == nil

            def val(n):
                return u32(n + 0xC)
            span = 16
        else:
            head, size = u32(setaddr), u32(setaddr + 4)

            def stop(n):
                return m.uc.mem_read(n + 0xD, 1)[0] != 0

            def val(n):
                return u32(n + 0x10)
            span = 8
        out, chain, n = [], [], u32(head + 4)
        while not stop(n) or chain:
            while not stop(n):
                assert n not in chain and len(chain) < 64, 'struck tree is no tree'
                chain.append(n)
                n = u32(n)
            n = chain.pop()
            out.append(val(n))
            n = u32(n + 8)
        lo = setaddr - m.this_addr
        m.writes[:] = [w for w in m.writes if not (
            (w[0] == 'this' and lo <= w[1] < lo + span)
            or (w[0] == 'other' and NODE_LO <= w[1] < NODE_LO + NODE_SZ))]
        return ['struck', [size] + out]

    def nodes():
        return ['nodes', [st['new'], st['del'],
                          sorted(node_idx(a) for a in st['live'])]]
    m.at_end.append(struck)
    m.at_end.append(nodes)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    AUX_PTR[0] = AUX_LO
    p = struct.pack
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    m.uc.mem_map(AUX_LO, AUX_SZ)
    off = ctx['off'][side]

    vt = blk_alloc(0x100)
    area = blk_alloc(0x20)
    parea = blk_alloc(0x20)
    cell = blk_alloc(0x10)
    cellvt = blk_alloc(0x10)
    objvt = blk_alloc(0x40)
    cpt = blk_alloc(8)
    game = aux_alloc(GAME_SZ)
    chitin = aux_alloc(CHITIN_SZ)
    pobj = aux_alloc(POBJ_SZ)
    src = aux_alloc(POBJ_SZ)

    for slot, v in ((0, V_DTOR), (0x48, V_RFA), (0x74, V_RSELF),
                    (0x88, V_GATHER), (0x8C, V_STRIKE)):
        m.uc.mem_write(vt + slot, p('<I', STUB_PAGE + v))
    m.uc.mem_write(this, p('<I', vt))
    m.uc.mem_write(cellvt, p('<I', STUB_PAGE + V_FRAMEADV))
    m.uc.mem_write(cell, p('<I', cellvt))

    m.set_this(off['m_pos'], p('<ii', 100, 200))
    m.set_this(off['m_posZ'], p('<i', 5))
    m.set_this(off['m_id'], p('<i', 0x1000))
    m.set_this(off['m_speed'], p('<h', inp.get('speed', 30)))
    m.set_this(off['m_sourceId'], p('<i', 0x1001))
    m.set_this(off['m_targetId'], p('<i', inp.get('target', 0x2002)))
    m.set_this(off['m_targetPos'], p('<ii', 400, 500))
    m.set_this(off['m_pArea'], p('<I', area))
    m.set_this(off['m_animation'], p('<I', cell))
    m.set_this(off['m_nDirection'], p('<h', 3))
    m.set_this(off['m_lifeSpan'], p('<B', inp.get('life', 50)))
    m.set_this(off['m_nSegments'], p('<B', 9))
    m.set_this(off['m_deltaZ'], p('<i', 77))
    m.set_this(off['m_tickCount'], p('<i', inp.get('tick', 4)))
    m.set_this(off['m_strikePeriod'], p('<i', inp.get('speriod', 3)))
    m.set_this(off['m_clearPeriod'], p('<i', 60))
    m.set_this(off['m_strikeTarget'], p('<i', inp.get('starget', 0x2002)))
    m.set_this(off['m_posExactX'], p('<i', -1))
    m.set_this(off['m_deltaX'], p('<ii', -2, -3))

    struck = inp.get('struck', [0x2002])
    st = {'next': 0, 'new': [], 'del': [], 'live': set()}   # node arena, this machine
    setaddr = this + off['m_struckTargets']
    if side == 'orig':
        _plant_vc6(m, st, setaddr, struck)
    else:
        _plant_msvc(m, st, setaddr, struck)

    m.uc.mem_write(addrs['chitin_' + side], p('<I', chitin))
    if side == 'orig':
        m.uc.mem_write(chitin + EXE_G_GAME_MEMBER, p('<I', game))
        m.uc.mem_write(game + EXE_TIMESTOP, p('<i', inp.get('tstop', 0)))
        m.uc.mem_write(game + EXE_TIMESTOP_CASTER, p('<i', inp.get('tcast', 0)))
        po = {'m_pArea': EXE_POBJ_AREA, 'm_posZ': EXE_POBJ_POSZ}
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        ch = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        cg = layout.our_offsets(pdb, 'CInfGame')
        arr = cg['m_cObjectArray'][0]
        ts = cg['m_nTimeStop'][0]
        tsc = cg['m_nTimeStopCaster'][0]
        pad = EXE_ARRAY_OFF - arr
        assert ch + 4 <= CHITIN_SZ and pad + max(ts, tsc) + 4 <= GAME_SZ
        m.uc.mem_write(chitin + ch, p('<I', game + pad))
        m.uc.mem_write(game + pad + ts, p('<i', inp.get('tstop', 0)))
        m.uc.mem_write(game + pad + tsc, p('<i', inp.get('tcast', 0)))
        go = layout.our_offsets(pdb, 'CGameObject')
        po = {'m_pArea': go['m_pArea'][0], 'm_posZ': go['m_posZ'][0]}
        assert max(po.values()) + 4 <= POBJ_SZ
    m.uc.mem_write(game + EXE_ARRAY_OFF, p('<I', game + EXE_ARRAY_OFF))

    m.uc.mem_write(objvt + 0x04, p('<I', STUB_PAGE + V_GETOBJTYPE))
    m.uc.mem_write(objvt + 0x1C, p('<I', STUB_PAGE + V_GETPOS))
    for o in (pobj, src):
        m.uc.mem_write(o, p('<I', objvt))
    m.uc.mem_write(pobj + po['m_pArea'],
                   p('<I', area if inp.get('area_same', True) else parea))
    m.uc.mem_write(pobj + po['m_posZ'], p('<i', 40))
    m.uc.mem_write(cpt, p('<ii', *inp.get('tpos', (420, 530))))

    def stub(name, addr, nargs, pop, conv='thiscall', **kw):
        spec = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
                'nargs': nargs, 'pop': pop}
        spec.update(kw)
        if 'default' not in spec and 'rets' not in spec:
            spec['default'] = {'ret': 0}
        m.add_stub(spec)

    S = STUB_PAGE
    stub('Scorcher::~dtor(deleting)', S + V_DTOR, 1, 4)
    stub('CGameObject::RemoveFromArea', S + V_RFA, 0, 0)
    stub('CProjectile::RemoveSelf', S + V_RSELF, 0, 0)
    stub('Scorcher::GatherTargets', S + V_GATHER, 0, 0)
    stub('Scorcher::Strike', S + V_STRIKE, 2, 8, arg_masks=[None, None, 0xFF])
    stub('CVidCell::FrameAdvance', S + V_FRAMEADV, 0, 0)
    stub('CGameObject::GetObjectType', S + V_GETOBJTYPE, 0, 0,
         arg_masks=[0], default={'ret': inp.get('objtype', 0x20)})
    stub('CGameObject::GetPos', S + V_GETPOS, 0, 0, default={'ret': cpt})
    stub('CGameObjectArray::Delete', addrs['del_' + side], 4, 16,
         arg_masks=[None, None, 0xFF, None, None],
         default={'ret': inp.get('del_rc', 0)})
    stub('CGameObjectArray::GetShare', addrs['share_' + side], 4, 16,
         arg_masks=[None, None, 0xFF, 0, None],
         default=({'ret': 2} if inp.get('share_miss') else
                  {'writes': [(2, [pobj])], 'ret': 0}))
    stub('CGameObjectArray::ReleaseShare', addrs['release_' + side], 3, 12,
         arg_masks=[None, None, 0xFF, None])
    deny = inp.get('deny', [0])
    stub('CGameObjectArray::GetDeny', addrs['deny_' + side], 4, 16,
         arg_masks=[None, None, 0xFF, 0, None], rets=deny,
         rets_writes=[[(2, [src])] for _ in deny])
    stub('CGameObjectArray::ReleaseDeny', addrs['releasedeny_' + side], 3, 12,
         arg_masks=[None, None, 0xFF, None])
    stub('CGameSprite::GetDirection', addrs['sgd_' + side], 1, 4,
         arg_masks=[None, 0], default={'ret': 11})
    stub('CGameSprite::SetDirection', addrs['ssd_' + side], 1, 4,
         arg_masks=[None, 0xFFFF])
    stub('CProjectile::GetDirection', addrs['pgd_' + side], 2, 8,
         default={'ret': 6})
    stub('CProjectileSingleTarget::SetSequenceDirection',
         addrs['seq_' + side], 1, 4)
    gsp = inp.get('gsp', (110, 220))
    stub('CProjectile::GetSourcePosition', addrs['gsp_' + side], 3, 0,
         conv='cdecl', arg_masks=[None, 0, 0xFF],
         default={'writes': [(1, list(gsp))]})
    stub('CSound::SetCoordinates', addrs['setcoords_' + side], 3, 12,
         arg_masks=[0, None, None, None])

    def op_new(m, raw):
        st['new'].append(raw[0])
        return node_new(m, st), ['node new', [raw[0]]]

    def op_delete(m, raw):
        at = raw[0]
        assert at in st['live'], 'operator delete on a block that is not live'
        st['live'].remove(at)
        st['del'].append(node_idx(at))
        return 0, ['node delete', [st['del'][-1]]]

    # The set helpers run REAL: the exe's _Insert (out-of-line) and inlined
    # erase and ours' MSVC insert / _Erase_tree ask the allocator for 0x14-byte
    # nodes.  Ours' delete is the sized one (two args).
    stub('operator new', addrs['new_' + side], 1, 0, conv='cdecl', action=op_new)
    stub('operator delete', addrs['delete_' + side], 2 if side == 'ours' else 1, 0,
         conv='cdecl', action=op_delete)
    _struck_lane(m, side, setaddr, st)
    return m


def _s(**kw):
    return dict(kw)


# A valid red-black tree of 9: black root 0x800, red 0x400 under it on the
# left with black 0x200 left and black 0x600 right of it, 0x600 holding two
# red children; black 0xC00 right of the root with two red children.
_CASCADE = [(0x200, 0x400, 'L', 'b'), (0x400, 0x800, 'L', 'r'),
            (0x500, 0x600, 'L', 'r'), (0x600, 0x400, 'R', 'b'),
            (0x700, 0x600, 'R', 'r'), (0x800, None, 'L', 'b'),
            (0xA00, 0xC00, 'L', 'r'), (0xC00, 0x800, 'R', 'b'),
            (0xE00, 0xC00, 'R', 'r')]


SETS = {
    'A-timestop-other': _s(tstop=1, tcast=0x9999),
    'B-timestop-own': _s(tstop=1, tcast=0x1000),
    'C-life-0-deleted': _s(life=0),
    'D-life-0-delete-fails': _s(life=0, del_rc=2),
    'E-no-target': _s(target=-1),
    'F-target-tracked': _s(),
    'G-sprite-source': _s(objtype=0x31),
    'H-target-share-miss': _s(share_miss=True),
    'I-target-other-area': _s(area_same=False),
    'J-deny-shared-then-ok': _s(deny=[4, 0]),
    'K-deny-fails': _s(deny=[2]),
    'L-strike-already-struck': _s(tick=3),
    'M-zero-distance': _s(target=-1, gsp=(400, 500)),
    'N-negative-deltas': _s(gsp=(900, 1200), speed=7),
    'O-one-segment': _s(speed=2000),
    'P-life-1': _s(life=1, tick=-1),
    # ++tick first: tick 3 -> 4 % 3 == 1 strikes (the default 4 never
    # does); tick 0 / 60 / 120 -> 1 / 61 / 121 hits the clear period.  Strike
    # arm with the target ABSENT (Strike + a real insert, every rebalance
    # case) and the clear arm on a non-empty set: both run the real tree code;
    # the set is compared by content (_struck_lane).
    'Q-strike-new-id-empty-set': _s(struck=[], tick=3),
    'R-strike-new-id-at-end': _s(struck=[0x100, 0x300, 0x500], tick=3),
    'S-strike-new-id-in-middle': _s(struck=[0x100, 0x300, 0x500], starget=0x400,
                                   tick=3),
    'T-strike-new-id-smallest': _s(struck=[0x2003, 0x3000], tick=3),
    'U-struck-in-middle': _s(struck=[0x100, 0x2002, 0x300], tick=3),
    'V-strike-red-right-parent': _s(struck=[0x300, (0x500, 'r')], starget=0x700, tick=3),
    'W-strike-red-left-parent': _s(struck=[(0x300, 'r'), (0x500, 'b', 'L')],
                                   starget=0x100, tick=3),
    'AC-strike-zigzag-right-left': _s(struck=[0x300, (0x500, 'r')], starget=0x400, tick=3),
    'AD-strike-zigzag-left-right': _s(struck=[(0x300, 'r'), (0x500, 'b', 'L')],
                                      starget=0x400, tick=3),
    'AE-strike-red-uncle-recolour': _s(struck=[(0x100, 'r'), (0x200, 'b', 'L'),
                                                (0x300, 'r')],
                                       starget=0x400, tick=3),
    'AF-strike-red-uncle-mirror': _s(struck=[(0x100, 'r'), (0x200, 'b', 'L'),
                                             (0x300, 'r')],
                                     starget=0x50, tick=3),
    # Recolour, then the loop goes round AGAIN (the recoloured grandparent
    # hangs under a red node) and ends in a double rotation.
    'AG-strike-recolour-cascade': _s(struck=_CASCADE, starget=0x780, tick=3),
    'AH-strike-cascade-mirror': _s(struck=_CASCADE, starget=0x480, tick=3),
    'X-clear-then-strike': _s(struck=[0x2002, 0x3000, 0x4000], tick=0),
    'Y-clear-only': _s(struck=[0x2002, 0x3000, 0x4000], tick=60, speriod=7),
    'Z-clear-empty': _s(struck=[], tick=60, speriod=7),
    'AA-negative-tick': _s(struck=[0x2002, 0x3000], tick=-6),
    'AB-clear-long-chain': _s(struck=[0x10, 0x20, 0x30, 0x40, 0x50, 0x60, 0x70],
                              tick=120, speriod=60),
}
