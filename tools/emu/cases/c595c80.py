"""0x595C80 CInfButtonArray::sub_595C80() -- static, returns whether the
group's first member is a bard.

Gate game/group count 0 -> FALSE no calls.  Else GetGroupList -> id,
delete[], GetShare loop (retry SHARED/DENIED).  Non-SUCCESS -> FALSE no
release.  SUCCESS: gets the sprite's AI type (virtual vtable+0x10), calls
CAIObjectType::IsClassValid(C_BARD=2), ReleaseShare, returns the result.
"""

from needstate_btn import (common_extra, setup, stub_group_list, stub_array,
                           RECORD)

CASE = {
    'name': 'CInfButtonArray::sub_595C80',
    'short': 'BtnArray::sub_595C80',
    'exe': 0x595C80,
    'ours': ('map', '?sub_595C80@CInfButtonArray@@SAHXZ'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': dict(common_extra(),
                  gait_ours=('map', '?GetAIType@CGameObject@@UAEABVCAIObjectType@@XZ'),
                  icv_orig=0x40D7E0,
                  icv_ours=('map', '?IsClassValid@CAIObjectType@@QBEHE@Z')),
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import STUB_PAGE, blk_alloc
    m, env = setup(side, pe, addrs, inp, conv='cdecl', args=[])
    stub_group_list(m, side, addrs, env)
    stub_array(m, side, addrs, env, inp)
    vtab = blk_alloc(0x40)
    aiobj = blk_alloc(8)
    gait_addr = STUB_PAGE + 0x200 if side == 'orig' else addrs['gait_ours']
    m.uc.mem_write(env['sprite'], __import__('struct').pack('<I', vtab))
    m.uc.mem_write(vtab + 0x10, __import__('struct').pack('<I', gait_addr))
    m.add_stub({'name': 'CGameObject::GetAIType', 'kind': 'code',
                'addr': gait_addr, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': aiobj}})
    m.add_stub({'name': 'CAIObjectType::IsClassValid', 'kind': 'code',
                'addr': addrs['icv_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, 0xFF],
                'default': {'ret': inp.get('valid', 1)}})
    return m


SETS = {
    'gate-closed': dict(count=0),
    'bard-yes': dict(count=1, id=0x11, valid=1),
    'not-bard': dict(count=3, id=0x22, valid=0),
    'share-fail': dict(count=1, rc=1, valid=1),
    'retry-shared': dict(count=1, rcs=[4, 0], valid=1),
    'retry-denied': dict(count=1, rcs=[4, 5, 0], valid=0),
}
