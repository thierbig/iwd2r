"""0x5811B0 CProjectile8515DC::AIUpdate (item 00RING23's beam): ten ticks of
life; the beam follows its target and its source, turns the source, and counts
its segments again every tick.

A zero distance is not driven: the original then divides by the segment count 0.
The original has RemoveSelf inlined where the life is over, so its
RemoveFromArea stands for ours' RemoveSelf there."""
import projectile_model as pm

CASE = {
    'name': 'CProjectile8515DC::AIUpdate',
    'short': 'the beam between the source and the target',
    'exe': 0x5811B0,
    'ours': ('map', '?AIUpdate@CProjectile8515DC@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CProjectile8515DC',
    'this_size': pm.THIS_SIZE,
    'members': ('m_pos', 'm_posZ', 'm_id', 'm_sourceId', 'm_targetId', 'm_targetPos', 'm_speed', 'm_pArea',
                'm_animation', 'm_sound', 'm_nDirection', 'm_posExactX', 'm_posExactY', 'm_deltaX', 'm_deltaY',
                'm_lifeSpan', 'm_nSegments', 'm_deltaZ'),
    'field_mapped': True,
    'extra': {
        **pm.extra('GetShare', 'ReleaseShare', 'GetDeny', 'ReleaseDeny', 'GetSourcePosition', 'SetCoordinates',
                   'GameDelete'),
        'SpriteDirection_orig': 0x706D50,
        'SpriteDirection_ours': ('map', '?GetDirection@CGameSprite@@QAEFABVCPoint@@@Z'),
        'SpriteTurn_orig': 0x706C80,
        'SpriteTurn_ours': ('map', '?SetDirection@CGameSprite@@QAEXF@Z'),
        'Direction_orig': 0x52A480,
        'Direction_ours': ('map', '?GetDirection@CProjectile@@QAEFVCPoint@@@Z'),
        'Sequence_orig': 0x579860,
        'Sequence_ours': ('map', '?SetSequenceDirection@CProjectileSingleTarget@@QAEXPAVCVidCell@@@Z'),
    },
    'returns': 'void',
}

W = dict(ts=(0, 0), life=10, target=4, area=0x4000, at=(500, 400), frm=(100, 130), z=(7, 30), speed=36,
         kind=pm.SPRITE, gone=0, deny=())
SETS = {
    'beam': W,
    'beam-back': dict(W, at=(20, 40)),
    'beam-short': dict(W, at=(110, 130)),
    'beam-exact': dict(W, at=(172, 130)),
    'beam-negative': dict(W, at=(-300, -77), frm=(-20, 11)),
    'beam-far': dict(W, at=(4000, 3000)),
    'point': dict(W, target=-1),
    'from-object': dict(W, kind=pm.STATIC),
    'life-over': dict(W, life=0),
    'last-tick': dict(W, life=1),
    'target-gone': dict(W, gone=1),
    'target-elsewhere': dict(W, area=0x5000),
    'source-busy': dict(W, deny=(pm.SHARED, pm.SHARED, pm.SUCCESS)),
    'source-gone': dict(W, deny=(pm.BAD,)),
    'time-stop': dict(W, ts=(1, 99)),
    'time-stop-own': dict(W, ts=(1, 0x55)),
}


def build(side, inp, pe, addrs, ctx):
    k = pm.Kit(CASE, side, pe, addrs, ctx)
    k.time_stop(*inp['ts'])
    source = k.object(3, inp['kind'])
    if not inp['gone']:
        k.object(4, pos=inp['at'], area=inp['area'], posz=inp['z'][1])
    k.rcs = {3: list(inp['deny'])}
    k.source_pos = inp['frm']
    k.set('m_pos', 'ii', 1, 2)
    k.set('m_posZ', 'i', inp['z'][0])
    k.set('m_id', 'i', 0x55)
    k.set('m_sourceId', 'i', 3)
    k.set('m_targetId', 'i', inp['target'])
    k.set('m_targetPos', 'ii', 640, 480)
    k.set('m_speed', 'h', inp['speed'])
    k.set('m_pArea', 'I', 0x4000)
    k.set('m_lifeSpan', 'B', inp['life'])
    k.set('m_deltaZ', 'i', 77)
    anim = k.alloc(0x10)
    k.w32(anim, k.vtable({0: ('FrameAdvance', 0, None)}))
    k.set('m_animation', 'I', anim)
    k.vcall(0x00, 'Destroy', 1, k._helper)
    k.vcall(0x74, 'RemoveSelf')
    if side == 'orig':
        k.vcall(0x48, 'RemoveSelf')
    k.stubs('GetShare', 'ReleaseShare', 'GetDeny', 'ReleaseDeny', 'GetSourcePosition', 'SetCoordinates',
            'GameDelete')

    def stub(name, nargs, action):
        k.m.add_stub({'name': name, 'kind': 'code', 'addr': addrs[name + '_' + side], 'conv': 'thiscall',
                      'nargs': nargs, 'pop': 4 * nargs, 'action': action})

    stub('SpriteDirection', 1, lambda m, a: (11, [a[0] == source, k.point(a[1])]))
    stub('SpriteTurn', 1, lambda m, a: (0, [a[0] == source, a[1] & 0xFFFF]))
    stub('Direction', 2, lambda m, a: (6, [a[0] == k.this, pm._s32(a[1]), pm._s32(a[2])]))
    stub('Sequence', 1, lambda m, a: (0, [a[0] == k.this, a[1]]))
    return k.m
