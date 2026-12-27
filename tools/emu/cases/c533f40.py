"""0x533F40 CProjectileFollowUp::Fire(this, pArea, source, target,
CPoint targetPos, nHeight, nType) -- the follow-up projectile's launch
(vtable 0x84E7B0 slot 0x6C; ret 0x1C).

Exe (0x533F40..0x534130): m_sourceId (+0x72) / m_targetId (+0x76) /
m_targetPos (+0xC8) stored, WORD +0x1DC (m_nDirection) zeroed; every
effect of m_effectList copied (Copy slot +4, copy+0x9C = queued child
m_projectileType, AddTail into child+0x7E); CGameObjectArray::Add(&m_id,
this, -1) -- failure: deleting dtor (slot 0, 1) and return; AddToArea
0x4C7BE0 (pArea, &m_targetPos, nHeight, LIST_FRONT); the inlined
PlaySound: CSound::Stop, fire ref != "" (0x78AB40) -> SetResRef
0x4EBF40 (on m_sound+4), SetLoopingFlag(1) when m_loopFireSound,
SetChannel(15, m_pArea) with the PREVIOUS m_pArea, Play(m_pos.x,
m_pos.y, 0, 0); then m_pArea (+0xEA) = pArea, child
m_callBackProjectile = m_id, m_launchHeight (+0x2EE), m_ready = 0,
child Fire slot 0x6C with the caller's arguments,
DecodeProjectile(m_childType + 1, NULL, 0), spell level (+0x186) and
source resref (+0x18A) copied to the new child, m_remainingShots--,
m_delay = m_interval.

Ours: src/CProjectileBAM.cpp CProjectileFollowUp::Fire (PlaySound and
CResHelper::SetResRef inline there).

Fixture / waivers:
 1. `this` carries a fake vtable (slot 0 = deleting-dtor stub).
 2. ours' CProjectile is not packed like the exe: this-members are
    planted per side (ctx offsets; m_sound's bLoading/pRes/cResRef via
    layout.nested_offset), field_mapped reconciles the this writes.
    The two children and the effect copies live in STACK scratch
    (writes dropped) and are probed into this+PROBE_OFF at the
    function's own ret: child0 m_callBackProjectile, child1
    m_nSpellLevel / m_sourceRes, and every copy's m_projectileType.
 3. The sound internals follow c533ae0: exe runs SetResRef 0x4EBF40
    natively, ours its inlined body; both reach the same stubbed
    CRes::CancelRequest / CDimm::GetResObject / CRes::Request and the
    COMPARED native CResRef op= watches; the CResRef compare watches
    are inline_ok (the two sides use different compare overloads).
    The Dimm receiver source is seeded per side (exe [0x8CF6D8], ours
    g_pChitin) with a STACK value.
 4. Masked args: CSound receivers (m_sound +0xEE vs ours' PDB offset)
    and AddToArea's &m_targetPos -> 0, the LIST_FRONT byte at 0xFF,
    GetResObject's resref pointer (exe stack copy vs ours' field) -> 0,
    child Fire's SHORT nType at 0xFFFF, DecodeProjectile's WORD type.
"""

import struct
from pathlib import Path

STUB_PAGE = 0x61000000
DELSTUB = STUB_PAGE + 0x200
COPYSTUB = STUB_PAGE + 0x210
FIRESTUB = STUB_PAGE + 0x220

STACK_LO = 0x10000000
ESP0 = STACK_LO + 0x00100000 - 0x1000      # machine.ESP0
CHILD0 = STACK_LO + 0x1000
CHILD1 = STACK_LO + 0x2000
COPIES = STACK_LO + 0x3000
COPY_STRIDE = 0x100
H = STACK_LO + 0x4000           # pRes 'hit' seed
H2 = STACK_LO + 0x4400          # pRes 'release' seed
DIMM = STACK_LO + 0x70000       # CDimm receiver base (both sides)
MAX_EFFECTS = 2

THIS_SIZE = 0x500
PROBE_OFF = 0x440

MID_V = 0x31
ARG_NAMES = ('pArea', 'source', 'target', 'tpx', 'tpy', 'nHeight', 'nType')

EXE_ARR = 0x372C
EXE_POG = 0x1C54
EXE_BALDUR_GLOB = 0x8CF6D8
EXE_SND_BL = 0xF2               # m_sound.bLoading
EXE_SND_PR = 0xF6               # m_sound.pRes
EXE_SND_CR = 0xFA               # m_sound.cResRef
EXE_SLOT = 0x9C
EXE_CHILD = {'m_projectileType': 0x6E, 'm_callBackProjectile': 0x7A,
             'm_nSpellLevel': 0x186, 'm_sourceRes': 0x18A}

