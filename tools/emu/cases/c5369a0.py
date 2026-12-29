"""0x5369A0 CProjectile84DA4C::Fire (the cow of SPWI299) -- it enters the area
over the target at the height of the view, plays its fire sound and stores the
exact position (ours src/CProjectile.cpp:3666, evidence
docs/evidence/5369A0.md).  void, ret 0x1c.

Second read 2026-12-29, exe 0x5369A0-0x536D3A against the source, with the
inlined CProjectile::PlaySound (0x536BC0-0x536CDF against src/CProjectile.cpp:3225)
and CResHelper::SetResRef (0x536BF7-0x536CB3 against src/CRes.h:93): same stores,
calls and branches, no src change.  The fire sound is "" in the first four sets,
so nothing of the sound ran there: the sound* sets give m_fireSoundRef a resref
and let the body of PlaySound run against stubbed CSound methods (the receiver
is checked against m_sound); SetResRef's code is real on both sides (the two
dword compare, CancelRequest on pRes && cResRef != "" && bLoading, GetResObject
(resref, 4, 1), pRes = NULL and cResRef = "" when it finds nothing, Request and
bLoading = TRUE when it does).  add-fail takes the delete-this end.

Not tested: the FX rectangle the original works out for the target (GetDeny
retry loop 0x536A20-0x536A58, CalculateFxRect 0x536A85-0x536A94, ReleaseDeny,
the constants 0x536ABE-0x536AE7) -- ours leaves it out on purpose (NOTE at
src/CProjectile.cpp:3667), so GetDeny / ReleaseDeny / CalculateFxRect are not
compared; the DEVIATION view without the camera zoom (CopyRect is a stub that
hands both sides the planted rect); the bodies of the object array, AddToArea,
CSound, CRes::CancelRequest / Request and CDimm::GetResObject (stubs); the assert
behind a NULL animation (0x536A6C, noreturn).
"""
import struct

import projectile_model as pm

