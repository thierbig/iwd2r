"""0x534140 CProjectileFollowUp::AIUpdate(this) -- the follow-up
projectile's per-tick driver (vtable 0x84E7B0 slot 0x0C; plain ret).

Exe (0x534140..0x5345FF): time-stop gate (game+0x4B40 / +0x4B44 vs
m_id +0x5C); waits for m_ready (+0x2AE); SIGNED word tests on m_delay
(+0x2F8, 0x534182 jle -> dec + return) and m_remainingShots (+0x2A0,
0x534195 jle).  Shots left: child m_callBackProjectile (+0x7A) = m_id;
GetShare(m_targetId) retry while SHARED/DENIED, RemoveSelf (slot 0x74)
on failure; target in another area ([obj+0x12] vs this+0xEA) ->
RemoveSelf + ReleaseShare(old target); range = WORD area+0x86E << 5;
LIST_FRONT (GetVertListType slot 0x24) -> GetNearest 0x46B160 else
0x46DAE0 at the target's GetPos (slot 0x1C); ReleaseShare; a found id:
source = old target unless m_keepSource (+0x2A4), target = id,
GetShare retry (failure -> plain return), m_targetPos (+0xC8) = its
GetPos, ReleaseShare, effect copies (Copy slot +4, copy+0x9C =
child m_projectileType, AddTail into child+0x7E), m_ready = 0, child
Fire slot 0x6C (pArea, source, target, pos, m_launchHeight +0x2EE,
m_launchKind +0x2F2), DecodeProjectile(m_childType + 1), spell level
(+0x186) and source resref (+0x18A) copied to the new child,
m_remainingShots--, m_delay = m_interval.  Otherwise: callback
(m_callBackProjectile +0x7A != INVALID) under GetDeny retry (failure
-> return), parent CallBack slot 0x7C, ReleaseDeny; RemoveFromArea
(slot 0x48), Delete(m_id), delete this (slot 0 with 1) on SUCCESS.

Ours: src/CProjectileBAM.cpp CProjectileFollowUp::AIUpdate.

Fixture / waivers:
 1. `this` carries a fake vtable (slots 0 / 0x48 / 0x74 = stubs) at
    the same blk address both sides; ours' slot numbers are thereby
    checked against the exe's.
 2. ours' CProjectile is not packed like the exe (m_sourceId +0x74 vs
    +0x72 ...): every this-member is planted per side through the PDB
    (field_mapped reconciles the this writes).  The two child
    projectiles and the effect copies live in the STACK scratch area
    (their writes are dropped); their per-side fields (exe header
    literals / ours PDB) are probed into this+PROBE_OFF: child0 m_callBackProjectile, child1
    m_nSpellLevel / m_sourceRes / m_callBackProjectile and every copy's
    m_projectileType when the function's own ret pops the sentinel return slot.
 3. Pointer args that differ only by layout are masked: &m_targetType
    (this+0x2B2 vs ours' PDB offset) and the terrain-table literal
    (exe 0x84C514 vs ours' image) -> 0; GetNearest/0x46DAE0's range is
    compared at its SHORT width (the exe builds it with mov ax, word /
    shl eax,5, leaving the upper half of EAX in it); the BYTE thread
    arguments at 0xFF; child Fire's SHORT nType at 0xFFFF.
 4. Area: the range WORD sits at area+0x86E in the exe; ours at
    m_visibility + field_E read from the PDB.  Sprites carry their
    CGameObject m_pArea at +0x12 (asserted on ours' PDB).
"""

import struct
from pathlib import Path

STUB_PAGE = 0x61000000
DELSTUB = STUB_PAGE + 0x200
RFASTUB = STUB_PAGE + 0x210
RSSTUB = STUB_PAGE + 0x220
POSSTUB = STUB_PAGE + 0x230
VLTSTUB = STUB_PAGE + 0x240
COPYSTUB = STUB_PAGE + 0x250
FIRESTUB = STUB_PAGE + 0x260
CBSTUB = STUB_PAGE + 0x270

STACK_LO = 0x10000000
ESP0 = STACK_LO + 0x00100000 - 0x1000      # machine.ESP0
CHILD0 = STACK_LO + 0x1000
CHILD1 = STACK_LO + 0x2000
COPIES = STACK_LO + 0x3000
COPY_STRIDE = 0x100
MAX_EFFECTS = 2

THIS_SIZE = 0x500
PROBE_OFF = 0x440
AREA_SIZE = 0x1000

MID_V = 0x31
INVALID = -1