CASE = {
    'name': 'CProjectileFollowUp::Fire',
    'short': 'FollowUp::Fire',
    'exe': 0x533F40,
    'ours': ('map', '?Fire@CProjectileFollowUp@@UAEXPAVCGameArea@@HHV'
                    'CPoint@@HF@Z'),
    'convention': 'thiscall',
    'this_class': 'CProjectileFollowUp',
    'this_size': THIS_SIZE,
    'members': ('m_id', 'm_pos', 'm_pArea', 'm_sourceId', 'm_targetId',
                'm_effectList', 'm_targetPos', 'm_nDirection',
                'm_fireSoundRef', 'm_loopFireSound', 'm_nSpellLevel',
                'm_sourceRes', 'm_remainingShots', 'm_interval',
                'm_childType', 'm_nextProjectile', 'm_ready',
                'm_launchHeight', 'm_delay'),
    'field_mapped': True,
    'vptr_norm': False,
    'extra': {
        'gchitin_orig': 0x8CF6DC,
        'gchitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'gdimm_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'add_orig': 0x59A0F0,
        'add_ours': ('map', '?Add@CGameObjectArray@@QAEEPAHPAV'
                            'CGameObject@@I@Z'),
        'addarea_orig': 0x4C7BE0,
        'addarea_ours': ('map', '?AddToArea@CGameObject@@UAEXPAV'
                                'CGameArea@@ABVCPoint@@HE@Z'),
        'dec_orig': 0x51EAF0,
        'dec_ours': ('map', '?DecodeProjectile@CProjectile@@SAPAV1@GPAV'
                            'CGameAIBase@@E@Z'),
        'at_orig': 0x7FBE4E,
        'at_ours': ('map', '?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z'),
        'stop_orig': 0x7AA910,
        'stop_ours': ('map', '?Stop@CSound@@QAEHXZ'),
        'cancel_orig': 0x77E370,
        'cancel_ours': ('map', '?CancelRequest@CRes@@QAEHXZ'),
        'gres_orig': 0x786DF0,
        'gres_ours': ('map', '?GetResObject@CDimm@@QAEPAVCRes@@ABV'
                             'CResRef@@GH@Z'),
        'req_orig': 0x77E610,
        'req_ours': ('map', '?Request@CRes@@QAEHXZ'),
        'loopf_orig': 0x7AA690,
        'loopf_ours': ('map', '?SetLoopingFlag@CSound@@QAEHH@Z'),
        'chan_orig': 0x7AA4B0,
        'chan_ours': ('map', '?SetChannel@CSound@@QAEHHI@Z'),
        'play_orig': 0x7A9DB0,
        'play_ours': ('map', '?Play@CSound@@QAEHHHHH@Z'),
        'asn_ref_orig': 0x78AC30,
        'asn_ref_ours': ('map', '??4CResRef@@QAE?AV0@ABV0@@Z'),
        'asn_pch_orig': 0x78AD40,
        'asn_pch_ours': ('map', '??4CResRef@@QAE?AV0@PBD@Z'),
    },
    'returns': 'void',
}


def _base(v):
    return v[0] if isinstance(v, tuple) else v


def _geo(side, pe):
    if side == 'orig':
        return {'arr': EXE_ARR, 'pog': EXE_POG, 'bl': EXE_SND_BL,
                'pr': EXE_SND_PR, 'cr': EXE_SND_CR, 'slot': EXE_SLOT,
                'child': dict(EXE_CHILD)}
    import layout
    pdb = Path(pe.path).with_suffix('.pdb')
    ig = layout.our_offsets(pdb, 'CInfGame')
    ch = layout.our_offsets(pdb, 'CBaldurChitin')
    ge = layout.our_offsets(pdb, 'CGameEffect')
    pr = layout.our_offsets(pdb, 'CProjectile')
    assert ig['m_cObjectArray'][0] == EXE_ARR
    assert ch['m_pObjectGame'][0] == EXE_POG
    nest = lambda f: layout.nested_offset(pdb, 'CProjectileFollowUp',
                                          ('m_sound', f))
    return {'arr': ig['m_cObjectArray'][0], 'pog': ch['m_pObjectGame'][0],
            'bl': nest('bLoading'), 'pr': nest('pRes'),
            'cr': nest('cResRef'), 'slot': ge['m_projectileType'][0],
            'child': {k: pr[k][0] for k in EXE_CHILD}}


