"""0x587C20 CButtonArray_GetQuickButtons(nIndex, nType, BYTE& nClass,
DWORD nDomain, BOOLEAN bItemUsages) -- static cdecl.

nType gate 1..6 (else NULL, no calls); group count gate; GetGroupList ->
id, delete[], GetShare loop; non-SUCCESS -> NULL no release.  SUCCESS
switch:
  1: bItemUsages ? GetItemUsages(nIndex, 1, -1) : sub_717250(0)
  2: (nClass == 3 && nDomain != 0) ? GetDomainQuickButtons(nClass,nDomain)
       : GetSpellQuickButtons(nClass)
  3: (!game->m_cOptions.m_bQuickItemMapping || bItemUsages) ?
       sub_716E80(0) : GetItemUsages(nIndex+15, 3, -1)
  4: GetInnateQuickButtons(); 5: GetInternalButtonList();
  6: GetSongsButtonList()
then ReleaseShare and return the list pointer.
"""

import struct
from pathlib import Path
from needstate_btn import common_extra, setup, stub_group_list, stub_array

CASE = {
    'name': 'CButtonArray_GetQuickButtons',
    'short': 'BtnArray::GetQuickButtons',
    'exe': 0x587C20,
    'ours': ('map', '?sub_587C20@CInfButtonArray@@SAPAVCGameButtonList@@HHAAEIE@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': dict(common_extra(),
                  gbu_orig=0x717850,
                  gbu_ours=('map', '?GetItemUsages@CGameSprite@@QAEPAVCGameButtonList@@FGF@Z'),
                  q250_orig=0x717250,
                  q250_ours=('map', '?sub_717250@CGameSprite@@QAEPAVCGameButtonList@@H@Z'),
                  gdq_orig=0x7155C0,
                  gdq_ours=('map', '?GetDomainQuickButtons@CGameSprite@@QAEPAVCGameButtonList@@ABEI@Z'),
                  gsq_orig=0x714F70,
                  gsq_ours=('map', '?GetSpellQuickButtons@CGameSprite@@QAEPAVCGameButtonList@@ABE@Z'),
                  q6e80_orig=0x716E80,
                  q6e80_ours=('map', '?sub_716E80@CGameSprite@@QAEPAVCGameButtonList@@H@Z'),
                  giq_orig=0x715BD0,
                  giq_ours=('map', '?GetInnateQuickButtons@CGameSprite@@QAEPAVCGameButtonList@@XZ'),
                  gib_orig=0x717620,
                  gib_ours=('map', '?GetInternalButtonList@CGameSprite@@QAEPAVCGameButtonList@@XZ'),
                  gsb_orig=0x716540,
                  gsb_ours=('map', '?GetSongsButtonList@CGameSprite@@QAEPAVCGameButtonList@@XZ')),
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    m, env = setup(side, pe, addrs, inp, conv='cdecl',
                   args=[('nIndex', 4, 'val'), ('nType', 4, 'val'),
                         ('pClass', 4, 'ref'), ('nDomain', 4, 'val'),
                         ('bItemUsages', 4, 'val')])
    m.set_arg('nIndex', 0, struct.pack('<i', inp.get('nIndex', 0)))
    m.set_arg('nType', 0, struct.pack('<i', inp.get('nType', 1)))
    m.set_arg('pClass', 0, struct.pack('<B', inp.get('nClass', 2)))
    m.set_arg('nDomain', 0, struct.pack('<I', inp.get('nDomain', 0)))
    m.set_arg('bItemUsages', 0, struct.pack('<I', inp.get('bItemUsages', 0)))

    if side == 'orig':
        off_opt = 0x4466
    else:
        import layout
        off_opt = (layout.our_offsets(env['pdb'], 'CInfGame')['m_cOptions'][0]
                   + layout.our_offsets(env['pdb'], 'CGameOptions')
                   ['m_bQuickItemMapping'][0])
    m.uc.mem_write(env['game'] + off_opt,
                   struct.pack('<i', inp.get('quickmap', 1)))

    stub_group_list(m, side, addrs, env)
    stub_array(m, side, addrs, env, inp)

    m.add_stub({'name': 'CGameSprite::GetItemUsages', 'kind': 'code',
                'addr': addrs['gbu_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, 0xFFFF, None, None],
                'default': {'ret': 0x1101}})
    m.add_stub({'name': 'CGameSprite::sub_717250', 'kind': 'code',
                'addr': addrs['q250_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, None],
                'default': {'ret': 0x1102}})
    m.add_stub({'name': 'CGameSprite::GetDomainQuickButtons', 'kind': 'code',
                'addr': addrs['gdq_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [None, 0, None],
                'default': {'ret': 0x1103}})
    m.add_stub({'name': 'CGameSprite::GetSpellQuickButtons', 'kind': 'code',
                'addr': addrs['gsq_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, 0],
                'default': {'ret': 0x1104}})
    m.add_stub({'name': 'CGameSprite::sub_716E80', 'kind': 'code',
                'addr': addrs['q6e80_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, None],
                'default': {'ret': 0x1105}})
    m.add_stub({'name': 'CGameSprite::GetInnateQuickButtons', 'kind': 'code',
                'addr': addrs['giq_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': 0x1106}})
    m.add_stub({'name': 'CGameSprite::GetInternalButtonList', 'kind': 'code',
                'addr': addrs['gib_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': 0x1107}})
    m.add_stub({'name': 'CGameSprite::GetSongsButtonList', 'kind': 'code',
                'addr': addrs['gsb_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': 0x1108}})
    return m


SETS = {
    'type0-null': dict(nType=0),
    'type7-null': dict(nType=7),
    'gate-closed': dict(nType=1, count=0),
    'item-usages': dict(nType=1, bItemUsages=1, nIndex=4),
    'item-plain': dict(nType=1, bItemUsages=0),
    'spell-cleric-domain': dict(nType=2, nClass=3, nDomain=1),
    'spell-cleric-nodomain': dict(nType=2, nClass=3, nDomain=0),
    'spell-wizard': dict(nType=2, nClass=11, nDomain=1),
    'item-slot-mapped': dict(nType=3, quickmap=1, bItemUsages=0, nIndex=2),
    'item-slot-unmapped': dict(nType=3, quickmap=0, bItemUsages=1, nIndex=2),
    'innate': dict(nType=4),
    'internal': dict(nType=5),
    'songs': dict(nType=6),
    'share-fail': dict(nType=6, rc=1),
    'retry-shared': dict(nType=5, rcs=[4, 0]),
}
