"""0x588820 CInfButtonArray::sub_588820(CButtonData*, BOOL bFlag) -- bard song.

Gate game/group count 0 -> FALSE; GetGroupLeader, GetDeny loop; non-SUCCESS
-> FALSE no release.  SUCCESS: master song lookup Find(buttonData->m_res,
&idx) && bFlag gates the body.  Silenced (derived or base generalState
STATE_SILENCED 0x1000): FeedBack(FEEDBACK_SILENCED 0x33,...),
SetModalState(0,0), selected button 100, game state 0, UpdateButtons.
Not silenced + modal state == 1: stop singing (SetModalState(0,0),
selected 100).  ReleaseDeny and return TRUE.

The start-singing arm (CSound ACT_01 + CMessageAddAction) is intentionally
undriven; its resource/sound machinery is host-bound.  Game/sprite blobs
live in mapped 'other' pages so their per-side state writes don't affect the
heap state compare; CInfButtonArray this offsets bridge via field_map.
"""

import struct
from pathlib import Path
from needstate_btn import common_extra, setup, stub_group_list, stub_array

CASE = {
    'name': 'CInfButtonArray::sub_588820',
    'short': 'BtnArray::sub_588820',
    'exe': 0x588820,
    'ours': ('map', '?sub_588820@CInfButtonArray@@QAEEPAVCButtonData@@H@Z'),
    'convention': 'thiscall',
    'this_class': 'CInfButtonArray',
    'this_size': 0x2000,
    'members': (),
    'field_mapped': True,
    'extra': dict(common_extra(),
                  find_orig=0x5CA160,
                  find_ours=('map', '?Find@CSpellResRefList@@QAE_NABVCResRef@@AAI@Z'),
                  sms_orig=0x71FC00,
                  sms_ours=('map', '?SetModalState@CGameSprite@@QAEXEH@Z'),
                  fb_orig=0x7349A0,
                  fb_ours=('map', '?FeedBack@CGameSprite@@QAEXGHHHHHH@Z'),
                  ub_orig=0x58A340,
                  ub_ours=('map', '?UpdateButtons@CInfButtonArray@@QAEHXZ')),
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    m, env = setup(side, pe, addrs, inp, conv='thiscall',
                   args=[('pButtonData', None, 'ref'), ('bFlag', 4, 'val')],
                   this_size=0x2000, other=True)
    m.set_arg('bFlag', 0, struct.pack('<i', inp.get('flag', 1)))
    stub_group_list(m, side, addrs, env, leader_id=inp.get('id', 0x2A))
    stub_array(m, side, addrs, env, inp, deny=True)

    pdb = env['pdb']
    if side == 'orig':
        off_der = 0x920
        off_base = 0x5BC
    else:
        import layout
        off_der = layout.nested_offset(pdb, 'CGameSprite',
                                       ('m_derivedStats', 'm_generalState'))
        off_base = layout.nested_offset(pdb, 'CGameSprite',
                                        ('m_baseStats', 'm_generalState'))
        off_modal = layout.our_offsets(pdb, 'CGameSprite')['m_nModalState'][0]
    if side == 'orig':
        off_modal = 0x4C53
    m.uc.mem_write(env['sprite'] + off_der,
                   struct.pack('<I', inp.get('derived_state', 0)))
    m.uc.mem_write(env['sprite'] + off_base,
                   struct.pack('<I', inp.get('base_state', 0)))
    m.uc.mem_write(env['sprite'] + off_modal,
                   struct.pack('<B', inp.get('modal', 1)))

    m.add_stub({'name': 'CSpellResRefList::Find', 'kind': 'code',
                'addr': addrs['find_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [0, None, 0],
                'arg_cstr': [None, True, None],
                'default': {'ret': inp.get('found', 1)}})
    m.add_stub({'name': 'CGameSprite::SetModalState', 'kind': 'code',
                'addr': addrs['sms_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [None, 0xFF, 0xFF],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CGameSprite::FeedBack', 'kind': 'code',
                'addr': addrs['fb_' + side], 'conv': 'thiscall',
                'nargs': 7, 'pop': 28,
                'arg_masks': [None] + [None] * 7,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CInfButtonArray::UpdateButtons', 'kind': 'code',
                'addr': addrs['ub_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': 0}})
    return m


SETS = {
    'gate-closed': dict(count=0),
    'find-false': dict(found=0),
    'flag-false': dict(flag=0, found=1),
    'modal-stop': dict(modal=1, found=1, flag=1),
    'silenced-derived': dict(modal=0, found=1, flag=1,
                             derived_state=0x1000),
    'silenced-base': dict(modal=0, found=1, flag=1, base_state=0x1000),
    'silenced-both': dict(modal=0, found=1, flag=1, derived_state=0x1000,
                          base_state=0x1000),
    'deny-fail': dict(rc=1, found=1),
    'retry-shared': dict(rcs=[4, 0], found=1, modal=1),
    'retry-denied': dict(rcs=[4, 5, 0], found=0),
}
