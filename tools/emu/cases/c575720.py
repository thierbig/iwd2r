"""0x575720 CProjectilePortalAnimFlip::AIUpdate: one update after landing swaps
the sequences 0-3 and 4-7 of every static 1105MS1 in range, plays five gate
hits (spell hit 0x47, message type 0x1047) at fixed points, and removes itself.
A static object that is gone ends the update early, without the gate hits.

Sets: nothing-near, portal-0 .. portal-7 (each of the eight sequences, as the
object behind the second range call), mixed (a match in each list, 1105MS2,
an empty name, the lowercase 1105ms1 and the eight-character 1105MS1X: no
SequenceSet), not-static, gone, travelling, land, time-stop, time-stop-own,
wide-radius (0xFFFF goes out zero-extended), no-memory ('new' hands out NULL:
no message is built, the five fires and RemoveSelf still happen) and
sequence-8 (both sides stop in UtilAssert).

The two range calls are compared with the full radius slot, the same list
address and the projectile's own m_pArea (+0xEA); the fires with the base
member CGameObject::m_pArea (+0x12), planted differently.  Every argument is
compared at full width.

sequence-8 compares the stop only ( UtilAssert(FALSE) on both sides ): the
expression is compared as text, the file name and the line number are each
build's own and masked.  Not compared: the list constructor and destructor
(out-of-line in the original, inlined in ours).  Not tested: the bodies of
the callees, the CString / CResRef code the original runs for the name."""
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
        'assert_orig': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    },
    'returns': 'void',
}

W = dict(ts=(0, 0), exploded=1, travels=1, front=(), back=(), names={}, seq={}, kind={}, gone=(), radius=2000,
         memory=1)
SETS = {
    'nothing-near': W,
    **{f'portal-{i}': dict(W, back=(8,), names={8: b'1105MS1'}, seq={8: i}) for i in range(8)},
    'mixed': dict(W, front=(5, 6, 9, 10), back=(7, 8),
                  names={5: b'1105MS1', 6: b'1105MS2', 7: b'', 8: b'1105MS1', 9: b'1105ms1', 10: b'1105MS1X'},
                  seq={5: 1, 6: 2, 7: 3, 8: 6, 9: 2, 10: 7}),
    'not-static': dict(W, front=(5,), kind={5: pm.AREA_AI}),
    'gone': dict(W, front=(5, 6), names={6: b'1105MS1'}, seq={6: 1}, gone=(5,)),
    'travelling': dict(W, exploded=0),
    'land': dict(W, exploded=0, travels=0),
    'time-stop': dict(W, ts=(1, 99)),
    'time-stop-own': dict(W, ts=(1, 0x55)),
    'wide-radius': dict(W, back=(8,), names={8: b'1105MS1'}, seq={8: 3}, radius=0xFFFF),
    'no-memory': dict(W, memory=0),
    'sequence-8': dict(W, back=(8,), names={8: b'1105MS1'}, seq={8: 8}),
}


def build(side, inp, pe, addrs, ctx):
    k = pm.Kit(CASE, side, pe, addrs, ctx)
    lib = lib_model.Lib(k.m, side, addrs)
    k.time_stop(*inp['ts'])
    k.set('m_pos', 'ii', 100, 200)
    k.set('m_id', 'i', 0x55)
    k.set('m_targetPos', 'ii', 300, 400)
    k.set('m_pArea', 'I', 0x4000)             # CProjectile::m_pArea: the range calls
    k.w32(k.this + k.at('CGameObject', 'm_pArea', 0x12), 0x5000)   # the base member: the fires
    k.set('m_posVertList', 'I', 0x777)
    k.set('m_nRadius', 'H', inp['radius'])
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
    k.w32(projectile, k.vtable({0x6C: ('GateFire', 7, lambda m, a: (0, [a[1], a[2], a[3], (a[4], a[5]), a[6], a[7]]))}))

    def resref(m, a):
        lib.put(a[1], bytes(m.uc.mem_read(a[0], 8)).split(b'\0')[0])
        return a[1], None

    # got: the block 'new' handed out this round, compared raw at the
    # constructor and at AddMessage.  seen: the list address of the first
    # range call, which the second call has to pass too.
    got, seen = {}, {}

    def new_msg(m, a):
        p = m._bump(a[0]) if inp['memory'] else 0
        if p:
            m.uc.mem_write(p, b'\0' * a[0])
        got['msg'] = p
        return p, None

    def same(p):
        return seen.setdefault('list', p) == p

    def in_front(m, a):
        k.append(a[6], k.front)
        return 0, [a[0], a[1], k.is_member(a[2], 'm_pos') and k.point(a[2]), k.is_member(a[3], 'm_targetType'),
                   a[4], k.is_member(a[5], 'm_terrainTable'), same(a[6]), a[7], a[8]]

    def in_back(m, a):
        k.append(a[5], k.back)
        return 0, [a[0], k.is_member(a[1], 'm_pos') and k.point(a[1]), k.is_member(a[2], 'm_targetType'), a[3],
                   k.is_member(a[4], 'm_terrainTable'), same(a[5]), a[6], a[7], a[8]]

    k.m.add_stub({'name': 'GetResRefStr', 'kind': 'code', 'addr': addrs['GetResRefStr_' + side],
                  'conv': 'thiscall', 'nargs': 1, 'pop': 4, 'action': resref})
    k.m.add_stub({'name': 'UtilAssert', 'kind': 'code', 'addr': addrs['assert_' + side], 'conv': 'cdecl', 'nargs': 4,
                  'pop': 0, 'noreturn': True, 'arg_masks': [0, 0, 0xFFFFFFFF, 0xFFFFFFFF], 'arg_cstr': [False, False, True, False]})
    k.vcall(0x70, 'OnArrival')
    k.vcall(0x74, 'RemoveSelf')
    k.stubs('GetAllInRange', 'GetAllInRangeBack', 'GetShare', 'ReleaseShare', 'SequenceSet', 'SpellHit',
            'FireMessage', 'AddMessage', 'new',
            GetAllInRange=in_front, GetAllInRangeBack=in_back, new=new_msg,
            SequenceSet=lambda m, a: (1, [statics.get(a[0]), a[1]]),
            SpellHit=lambda m, a: (projectile, [a[0], a[1], a[2]]),
            FireMessage=lambda m, a: (a[0], [a[0] == got['msg'], a[1], a[2], k.point(a[3]), a[4], a[5], a[6], a[7]]),
            AddMessage=lambda m, a: (0, [a[1] == got['msg'], a[2]]))
    return k.m