# exe literals (header-annotated offsets of CProjectile / CGameObject /
# CGameArea / CGameEffect / CInfGame / CBaldurChitin)
EXE_ARR = 0x372C
EXE_POG = 0x1C54
EXE_TS = 0x4B40
EXE_CASTER = 0x4B44
EXE_GO_AREA = 0x12
EXE_AREA_RANGE = 0x86E
EXE_SLOT = 0x9C
EXE_CHILD = {'m_projectileType': 0x6E, 'm_callBackProjectile': 0x7A,
             'm_nSpellLevel': 0x186, 'm_sourceRes': 0x18A}

CASE = {
    'name': 'CProjectileFollowUp::AIUpdate',
    'short': 'FollowUp::AIUpdate',
    'exe': 0x534140,
    'ours': ('map', '?AIUpdate@CProjectileFollowUp@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CProjectileFollowUp',
    'this_size': THIS_SIZE,
    'members': ('m_id', 'm_pArea', 'm_sourceId', 'm_targetId',
                'm_callBackProjectile', 'm_effectList', 'm_targetPos',
                'm_nSpellLevel', 'm_sourceRes', 'm_remainingShots',
                'm_interval', 'm_keepSource', 'm_childType',
                'm_nextProjectile', 'm_ready', 'm_targetType',
                'm_launchHeight', 'm_launchKind', 'm_checkLOS', 'm_delay'),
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
        'gd_orig': 0x599C70,
        'gd_ours': ('map', '?GetDeny@CGameObjectArray@@QAEEHEPAPAV'
                           'CGameObject@@I@Z'),
        'rd_orig': 0x59A010,
        'rd_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'del_orig': 0x59A530,
        'del_ours': ('map', '?Delete@CGameObjectArray@@QAEEHEPAPAV'
                            'CGameObject@@I@Z'),
        'near_orig': 0x46B160,
        'near_ours': ('map', '?GetNearest@CGameArea@@QAEHHABVCAIObjectType'
                             '@@FPBEHHHEH@Z'),
        'nearpt_orig': 0x46DAE0,
        'nearpt_ours': ('map', '?sub_46DAE0@CGameArea@@QAEHHHABV'
                               'CAIObjectType@@HPBEHHHH@Z'),
        'dec_orig': 0x51EAF0,
        'dec_ours': ('map', '?DecodeProjectile@CProjectile@@SAPAV1@GPAV'
                            'CGameAIBase@@E@Z'),
        'at_orig': 0x7FBE4E,
        'at_ours': ('map', '?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z'),
    },
    'returns': 'void',
}


def _base(v):
    return v[0] if isinstance(v, tuple) else v


def _geo(side, pe):
    if side == 'orig':
        return {'arr': EXE_ARR, 'pog': EXE_POG, 'ts': EXE_TS,
                'caster': EXE_CASTER, 'goarea': EXE_GO_AREA,
                'range': EXE_AREA_RANGE, 'slot': EXE_SLOT,
                'child': dict(EXE_CHILD)}
    import layout
    pdb = Path(pe.path).with_suffix('.pdb')
    ig = layout.our_offsets(pdb, 'CInfGame')
    ch = layout.our_offsets(pdb, 'CBaldurChitin')
    go = layout.our_offsets(pdb, 'CGameObject')
    ga = layout.our_offsets(pdb, 'CGameArea')
    vm = layout.our_offsets(pdb, 'CVisibilityMap')
    ge = layout.our_offsets(pdb, 'CGameEffect')
    pr = layout.our_offsets(pdb, 'CProjectile')
    assert ig['m_cObjectArray'][0] == EXE_ARR
    assert ch['m_pObjectGame'][0] == EXE_POG
    assert go['m_pArea'][0] == EXE_GO_AREA
    rng = ga['m_visibility'][0] + vm['field_E'][0]
    assert rng + 2 <= AREA_SIZE, hex(rng)
    return {'arr': ig['m_cObjectArray'][0], 'pog': ch['m_pObjectGame'][0],
            'ts': ig['m_nTimeStop'][0], 'caster': ig['m_nTimeStopCaster'][0],
            'goarea': go['m_pArea'][0], 'range': rng,
            'slot': ge['m_projectileType'][0],
            'child': {k: pr[k][0] for k in EXE_CHILD}}


