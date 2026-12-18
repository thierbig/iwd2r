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
(inlined), then GatherTargets (slot 0x88).  Exact position, distance
(CUtil_Hypotenuse + 0.5, __ftol), segments and steps; SetCoordinates.

Fixture: chitin -> game seam and dual-planted target object as c578ab0
(game/chitin/object are aux blobs, per-side offsets from the PDB).  The
struck std::set (exe VC6 at +0x2B6, NIL global 0x8E28C8; ours MSVC) is
planted equal on both sides and the finds run REAL.  Not driven (the
std::set representation family, c57be80 / c57c510): the strike arm's
insert of a NEW id and the clear arm -- the exe inlines VC6 tree surgery
(0x57B47A-0x57B4FA, 0x57B571-0x57B653) that has no counterpart call to
pair with ours' MSVC tree; the strike arm is driven with the target
already struck (find hit: Strike skipped, GatherTargets runs).  The exe
faults on a zero m_speed (0x57B724) or a segment count wrapping to 0
(0x57B73F); ours guards both, so no set drives them.  returns 'void'.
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


def _plant_vc6(m, blk_alloc, setaddr, ids):
    p = struct.pack
    nil = blk_alloc(0x20)
    m.uc.mem_write(nil, p('<III', nil, nil, nil))
    m.uc.mem_write(EXE_NIL, p('<I', nil))
    head = blk_alloc(0x20)
    nodes = [blk_alloc(0x20) for _ in ids]
    for i, (n, v) in enumerate(zip(nodes, ids)):
        parent = nodes[i - 1] if i else head
        right = nodes[i + 1] if i + 1 < len(nodes) else nil
        m.uc.mem_write(n, p('<IIII', nil, parent, right, v))
    root = nodes[0] if nodes else nil
    m.uc.mem_write(head, p('<III', nodes[0] if nodes else head, root,
                           nodes[-1] if nodes else head))
    m.uc.mem_write(setaddr + 4, p('<IiI', head, 0, len(ids)))


def _plant_msvc(m, blk_alloc, setaddr, ids):
    p = struct.pack
    head = blk_alloc(0x20)
    nodes = [blk_alloc(0x20) for _ in ids]
    for i, (n, v) in enumerate(zip(nodes, ids)):
        parent = nodes[i - 1] if i else head
        right = nodes[i + 1] if i + 1 < len(nodes) else head
        m.uc.mem_write(n, p('<IIIBBxxI', head, parent, right, 1, 0, v))
    root = nodes[0] if nodes else head
    m.uc.mem_write(head, p('<IIIBB', nodes[0] if nodes else head, root,
                           nodes[-1] if nodes else head, 1, 1))
    m.uc.mem_write(setaddr, p('<II', head, len(ids)))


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
    m.set_this(off['m_strikePeriod'], p('<i', 3))
    m.set_this(off['m_clearPeriod'], p('<i', 60))
    m.set_this(off['m_strikeTarget'], p('<i', 0x2002))
    m.set_this(off['m_posExactX'], p('<i', -1))
    m.set_this(off['m_deltaX'], p('<ii', -2, -3))

    struck = inp.get('struck', [0x2002])
    if side == 'orig':
        _plant_vc6(m, blk_alloc, this + off['m_struckTargets'], struck)
    else:
        _plant_msvc(m, blk_alloc, this + off['m_struckTargets'], struck)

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
    return m


def _s(**kw):
    return dict(kw)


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
}
