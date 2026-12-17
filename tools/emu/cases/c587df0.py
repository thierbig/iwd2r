"""0x587DF0 CButtonArray_GetFeatQuickButtons(const CResRef&) -- static.

exe returns the sprite's quick button list for the feat states SPIN275
(power attack, feat 0x2f) or SPIN276 (expertise, feat 0x13): gate on group
count, GetShare loop, compare the 8-byte resref, sub_763150(feat) gate,
sub_546B60 giving the capped level (unsigned clamp to dword_85BCB4=5),
sub_717FC0(resref, min(level,5)+1), ReleaseShare.  Our port matches the
shape (src/CInfButtonArray.cpp sub_587DF0).
"""

import struct
from needstate_btn import common_extra, setup, stub_group_list, stub_array

CASE = {
    'name': 'CButtonArray_GetFeatQuickButtons',
    'short': 'BtnArray::GetFeatQuickButtons',
    'exe': 0x587DF0,
    'ours': ('map', '?sub_587DF0@CInfButtonArray@@SAPAVCGameButtonList@@ABVCResRef@@@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': dict(common_extra(),
                  feat_orig=0x763150,
                  feat_ours=('map', '?sub_763150@CGameSprite@@QAEHI@Z'),
                  rt_orig=0x546B60,
                  rt_ours=('map', '?sub_546B60@CRuleTables@@QBEXPAVCGameSprite@@AAH11H@Z'),
                  list_orig=0x717FC0,
                  list_ours=('map', '?sub_717FC0@CGameSprite@@QAEPAVCGameButtonList@@ABVCResRef@@I@Z')),
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    m, env = setup(side, pe, addrs, inp, conv='cdecl',
                   args=[('pResRef', 8, 'ref')])
    raw = inp.get('res', b'SPIN275\0')[:8].ljust(8, b'\0')
    m.set_arg('pResRef', 0, raw)
    stub_group_list(m, side, addrs, env)
    stub_array(m, side, addrs, env, inp)
    lv = inp.get('level', 3)
    m.add_stub({'name': 'CGameSprite::sub_763150', 'kind': 'code',
                'addr': addrs['feat_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, None],
                'default': {'ret': inp.get('has_feat', 1)}})
    m.add_stub({'name': 'CRuleTables::sub_546B60', 'kind': 'code',
                'addr': addrs['rt_' + side], 'conv': 'thiscall',
                'nargs': 5, 'pop': 20,
                'arg_masks': [0, None, 0, 0, 0, None],
                'default': {'ret': 0,
                            'writes': [(1, [lv]), (2, [lv]), (3, [lv])]}})
    m.add_stub({'name': 'CGameSprite::sub_717FC0', 'kind': 'code',
                'addr': addrs['list_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'arg_masks': [None, None, None],
                'arg_cstr': [None, True, None],
                'default': {'ret': 0x1234}})
    return m


SETS = {
    'gate-closed': dict(count=0, res=b'SPIN275\0', level=3),
    'spin275-lv3': dict(count=1, id=0x11, res=b'SPIN275\0', level=3,
                        has_feat=1),
    'spin276-lv0': dict(count=1, id=0x12, res=b'SPIN276\0', level=0,
                        has_feat=1),
    'spin276-lv5': dict(count=1, id=0x13, res=b'SPIN276\0', level=5,
                        has_feat=1),
    'spin275-lv9-clamp': dict(count=1, res=b'SPIN275\0', level=9,
                              has_feat=1),
    'spin275-lv-neg': dict(count=1, res=b'SPIN275\0', level=-1,
                           has_feat=1),
    'feat-missing': dict(count=1, res=b'SPIN275\0', level=3, has_feat=0),
    'other-res': dict(count=1, res=b'SPIN001\0', level=3, has_feat=1),
    'share-fail': dict(count=1, rc=1, res=b'SPIN275\0', level=3),
    'retry-shared': dict(count=1, rcs=[4, 0], res=b'SPIN276\0', level=2),
}
