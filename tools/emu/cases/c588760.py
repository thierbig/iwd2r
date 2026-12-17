"""0x588760 CInfButtonArray::sub_588760(CButtonData*, BOOL) -- static cdecl.

Same shape as 0x5884B0 but calls CGameSprite::sub_71A550(record, bFlag ==
FALSE) under GetDeny.
"""

from needstate_btn import common_extra, setup, stub_group_list, stub_array, RECORD

CASE = {
    'name': 'CInfButtonArray::sub_588760',
    'short': 'BtnArray::sub_588760',
    'exe': 0x588760,
    'ours': ('map', '?sub_588760@CInfButtonArray@@SAEPAVCButtonData@@H@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': RECORD,
    'members': (),
    'field_mapped': False,
    'extra': dict(common_extra(),
                  ia_orig=0x71A550,
                  ia_ours=('map', '?sub_71A550@CGameSprite@@QAEXVCButtonData@@E@Z')),
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    import struct
    m, env = setup(side, pe, addrs, inp, conv='cdecl',
                   args=[('pButtonData', None, 'ref'), ('bFlag', 4, 'val')])
    m.set_arg('bFlag', 0, struct.pack('<i', inp.get('flag', 0)))
    stub_group_list(m, side, addrs, env, leader_id=inp.get('id', 0x2A))
    stub_array(m, side, addrs, env, inp, deny=True)
    m.add_stub({'name': 'CGameSprite::sub_71A550', 'kind': 'code',
                'addr': addrs['ia_' + side], 'conv': 'thiscall',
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
