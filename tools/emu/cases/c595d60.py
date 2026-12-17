"""0x595D60 CInfButtonArray::sub_595D60(const BYTE& nClass) -- static cdecl.

Gate game/group count 0 -> FALSE.  Else GetGroupList -> id, delete[],
GetShare loop.  SUCCESS: switch on *pClass over the seven caster classes
(BARD 2, CLERIC 3, DRUID 4, PALADIN 7, RANGER 8, SORCERER 10, WIZARD 11):
GetSpells(pClass) -> dword [+0xFC] != 0; other classes leave FALSE.
ReleaseShare, return result.
"""

import struct
from needstate_btn import common_extra, setup, stub_group_list, stub_array

CASE = {
    'name': 'CInfButtonArray::sub_595D60',
    'short': 'BtnArray::sub_595D60',
    'exe': 0x595D60,
    'ours': ('map', '?sub_595D60@CInfButtonArray@@SAHABE@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': dict(common_extra(),
                  gspl_orig=0x724730,
                  gspl_ours=('map', '?GetSpells@CGameSprite@@QAEPAVCGameSpriteGroupedSpellList@@ABE@Z')),
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import blk_alloc
    m, env = setup(side, pe, addrs, inp, conv='cdecl',
                   args=[('pClass', 4, 'ref')])
    m.set_arg('pClass', 0, struct.pack('<B', inp.get('nClass', 2)))
    stub_group_list(m, side, addrs, env)
    stub_array(m, side, addrs, env, inp)
    spells = blk_alloc(0x120)
    if side == 'orig':
        off_hi = 0xFC
    else:
        import layout
        off_hi = layout.our_offsets(env['pdb'], 'CGameSpriteGroupedSpellList')['m_nHighestLevel'][0]
    m.uc.mem_write(spells + off_hi, struct.pack('<i', inp.get('highest', 1)))
    m.add_stub({'name': 'CGameSprite::GetSpells', 'kind': 'code',
                'addr': addrs['gspl_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, 0],
                'default': {'ret': spells}})
    return m


SETS = {
    'gate-closed': dict(count=0, nClass=2),
    'bard-has-spells': dict(count=1, id=0x11, nClass=2, highest=1),
    'cleric-none': dict(count=1, id=0x12, nClass=3, highest=0),
    'druid-has': dict(count=1, nClass=4, highest=3),
    'paladin-has': dict(count=1, nClass=7, highest=2),
    'ranger-has': dict(count=1, nClass=8, highest=1),
    'sorcerer-has': dict(count=1, nClass=10, highest=4),
    'wizard-has': dict(count=1, nClass=11, highest=5),
    'fighter-default': dict(count=1, nClass=1, highest=1),
    'class-zero-default': dict(count=1, nClass=0, highest=1),
    'class-12-default': dict(count=1, nClass=12, highest=1),
    'share-fail': dict(count=1, rc=1, nClass=2, highest=1),
    'retry-shared': dict(count=1, rcs=[4, 0], nClass=11, highest=0),
}