CASE = {
    'name': 'CProjectile84DA4C::Fire',
    'short': 'start over the target at the height of the view',
    'exe': 0x5369A0,
    'ours': ('map', '?Fire@CProjectile84DA4C@@UAEXPAVCGameArea@@HHVCPoint@@HF@Z'),
    'convention': 'thiscall',
    'this_class': 'CProjectile84DA4C',
    'this_size': pm.THIS_SIZE,
    'members': ('m_pArea', 'm_sourceId', 'm_targetId', 'm_id', 'm_posExactX', 'm_posExactY', 'm_targetPos',
                'm_nDirection', 'm_fireSoundRef', 'm_sound', 'm_loopFireSound'),
    'field_mapped': True,
    'extra': {
        **pm.extra('GetShare', 'ReleaseShare', 'GetDeny', 'ReleaseDeny', 'Add', 'AddToArea'),
        'CopyRect_orig': 0x8474D8,
        'SoundStop_orig': 0x7AA910,
        'SoundStop_ours': ('map', '?Stop@CSound@@QAEHXZ'),
        'SoundLoop_orig': 0x7AA690, 'SoundLoop_ours': ('map', '?SetLoopingFlag@CSound@@QAEHH@Z'),
        'SoundForget_orig': 0x7A8F60, 'SoundForget_ours': ('map', '?SetFireForget@CSound@@QAEHH@Z'),
        'SoundChannel_orig': 0x7AA4B0, 'SoundChannel_ours': ('map', '?SetChannel@CSound@@QAEHHI@Z'),
        'SoundPlay_orig': 0x7A9DB0, 'SoundPlay_ours': ('map', '?Play@CSound@@QAEHHHHH@Z'),
        'cancel_orig': 0x77E370, 'cancel_ours': ('map', '?CancelRequest@CRes@@QAEHXZ'),
        'request_orig': 0x77E610, 'request_ours': ('map', '?Request@CRes@@QAEHXZ'),
        'getres_orig': 0x786DF0,
        'getres_ours': ('map', '?GetResObject@CDimm@@QAEPAVCRes@@ABVCResRef@@GH@Z'),
        'gchitin_orig': 0x8CF6D8, 'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
    'returns': 'void',
}

W = dict(kind=pm.SPRITE, pos=(700, 650), view=(10, 20, 650, 453), rc=(), add=pm.SUCCESS)
# snd: m_fireSoundRef; cur / pres / bload: what m_sound holds before the call
# (its resref, its CRes, bLoading); get: what CDimm::GetResObject hands out
S = dict(W, snd=(0x3157454E, 0), loop=1, ppos=(701, 652), cur=(0x3157454E, 0), pres='p_old', bload=1,
         get='p_new')
SETS = {
    'sprite': W,
    'static': dict(W, kind=pm.STATIC, pos=(33, 44)),
    'negative': dict(W, pos=(-70, -65)),
    'gone': dict(W, rc=(pm.BAD,)),
    # Add fails: the scalar deleting destructor ends it, nothing enters the area
    'add-fail': dict(W, add=pm.BAD),
    # the sound already holds the fire sound (looped): SetResRef's body is skipped
    'sound-same': S,
    # not a looped fire sound: SetLoopingFlag is not called
    'sound-noloop': dict(S, loop=0),
    # a fresh sound: GetResObject -> cResRef = fire sound -> Request(new)
    'sound-fresh': dict(S, snd=(0x31444C4F, 0x57504953), loop=0, cur=(0, 0), pres='zero', bload=0),
    # another sound is loading: CancelRequest(old) -> GetResObject -> Request(new)
    'sound-reload': dict(S, snd=(0x32444C4F, 0), cur=(0x33444C4F, 0)),
    # GetResObject finds nothing: CancelRequest(old), then pRes = NULL and resRef ""
    'sound-nosuch': dict(S, snd=(0x32444C4F, 0), cur=(0x33444C4F, 0), get='zero'),
}


def sound(k, side, inp, pe, area):
    """m_fireSoundRef / m_loopFireSound are set and m_sound starts on the resref
    `cur`, the CRes `pres`, bLoading `bload`; GetResObject answers `get`.  Stubbed on both sides: the CSound
    methods (DirectSound would deref) and CRes::CancelRequest / Request; the
    CSound methods get the receiver checked against m_sound.  SetResRef's code
    (CResHelper, CResRef operator== / operator=) is real on both sides."""
    import layout
    from pathlib import Path
    k.set('m_fireSoundRef', 'II', *inp['snd'])
    k.set('m_loopFireSound', 'I', inp['loop'])
    k.w32(k.this + k.at('CGameObject', 'm_pos', 6), *inp['ppos'])
    p_old, p_new = k.res                            # the fake CResWave blocks
    pres = {'p_old': p_old, 'p_new': p_new, 'zero': 0}[inp['pres']]
    if side == 'orig':
        bload, pres_off, crr = 0xF2, 0xF6, 0xFA       # bLoading / pRes / cResRef of the CSound at +0xEE
    else:
        pdb = Path(pe.path).with_suffix('.pdb')
        nest = lambda n: layout.nested_offset(pdb, 'CProjectile', ('m_sound', n), sizeof=402)
        assert k.off['m_sound'] == layout.nested_offset(pdb, 'CProjectile', ('m_sound',), sizeof=402)
        bload, pres_off, crr = nest('bLoading'), nest('pRes'), nest('cResRef')
    k.w32(k.this + bload, inp['bload'])
    k.w32(k.this + pres_off, pres)
    k.w32(k.this + crr, *inp['cur'])
    chitin = k.alloc(0x600)                           # fake CChitin, m_cDimm at +0x542 (both sides)
    k.w32(k.addrs['gchitin_' + side], chitin)

    def snd(key, nargs, lane):
        k.m.add_stub({'name': key, 'kind': 'code', 'addr': k.addrs[key + '_' + side], 'conv': 'thiscall',
                      'nargs': nargs, 'pop': 4 * nargs, 'action': lambda m, a: (0, lane(m, a))})

    is_snd = lambda a: k.is_member(a[0], 'm_sound')
    snd('SoundLoop', 1, lambda m, a: [is_snd(a), pm._s32(a[1])])
    snd('SoundForget', 1, lambda m, a: [is_snd(a), pm._s32(a[1])])
    snd('SoundChannel', 2, lambda m, a: [is_snd(a), pm._s32(a[1]), a[2] == area])
    snd('SoundPlay', 4, lambda m, a: [is_snd(a)] + [pm._s32(v) for v in a[1:]])
    which = lambda p: 'p_old' if p == p_old else 'p_new' if p == p_new else 'zero' if p == 0 else hex(p)
    for key in ('cancel', 'request'):
        k.m.add_stub({'name': key, 'kind': 'code', 'addr': k.addrs[key + '_' + side], 'conv': 'thiscall',
                      'nargs': 0, 'pop': 0, 'action': lambda m, a, key=key: (0, [key, which(a[0])])})

    def getres(m, a):
        ref = struct.unpack('<II', m.uc.mem_read(a[1], 8))
        return {'p_new': p_new, 'zero': 0}[inp['get']], [a[0] == chitin + 0x542, list(ref),
                                                         pm._s32(a[2]), pm._s32(a[3])]
    k.m.add_stub({'name': 'getres', 'kind': 'code', 'addr': k.addrs['getres_' + side], 'conv': 'thiscall',
                  'nargs': 3, 'pop': 12, 'action': getres})


def build(side, inp, pe, addrs, ctx):
    k = pm.Kit(CASE, side, pe, addrs, ctx, [
        ('pArea', 0), ('source', 3), ('target', 4), ('x', 1), ('y', 2), ('nHeight', 5), ('nType', 6)])
    k.res = (k.alloc(0x40), k.alloc(0x40)) if 'snd' in inp else (0, 0)   # fake CResWave blocks
    area = k.alloc(0x600)                     # (first, so that they sit at the same address on both sides)
    k.w32(k.m.arg_blocks[0][1], area)
    view = 0x514 if side == 'orig' else (k.offs('CGameArea')['m_cInfinity'] + k.offs('CInfinity')['rViewPort'])
    k.w32(area + view, *inp['view'])
    target = k.object(4, inp['kind'], inp['pos'], size=0x5100 if side == 'orig' else 0x80)
    if side == 'orig':
        anim = k.alloc(0x10)
        k.w32(anim, k.vtable({4: ('CalculateFxRect', 3, k._helper)}))
        k.w32(target + 0x50F0, anim)
        k.m.add_stub({'name': 'CopyRect', 'kind': 'iat', 'addr': addrs['CopyRect_orig'], 'conv': 'stdcall',
                      'nargs': 2, 'pop': 8, 'action': lambda m, a: (
                          m.uc.mem_write(a[0], bytes(m.uc.mem_read(a[1], 16))) or 1, None)})
    k.rcs = {4: list(inp['rc'])}
    k.set('m_nDirection', 'h', 9)
    if inp['add'] != pm.SUCCESS:
        k.vcall(0x0, 'ScalarDeletingDtor', 1)
    if 'snd' in inp:
        sound(k, side, inp, pe, area)

    def add(m, a):
        k.w32(a[1], 0x1234)
        return inp['add'], [k.is_member(a[1], 'm_id'), a[2] == k.this]

    def deny(m, a):
        k._get(a)
        return pm.SUCCESS, None

    k.stubs('GetShare', 'ReleaseShare', 'GetDeny', 'ReleaseDeny', 'Add', 'AddToArea',
            GetDeny=deny, ReleaseDeny=k._helper, Add=add, ReleaseShare=k._release_once,
            AddToArea=lambda m, a: (0, [a[1] == area, k.point(a[2]), a[3], a[4] & 0xFF]))
    k.m.add_stub({'name': 'SoundStop', 'kind': 'code', 'addr': addrs['SoundStop_' + side], 'conv': 'thiscall',
                  'nargs': 0, 'pop': 0, 'action': lambda m, a: (1, [k.is_member(a[0], 'm_sound')])})
    return k.m