def build(side, inp, pe, addrs, ctx):
    from unicorn import UC_HOOK_MEM_READ
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    assert (ctx.get('our_end') or 0) <= PROBE_OFF
    this = blk_alloc(size)
    argblk = {n: blk_alloc(4) for n in ARG_NAMES}
    vt_this = blk_alloc(0x10)
    vt_eff = blk_alloc(0x10)
    vt_child = blk_alloc(0x80)
    area = blk_alloc(0x10)
    old_area = blk_alloc(0x10)
    eff = [blk_alloc(0x10) for _ in range(MAX_EFFECTS)]
    nodes = [blk_alloc(0x10) for _ in range(MAX_EFFECTS)]

    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [(n, argblk[n], 4, 'val') for n in ARG_NAMES])
    m.set_arg('pArea', 0, struct.pack('<I', area))
    m.set_arg('source', 0, struct.pack('<i', inp.get('source', 0x21)))
    m.set_arg('target', 0, struct.pack('<i', inp.get('target', 0x22)))
    tp = inp.get('tpos', (300, -400))
    m.set_arg('tpx', 0, struct.pack('<i', tp[0]))
    m.set_arg('tpy', 0, struct.pack('<i', tp[1]))
    m.set_arg('nHeight', 0, struct.pack('<i', inp.get('height', 40)))
    m.set_arg('nType', 0, struct.pack('<I', inp.get('ntype', 3) & 0xFFFF))

    geo = _geo(side, pe)
    off = ctx['off'][side]
    if ctx.get('field_map'):
        assert not any(PROBE_OFF <= k < PROBE_OFF + 0x40
                       for k in ctx['field_map']), 'probe overlaps field_map'

    def O(name):
        return _base(off[name])

    w = m.uc.mem_write
    A_OBJ = BLK_LO + 0x8000
    game = A_OBJ - geo['arr']
    chitin = game - geo['pog']
    assert BLK_LO <= chitin < A_OBJ, hex(chitin)
    w(addrs['gchitin_' + side], struct.pack('<I', chitin))
    w(chitin + geo['pog'], struct.pack('<I', game))
    if side == 'orig':
        w(EXE_BALDUR_GLOB, struct.pack('<I', DIMM))
    else:
        w(addrs['gdimm_ours'], struct.pack('<I', DIMM))

    # this
    w(this, struct.pack('<I', vt_this))
    w(vt_this, struct.pack('<I', DELSTUB))
    w(this + O('m_pos'), struct.pack('<ii', inp.get('posx', 7),
                                      inp.get('posy', 9)))
    w(this + O('m_pArea'), struct.pack('<I', old_area))
    w(this + O('m_nDirection'), struct.pack('<H', 0x0505))
    w(this + O('m_fireSoundRef'), inp.get('fire', '').encode().ljust(8, b'\0')[:8])
    w(this + O('m_loopFireSound'), struct.pack('<i', inp.get('loop', 0)))
    w(this + geo['cr'], inp.get('stored', '').encode().ljust(8, b'\0')[:8])
    w(this + geo['pr'], struct.pack('<I', inp.get('pres', 0)))
    w(this + geo['bl'], struct.pack('<B', inp.get('bload', 0)))
    w(this + O('m_nSpellLevel'), struct.pack('<I', 0x0A0B0C0D))
    w(this + O('m_sourceRes'), b'SRCRES\0\0')
    w(this + O('m_remainingShots'), struct.pack('<H', inp.get('shots', 3) & 0xFFFF))
    w(this + O('m_interval'), struct.pack('<H', inp.get('interval', 300) & 0xFFFF))
    w(this + O('m_childType'), struct.pack('<H', inp.get('child', 0x16) & 0xFFFF))
    w(this + O('m_nextProjectile'), struct.pack('<I', CHILD0))
    w(this + O('m_ready'), struct.pack('<I', 1))
    w(this + O('m_launchHeight'), struct.pack('<i', 0x1111))
    w(this + O('m_delay'), struct.pack('<H', 0x2222))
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
    for i in range(n_eff):
        w(COPIES + i * COPY_STRIDE + geo['slot'], struct.pack('<I', 0x6666))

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

    def stub(name, key, nargs, **kw):
        spec = {'name': name, 'kind': 'code', 'addr': addrs[key + '_' + side],
                'conv': 'thiscall', 'nargs': nargs, 'pop': 4 * nargs,
                'action': 'plain', 'ret': 0}
        spec.update(kw)
        m.add_stub(spec)

    stub('CGameObjectArray::Add', 'add', 3,
         rets=[inp.get('add_ret', 0)],
         rets_writes=[[(0, [MID_V])]] if inp.get('add_ret', 0) == 0 else [])
    stub('CGameObject::AddToArea', 'addarea', 4,
         arg_masks=[None, None, 0, None, 0xFF])
    stub('CSound::Stop', 'stop', 0, arg_masks=[0])
    stub('CRes::CancelRequest', 'cancel', 0)
    stub('CDimm::GetResObject', 'gres', 3, arg_masks=[None, 0, None, None],
         rets=[inp.get('gres_ret', 0)])
    stub('CRes::Request', 'req', 0)
    stub('CSound::SetLoopingFlag', 'loopf', 1, arg_masks=[0, None])
    stub('CSound::SetChannel', 'chan', 2, arg_masks=[0, None, None])
    stub('CSound::Play', 'play', 4, arg_masks=[0, None, None, None, None])
    stub('CPtrList::AddTail', 'at', 1)
    m.add_stub({'name': 'CProjectile::DecodeProjectile', 'kind': 'code',
                'addr': addrs['dec_' + side], 'conv': 'cdecl',
                'nargs': 3, 'pop': 0, 'arg_masks': [0xFFFF, None, 0xFF],
                'rets': [CHILD1]})
    m.add_stub({'name': 'CGameEffect::Copy', 'kind': 'code',
                'addr': COPYSTUB, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'rets': [COPIES + i * COPY_STRIDE for i in range(n_eff)]})
    m.add_stub({'name': 'CProjectile::Fire (child)', 'kind': 'code',
                'addr': FIRESTUB, 'conv': 'thiscall', 'nargs': 7,
                'pop': 0x1C,
                'arg_masks': [None, None, None, None, None, None, None,
                              0xFFFF],
                'default': {'ret': 0}})
    m.add_stub({'name': 'delete this', 'kind': 'code',
                'addr': DELSTUB, 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': 0}})
    m.add_watch({'name': 'CResRef::op=(CResRef const&)', 'conv': 'thiscall',
                 'nargs': 2, 'addr': addrs['asn_ref_' + side],
                 'arg_masks': [0, None, 0]})
    m.add_watch({'name': 'CResRef::op=(char const*)', 'conv': 'thiscall',
                 'nargs': 2, 'addr': addrs['asn_pch_' + side],
                 'arg_masks': [0, None, 0]})

    # final probe at the function's own ret (waiver 2)
    probe = {'k': 0, 'done': False}

    def rec(val):
        a = this + PROBE_OFF + 4 * probe['k']
        m.uc.mem_write(a, struct.pack('<I', val & 0xFFFFFFFF))
        m._rec_write(a, 4, val & 0xFFFFFFFF)
        probe['k'] += 1

    def rd(uc, a, n):
        return int.from_bytes(bytes(uc.mem_read(a, n)), 'little')

    ret_slot = ESP0 - 4 * len(ARG_NAMES) - 4

    def on_ret(uc, access, a, sz, val, _ud):
        from unicorn.x86_const import UC_X86_REG_EIP
        if probe['done']:
            return
        op = bytes(uc.mem_read(uc.reg_read(UC_X86_REG_EIP), 1))[0]
        if op not in (0xC3, 0xC2):
            return
        probe['done'] = True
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
    # Add fails: effects already copied, deleting dtor, nothing else
    's01-add-fail': dict(add_ret=2, neff=1, fire='ABC'),
    # no fire sound: Stop only, then the launch tail
    's02-no-sound': dict(fire='', stored='ZZZ'),
    # stored == fire: no reload, channel on the OLD m_pArea, Play
    's03-same-ref': dict(fire='ABCD', stored='ABCD', posx=-1, posy=-2),
    # loop flag + lookup hit: Request, op=(CResRef&), SetLoopingFlag
    's04-hit-loop': dict(fire='NEWREF', stored='OLDREF', gres_ret=H,
                         loop=1, neff=2, height=-5, ntype=0x8005),
    # lookup miss: pRes 0, stored cleared through op=(char const*)
    's05-miss': dict(fire='NEWREF', stored='OLDREF', neff=1,
                     child=0xFFFF, shots=0, interval=0xFFFF),
    # release arm: live pRes + bLoading + stored -> CancelRequest
    's06-release-hit': dict(fire='NEWREF', stored='OLDREF', pres=H2,
                            bload=1, gres_ret=H, tpos=(-32768, 32767),
                            source=-1, target=-1),
}
