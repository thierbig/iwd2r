"""0x575720 CProjectilePortalAnimFlip::AIUpdate: one update after landing swaps
the sequences 0-3 and 4-7 of every static 1105MS1 in range, plays five gate
hits (spell hit 0x47, message type 0x1047) at fixed points, and removes itself.
A static object that is gone ends the update early, without the gate hits.

An out-of-range sequence stops in the original's UtilAssert; not driven."""
import struct

import lib_model
import projectile_model as pm

CASE = {
    'name': 'CProjectilePortalAnimFlip::AIUpdate',
    'short': 'swap the portal cells, five gate hits, gone',
    'exe': 0x575720,
    'ours': ('map', '?AIUpdate@CProjectilePortalAnimFlip@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CProjectilePortalAnimFlip',
    'this_size': pm.THIS_SIZE,
    'members': ('m_pos', 'm_id', 'm_targetPos', 'm_pArea', 'm_posVertList', 'm_targetType', 'm_nRadius',
                'm_terrainTable', 'm_bExploded', 'm_bTravels'),
    'field_mapped': True,
    'extra': {
        **pm.extra('GetAllInRange', 'GetAllInRangeBack', 'GetShare', 'ReleaseShare', 'SequenceSet',
                   'SpellHit', 'FireMessage', 'AddMessage'),
        **lib_model.extra('cstring'),
        'GetResRefStr_orig': 0x78AA30,
        'GetResRefStr_ours': ('map', '?GetResRefStr@CResRef@@QBE?AVCString@@XZ'),
    },
    'returns': 'void',
}

W = dict(ts=(0, 0), exploded=1, travels=1, front=(), back=(), names={}, seq={}, kind={}, gone=())
SETS = {
    'nothing-near': W,
    **{f'portal-{i}': dict(W, back=(8,), names={8: b'1105MS1'}, seq={8: i}) for i in range(8)},
    'mixed': dict(W, front=(5, 6), back=(7, 8), names={5: b'1105MS1', 6: b'1105MS2', 7: b'', 8: b'1105MS1'},
                  seq={5: 1, 6: 2, 7: 3, 8: 6}),
    'not-static': dict(W, front=(5,), kind={5: pm.AREA_AI}),
    'gone': dict(W, front=(5, 6), names={6: b'1105MS1'}, seq={6: 1}, gone=(5,)),
    'travelling': dict(W, exploded=0),
    'land': dict(W, exploded=0, travels=0),
    'time-stop': dict(W, ts=(1, 99)),
    'time-stop-own': dict(W, ts=(1, 0x55)),
}


def build(side, inp, pe, addrs, ctx):
    k = pm.Kit(CASE, side, pe, addrs, ctx)
    lib = lib_model.Lib(k.m, side, addrs)
    k.time_stop(*inp['ts'])
    k.set('m_pos', 'ii', 100, 200)
    k.set('m_id', 'i', 0x55)
    k.set('m_targetPos', 'ii', 300, 400)
    k.set('m_pArea', 'I', 0x4000)
    k.set('m_posVertList', 'I', 0x777)
    k.set('m_nRadius', 'H', 2000)
    k.set('m_bExploded', 'I', inp['exploded'])
    k.set('m_bTravels', 'B', inp['travels'])
    k.front, k.back = inp['front'], inp['back']

    cell = k.at('CGameStatic', 'm_vidCell', 0xBA)
    ref = cell + (0xAC if side == 'orig' else k.offs('CVidCell')['cResRef'])
    seq = cell + k.at('CVidCell', 'm_nCurrentSequence', 0xC6)
    statics = {}
    for nid in inp['front'] + inp['back']:
        if nid in inp['gone']:
            continue
        obj = k.object(nid, inp['kind'].get(nid, pm.STATIC), size=0x220)
        k.m.uc.mem_write(obj + ref, inp['names'].get(nid, b'').ljust(8, b'\0'))
        k.m.uc.mem_write(obj + seq, struct.pack('<h', inp['seq'].get(nid, 0)))
        statics[obj + cell] = nid

    projectile = k.alloc(0x10)
    k.w32(projectile, k.vtable({0x6C: ('GateFire', 7, k._fire)}))

    def resref(m, a):
        lib.put(a[1], bytes(m.uc.mem_read(a[0], 8)).split(b'\0')[0])
        return a[1], None

    k.m.add_stub({'name': 'GetResRefStr', 'kind': 'code', 'addr': addrs['GetResRefStr_' + side],
                  'conv': 'thiscall', 'nargs': 1, 'pop': 4, 'action': resref})
    k.vcall(0x70, 'OnArrival')
    k.vcall(0x74, 'RemoveSelf')
    k.stubs('GetAllInRange', 'GetAllInRangeBack', 'GetShare', 'ReleaseShare', 'SequenceSet', 'SpellHit',
            'FireMessage', 'AddMessage',
            SequenceSet=lambda m, a: (1, [statics.get(a[0]), a[1] & 0xFFFF]),
            SpellHit=lambda m, a: (projectile, [a[0], a[1], a[2] & 0xFF]),
            FireMessage=lambda m, a: (a[0], [a[1] & 0xFFFF, a[2], k.point(a[3]), a[4], a[5], a[6], a[7] & 0xFF]),
            AddMessage=lambda m, a: (0, [a[2]]))
    return k.m
