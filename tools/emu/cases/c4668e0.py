"""0x4668E0 CGameAIBase::SetMusic() -> SHORT.

Action-code tail (exe listing 0x4668e0-0x46690c): m_pArea
[this+0x12] NULL -> ax = image word 0x8485ca (ACTION_ERROR, -2);
else push m_specificID2 [this+0x530] then m_specificID [this+0x52c]
(the m_curAction fields at CAIAction+0xba/+0xb6) and call
CGameArea::SetSong 0x479cc0 on m_pArea; nonzero -> ax = image word
0x8485c4 (ACTION_DONE, -1), zero -> 0x8485ca again.  ours
(src/CGameAIBase.cpp:4697) states the same gate with the same
constants (src/CGameAIBase.cpp:44/58, the exe's image words); the
action-code words are compared through the u16 return value, not the
image addresses.  SetSong is stubbed both sides (real body walks the
area's song tables) with arg_masks pinning the declared widths:
slot SHORT / song BYTE -- ours casts before the call, the exe pushes
the raw action dwords, so the masks are exactly the observable
truncation contract.  m_curAction offsets are live-resolved ours-side
(nested_offset) and fold-asserted to the exe absolute 0x52c/0x530.
"""

import struct
from pathlib import Path

EXE_SETSONG = 0x479CC0          # CGameArea::SetSong(SHORT, BYTE)
EXE_ACTION_ID = 0x52C           # CGameAIBase::m_curAction.m_specificID
EXE_ACTION_ID2 = 0x530          # CGameAIBase::m_curAction.m_specificID2

CASE = {
    'name': 'CGameAIBase::SetMusic',
    'short': 'play-song action tail: area guard + SetSong boolean -> '
             'ACTION_DONE / ACTION_ERROR',
    'exe': 0x4668E0,
    'ours': 'CGameAIBase::SetMusic',
    'convention': 'thiscall',
    'this_class': 'CGameAIBase',
    'this_size': 0x598,
    'members': ('m_pArea', 'm_curAction'),
    'field_mapped': False,
    'extra': {
        'ss_orig': EXE_SETSONG,
        'ss_ours': ('map', '?SetSong@CGameArea@@QAEHFE@Z'),
    },
    'returns': 'u16',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])

    act_id, act_id2 = EXE_ACTION_ID, EXE_ACTION_ID2
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        act = layout.our_offsets(pdb, 'CGameAIBase')['m_curAction'][0]
        act_id = act + layout.nested_offset(pdb, 'CAIAction',
                                            ('m_specificID',))
        act_id2 = act + layout.nested_offset(pdb, 'CAIAction',
                                             ('m_specificID2',))
        assert act_id == EXE_ACTION_ID, hex(act_id)
        assert act_id2 == EXE_ACTION_ID2, hex(act_id2)

    m.add_stub({'name': 'CGameArea::SetSong', 'kind': 'code',
                'addr': addrs['ss_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'arg_masks': [None, 0xFFFF, 0xFF],
                'default': {'ret': inp['song_ret']}})

    area = 0 if inp['area'] is None else blk_alloc(0x10)
    m.set_this(off['m_pArea'], struct.pack('<I', area))
    m.set_this(act_id, struct.pack('<i', inp['slot']))
    m.set_this(act_id2, struct.pack('<i', inp['song']))
    return m


SETS = {
    # no area: ACTION_ERROR without touching SetSong
    'no-area': dict(area=None, slot=1, song=1, song_ret=1),
    # SetSong TRUE -> ACTION_DONE; slot/song carry garbage above the
    # declared SHORT/BYTE widths to pin the truncation contract
    'song-ok': dict(area=1, slot=0x18001, song=0x1FF, song_ret=1),
    # SetSong FALSE -> ACTION_ERROR; negative slot rides the SHORT width
    'song-fail': dict(area=1, slot=-7, song=0x100, song_ret=0),
    # nonzero-but-odd BOOLEAN is still TRUE
    'song-odd-true': dict(area=1, slot=0x2B, song=0x7F, song_ret=-1),
    # song 0 / slot 0 boundary values pass through unchanged
    'song-zero-args': dict(area=1, slot=0, song=0, song_ret=1),
}
