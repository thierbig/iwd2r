"""0x588300 CInfButtonArray::sub_588300(BYTE buttonNum, CButtonData& buttonData)
-- static cdecl; copy the group leader's weapon button record.

Gate: game = g_pBaldurChitin->m_pObjectGame; group count 0 -> return with
no calls.  Else GetGroupList -> first id, delete[], GetShare loop (SHARED
0x04 / DENIED 0x05 retried); non-SUCCESS -> return with no release.  On
SUCCESS calls pSprite->GetWeaponButton(buttonNum, buttonData) then
ReleaseShare.  Fixture/waivers shared in tools/emu/needstate_btn.py.
"""

from needstate_btn import common_extra, setup, stub_group_list, stub_array, RECORD

CASE = {
    'name': 'CInfButtonArray::sub_588300',
    'short': 'BtnArray::sub_588300',
    'exe': 0x588300,
    'ours': ('map', '?sub_588300@CInfButtonArray@@SAXEAAVCButtonData@@@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': RECORD,
    'members': (),
    'field_mapped': False,
    'extra': dict(common_extra(),
                  gw_orig=0x714130,
                  gw_ours=('map', '?GetWeaponButton@CGameSprite@@QAEXEAAVCButtonData@@@Z')),
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    import struct
    m, env = setup(side, pe, addrs, inp, conv='cdecl',
                   args=[('buttonNum', 4, 'val'), ('buttonData', None, 'ref')])
    bdata = env['bdata']
    m.set_arg('buttonNum', 0, struct.pack('<I', inp.get('btn', 0)))
    # the reference arg is the bdata block itself (already planted)
    stub_group_list(m, side, addrs, env)
    stub_array(m, side, addrs, env, inp)
    m.add_stub({'name': 'CGameSprite::GetWeaponButton', 'kind': 'code',
                'addr': addrs['gw_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [None, 0xFF, None],
                'default': {'ret': 0}})
    return m


SETS = {
    'gate-closed': dict(count=0, btn=0),
    'success-0': dict(count=1, id=0x11, btn=0),
    'success-7': dict(count=6, id=0x1234, btn=7),
    'share-fail': dict(count=1, rc=1, btn=2),
    'retry-shared': dict(count=1, rcs=[4, 0], btn=1),
    'retry-denied': dict(count=1, rcs=[4, 5, 0], btn=3),
}