def build(side, inp, pe, addrs, ctx):
    from unicorn import UC_HOOK_MEM_READ
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    assert (ctx.get('our_end') or 0) <= PROBE_OFF
    this = blk_alloc(size)
    vt_this = blk_alloc(0x80)
    vt_obj = blk_alloc(0x40)
    vt_par = blk_alloc(0x80)
    vt_eff = blk_alloc(0x10)
    vt_child = blk_alloc(0x80)
    area = blk_alloc(AREA_SIZE)
    other_area = blk_alloc(0x10)
    prev = blk_alloc(0x40)
    nxt = blk_alloc(0x40)
    parent = blk_alloc(0x40)
    cpt_prev = blk_alloc(8)
    cpt_next = blk_alloc(8)
    eff = [blk_alloc(0x10) for _ in range(MAX_EFFECTS)]
    nodes = [blk_alloc(0x10) for _ in range(MAX_EFFECTS)]

    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    geo = _geo(side, pe)
    off = ctx['off'][side]
    if ctx.get('field_map'):
        assert not any(PROBE_OFF <= k < PROBE_OFF + 0x40
                       for k in ctx['field_map']), 'probe overlaps field_map'

    def O(name):
        return _base(off[name])

    w = m.uc.mem_write
    # chitin -> game -> object array (same array address both sides)
    A_OBJ = BLK_LO + 0x8000
    game = A_OBJ - geo['arr']
    chitin = game - geo['pog']
    assert BLK_LO <= chitin < A_OBJ, hex(chitin)
    w(addrs['gchitin_' + side], struct.pack('<I', chitin))
    w(chitin + geo['pog'], struct.pack('<I', game))
    w(game + geo['ts'], struct.pack('<I', inp.get('ts', 0)))
    w(game + geo['caster'], struct.pack('<I', inp.get('caster', MID_V)))

    # this
    w(this, struct.pack('<I', vt_this))
    w(vt_this, struct.pack('<I', DELSTUB))
    w(vt_this + 0x48, struct.pack('<I', RFASTUB))
    w(vt_this + 0x74, struct.pack('<I', RSSTUB))
    w(this + O('m_id'), struct.pack('<i', MID_V))
    w(this + O('m_pArea'), struct.pack('<I', area))
    w(this + O('m_sourceId'), struct.pack('<i', inp.get('source', 0x21)))
    w(this + O('m_targetId'), struct.pack('<i', inp.get('target', 0x22)))
    w(this + O('m_callBackProjectile'),
      struct.pack('<i', inp.get('callback', INVALID)))
    w(this + O('m_targetPos'), struct.pack('<ii', 5, 6))
    w(this + O('m_nSpellLevel'), struct.pack('<I', 0x0A0B0C0D))
    w(this + O('m_sourceRes'), b'SRCRES\0\0')
    w(this + O('m_remainingShots'),
      struct.pack('<H', inp.get('shots', 2) & 0xFFFF))
    w(this + O('m_interval'), struct.pack('<H', inp.get('interval', 300) & 0xFFFF))
    w(this + O('m_keepSource'), struct.pack('<I', inp.get('keep', 1)))
    w(this + O('m_childType'), struct.pack('<H', inp.get('child', 0x16) & 0xFFFF))
    w(this + O('m_nextProjectile'), struct.pack('<I', CHILD0))
    w(this + O('m_ready'), struct.pack('<I', inp.get('ready', 1)))
    w(this + O('m_launchHeight'), struct.pack('<i', inp.get('height', 40)))
    w(this + O('m_launchKind'), struct.pack('<H', inp.get('kind', 0x8003) & 0xFFFF))
    w(this + O('m_checkLOS'), struct.pack('<I', inp.get('los', 1)))
    w(this + O('m_delay'), struct.pack('<H', inp.get('delay', 0) & 0xFFFF))
    n_eff = inp.get('neff', 0)
    me = O('m_effectList')
    for i in range(n_eff):
        w(nodes[i], struct.pack('<III', nodes[i + 1] if i + 1 < n_eff else 0,
                                0, eff[i]))
        w(eff[i], struct.pack('<I', vt_eff))
    w(this + me + 4, struct.pack('<I', nodes[0] if n_eff else 0))
    w(this + me + 8, struct.pack('<I', nodes[n_eff - 1] if n_eff else 0))
    w(this + me + 12, struct.pack('<I', n_eff))
    w(vt_eff + 4, struct.pack('<I', COPYSTUB))

    # area range word
    w(area + geo['range'], struct.pack('<H', inp.get('range', 0x1F) & 0xFFFF))

    # sprites / parent
    for o in (prev, nxt):
        w(o, struct.pack('<I', vt_obj))
    w(vt_obj + 0x1C, struct.pack('<I', POSSTUB))
    w(vt_obj + 0x24, struct.pack('<I', VLTSTUB))
    w(prev + geo['goarea'],
      struct.pack('<I', other_area if inp.get('moved') else area))
    w(cpt_prev, struct.pack('<ii', 100, -200))
    w(cpt_next, struct.pack('<ii', *inp.get('npos', (-7, 0x12345))))
    w(parent, struct.pack('<I', vt_par))
    w(vt_par + 0x7C, struct.pack('<I', CBSTUB))

    # children (STACK scratch)
    ch = geo['child']
    for c in (CHILD0, CHILD1):
        w(c, struct.pack('<I', vt_child))
        w(c + ch['m_callBackProjectile'], struct.pack('<i', 0x7777))
        w(c + ch['m_nSpellLevel'], struct.pack('<I', 0xEEEEEEEE))
        w(c + ch['m_sourceRes'], b'\xEE' * 8)
    w(CHILD0 + ch['m_projectileType'], struct.pack('<H', 0x8017))
    w(CHILD1 + ch['m_projectileType'], struct.pack('<H', 0x0018))
    w(vt_child + 0x6C, struct.pack('<I', FIRESTUB))

    # scripted object-array streams
    objs = {'prev': prev, 'next': nxt, 'parent': parent}

    def stream(seq):
        rets, writes = [], []
        for rc, who in seq:
            rets.append(rc)
            writes.append([(2, [objs[who]])] if who else [])
        return rets, writes

    gs_rets, gs_writes = stream(inp.get('gs', []))
    gd_rets, gd_writes = stream(inp.get('gd', []))
    m.add_stub({'name': 'CGameObjectArray::GetShare', 'kind': 'code',
                'addr': addrs['gs_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, 0xFF, 0, None],
                'rets': gs_rets, 'rets_writes': gs_writes})
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['rs_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'arg_masks': [None, None, 0xFF, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
                'addr': addrs['gd_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, 0xFF, 0, None],
                'rets': gd_rets, 'rets_writes': gd_writes})
    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['rd_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'arg_masks': [None, None, 0xFF, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CGameObjectArray::Delete', 'kind': 'code',
                'addr': addrs['del_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, 0xFF, None, None],
                'rets': [inp.get('delret', 0)]})
    m.add_stub({'name': 'CGameArea::GetNearest', 'kind': 'code',
                'addr': addrs['near_' + side], 'conv': 'thiscall',
                'nargs': 9, 'pop': 36,
                'arg_masks': [None, None, 0, 0xFFFF, 0, None, None, None,
                              0xFF, None],
                'rets': [inp.get('near', INVALID)]})
    m.add_stub({'name': 'CGameArea::sub_46DAE0', 'kind': 'code',
                'addr': addrs['nearpt_' + side], 'conv': 'thiscall',
                'nargs': 9, 'pop': 36,
                'arg_masks': [None, None, None, 0, 0xFFFF, 0, None, None,
                              None, None],
                'rets': [inp.get('near', INVALID)]})
    m.add_stub({'name': 'CProjectile::DecodeProjectile', 'kind': 'code',
                'addr': addrs['dec_' + side], 'conv': 'cdecl',
                'nargs': 3, 'pop': 0, 'arg_masks': [0xFFFF, None, 0xFF],
                'rets': [CHILD1]})
    m.add_stub({'name': 'CPtrList::AddTail', 'kind': 'code',
                'addr': addrs['at_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    for i in range(n_eff):
        w(COPIES + i * COPY_STRIDE + geo['slot'], struct.pack('<I', 0x6666))
    m.add_stub({'name': 'CGameEffect::Copy', 'kind': 'code',
                'addr': COPYSTUB, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'rets': [COPIES + i * COPY_STRIDE for i in range(n_eff)]})
    m.add_stub({'name': 'CGameObject::GetPos', 'kind': 'code',
                'addr': POSSTUB, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'ret_by_ecx': {prev: {'ret': cpt_prev},
                               nxt: {'ret': cpt_next}}})
    m.add_stub({'name': 'CGameObject::GetVertListType', 'kind': 'code',
                'addr': VLTSTUB, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': inp.get('vlt', 0)}})
    m.add_stub({'name': 'CProjectile::Fire (child)', 'kind': 'code',
                'addr': FIRESTUB, 'conv': 'thiscall', 'nargs': 7,
                'pop': 0x1C,
                'arg_masks': [None, None, None, None, None, None, None,
                              0xFFFF],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CProjectile::CallBack (parent)', 'kind': 'code',
                'addr': CBSTUB, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CProjectile::RemoveSelf', 'kind': 'code',
                'addr': RSSTUB, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CGameObject::RemoveFromArea', 'kind': 'code',
                'addr': RFASTUB, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 0}})
    m.add_stub({'name': 'delete this', 'kind': 'code',
                'addr': DELSTUB, 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': 0}})

    # probes (waiver 2)
    probe = {'k': 0}

    def rec(val):
        a = this + PROBE_OFF + 4 * probe['k']
        m.uc.mem_write(a, struct.pack('<I', val & 0xFFFFFFFF))
        m._rec_write(a, 4, val & 0xFFFFFFFF)
        probe['k'] += 1

    def rd(uc, a, n):
        return int.from_bytes(bytes(uc.mem_read(a, n)), 'little')

    done = {'v': False}
    ret_slot = ESP0 - 4

    def on_ret(uc, access, a, sz, val, _ud):
        from unicorn.x86_const import UC_X86_REG_EIP
        if done['v']:
            return
        op = bytes(uc.mem_read(uc.reg_read(UC_X86_REG_EIP), 1))[0]
        if op not in (0xC3, 0xC2):
            return
        done['v'] = True
        rec(rd(uc, CHILD0 + ch['m_callBackProjectile'], 4))
        rec(rd(uc, CHILD1 + ch['m_callBackProjectile'], 4))
        rec(rd(uc, CHILD1 + ch['m_nSpellLevel'], 4))
        rec(rd(uc, CHILD1 + ch['m_sourceRes'], 4))
        rec(rd(uc, CHILD1 + ch['m_sourceRes'] + 4, 4))
        for i in range(n_eff):
            rec(rd(uc, COPIES + i * COPY_STRIDE + geo['slot'], 4))
    m.uc.hook_add(UC_HOOK_MEM_READ, on_ret, begin=ret_slot,
                  end=ret_slot + 3)
    return m


SETS = {
    # time stop by another caster: straight return
    's01-timestop-blocked': dict(ts=1, caster=0x99),
    # time stop by this projectile itself, not ready: return
    's02-timestop-self-notready': dict(ts=1, caster=MID_V, ready=0),
    # ready, delay 5 -> 4 and return
    's03-delay-dec': dict(delay=5),
    # delay 0x8000 is negative (signed jle) -> no dec; shots 0 ->
    # no callback, RemoveFromArea + Delete SUCCESS + delete this
    's04-delay-neg-teardown': dict(delay=0x8000, shots=0),
    # shots 0xFFFF is negative -> teardown; callback through GetDeny
    # retries (SHARED, DENIED) then CallBack + ReleaseDeny; Delete fails
    's05-shots-neg-callback': dict(shots=0xFFFF, callback=0x44,
                                   gd=[(4, None), (5, None), (0, 'parent')],
                                   delret=2),
    # callback GetDeny fails -> plain return (no RemoveFromArea)
    's06-callback-deny-fail': dict(shots=0, callback=0x44,
                                   gd=[(3, None)]),
    # shots left, target GetShare fails after retry -> RemoveSelf
    's07-target-share-fail': dict(gs=[(4, None), (2, None)]),
    # target moved to another area -> RemoveSelf + ReleaseShare(old)
    's08-target-moved': dict(gs=[(0, 'prev')], moved=1),
    # LIST_FRONT, no next target -> ReleaseShare, teardown (no callback)
    's09-front-none': dict(gs=[(0, 'prev')], vlt=0, near=INVALID,
                           range=0x7FF),
    # LIST_FRONT hit, keepSource 0 -> source = old target; two effects;
    # next GetShare with retries; child fired; next child decoded
    's10-front-hit': dict(gs=[(0, 'prev'), (5, None), (4, None),
                              (0, 'next')],
                          vlt=0, near=0x55, keep=0, neff=2,
                          child=0xFFFF, shots=1, interval=0x8001),
    # non-front list -> 0x46DAE0 at the target position, keepSource
    # kept; one effect; range word with the high bit set
    's11-back-hit': dict(gs=[(0, 'prev'), (0, 'next')], vlt=1,
                         near=0x56, keep=1, neff=1, range=0x8421,
                         los=0, height=-3, kind=7),
    # second GetShare fails after the target change -> plain return
    's12-next-share-fail': dict(gs=[(0, 'prev'), (3, None)], vlt=2,
                                near=0x57, keep=0),
    # non-front, no hit, callback present -> CallBack then teardown
    's13-back-none-callback': dict(gs=[(0, 'prev')], vlt=1,
                                   near=INVALID, callback=0x45,
                                   gd=[(0, 'parent')]),
}
