"""0x5369A0 CProjectile84DA4C::Fire (the cow of SPWI299): it enters the area
over the target at the height of the view, plays its sound and stores the exact
position. The FX rectangle the original computes for a sprite is dead there
(ours leaves it out): GetDeny, CalculateFxRect and ReleaseDeny are not compared.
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
    },
    'returns': 'void',
}

W = dict(kind=pm.SPRITE, pos=(700, 650), view=(10, 20, 650, 453), rc=(), add=pm.SUCCESS)
SETS = {
    'sprite': W,
    'static': dict(W, kind=pm.STATIC, pos=(33, 44)),
    'negative': dict(W, pos=(-70, -65)),
    'gone': dict(W, rc=(pm.BAD,)),
}


def build(side, inp, pe, addrs, ctx):
    k = pm.Kit(CASE, side, pe, addrs, ctx, [
        ('pArea', 0), ('source', 3), ('target', 4), ('x', 1), ('y', 2), ('nHeight', 5), ('nType', 6)])
    area = k.alloc(0x600)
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
