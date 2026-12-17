"""0x5884B0 CInfButtonArray::sub_5884B0(CButtonData*, BOOL) -- static cdecl.

Gate game/group count 0 -> FALSE no calls.  Else GetGroupLeader id,
GetDeny loop (SHARED/DENIED retried), non-SUCCESS -> FALSE no release.
SUCCESS copies the 0x3C-byte button record by value and calls
CGameSprite::ReadyOffInternalList(record, bFlag == FALSE), then
ReleaseDeny, returns TRUE.
"""

from needstate_btn import common_extra, setup, stub_group_list, stub_array, RECORD

CASE = {
    'name': 'CInfButtonArray::sub_5884B0',
    'short': 'BtnArray::sub_5884B0',
    'exe': 0x5884B0,
    'ours': ('map', '?sub_5884B0@CInfButtonArray@@SAEPAVCButtonData@@H@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': RECORD,
    'members': (),
    'field_mapped': False,
    'extra': dict(common_extra(),
                  rdi_orig=0x719CA0,
                  rdi_ours=('map', '?ReadyOffInternalList@CGameSprite@@QAEXVCButtonData@@E@Z')),
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    import struct
    m, env = setup(side, pe, addrs, inp, conv='cdecl',
                   args=[('pButtonData', None, 'ref'), ('bFlag', 4, 'val')])
    m.set_arg('bFlag', 0, struct.pack('<i', inp.get('flag', 0)))
    stub_group_list(m, side, addrs, env, leader_id=inp.get('id', 0x2A))
    stub_array(m, side, addrs, env, inp, deny=True)
    # by-value CButtonData (0x3C bytes = 15 dwords) + BYTE (4 bytes)
    m.add_stub({'name': 'CGameSprite::ReadyOffInternalList', 'kind': 'code',
                'addr': addrs['rdi_' + side], 'conv': 'thiscall',
                'nargs': 16, 'pop': 0x40,
                'arg_masks': [None] + [None] * 15 + [0xFF],
                'default': {'ret': 0}})
    return m


SETS = {
    'gate-closed': dict(count=0, flag=0),
    'success-flag0': dict(count=1, id=0x11, flag=0),
    'success-flag1': dict(count=3, id=0x22, flag=1),
    'deny-fail': dict(count=1, rc=1, flag=0),
    'retry-shared': dict(count=1, rcs=[4, 0], flag=1),
    'retry-denied': dict(count=1, rcs=[4, 5, 0], flag=0),
}
