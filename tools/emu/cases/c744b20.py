"""0x744B20 CGameSprite::PlayDead() -> SHORT, the script action (exe end
0x744BFF, ret 0).

A creature not yet in DIE (5) or TWITCH (9) is sent CMessageSetSequence(DIE)
(0x744B32 je / 0x744B3F je: either pose skips it); on the action's first turn it
says its dying line; then the action's counter runs down (ACTION_NORMAL), and at
0 a CMessageSetSequence(AWAKE) ends it (ACTION_DONE).  Ours joined the two tests
with || until 2026-12-25, always true: 'dying' and 'twitching' DIFF on that
build.

The message's layout differs per side, so AddMessage records its fields.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CGameSprite::PlayDead',
    'short': 'PlayDead',
    'exe': 0x744B20,
    'ours': 'CGameSprite::PlayDead',
    'convention': 'thiscall',
    'this_class': 'CGameSprite',
    'this_size': 0x5400,
    'members': ('m_id', 'm_nSequence', 'm_actionCount', 'm_curAction'),
    'field_mapped': True,
    'strings': [],
    'extra': {
        'new_orig': 0x7FC95B,
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'add_orig': 0x4F7500,
        'add_ours': ('map', '?AddMessage@CMessageHandler@@QAEFPAVCMessage@@H@Z'),
        'sound_orig': 0x7011E0,
        'sound_ours': ('map', '?PlaySoundA@CGameSprite@@QAEXEHHH@Z'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'u16',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    msgs = [blk_alloc(0x20) for _ in range(2)]
    chitin = BLK_LO + 0xA000            # past the sentinels
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    off = ctx['off'][side]
    specific, msg = 0x52C - 0x476, dict(source=4, target=8, seq=0xC)
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        specific = layout.our_offsets(pdb, 'CAIAction')['m_specificID'][0]
        ms = layout.our_offsets(pdb, 'CMessageSetSequence')
        base = layout.our_offsets(pdb, 'CMessage')
        msg = dict(source=base['m_sourceId'][0], target=base['m_targetId'][0],
                   seq=ms['m_sequence'][0])
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.set_this(off['m_id'], struct.pack('<I', 0x1234))
    m.set_this(off['m_nSequence'], struct.pack('<H', inp['seq']))
    m.set_this(off['m_actionCount'], struct.pack('<H', inp.get('turn', 1)))
    m.set_this(off['m_curAction'] + specific,
               struct.pack('<i', inp.get('left', 5)))
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['new_' + side], 'conv': 'cdecl', 'nargs': 1,
                'pop': 0, 'inline_ok': True, 'default': {'ret': msgs[1]},
                'rets': msgs})

    def add(_m, raw):
        read = lambda k, n, f: struct.unpack(f, _m.uc.mem_read(raw[1] + msg[k], n))[0]
        return 0, ['sequence', read('source', 4, '<I'), read('target', 4, '<I'),
                   read('seq', 1, '<B'), raw[2]]

    m.add_stub({'name': 'AddMessage', 'kind': 'code',
                'addr': addrs['add_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'action': add})
    m.add_stub({'name': 'PlaySound', 'kind': 'code',
                'addr': addrs['sound_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16, 'arg_masks': [None, 0xFF, None, None, None],
                'default': {'ret': 0}})
    return m


SETS = {
    'standing': dict(seq=0),
    'dying': dict(seq=5),
    'twitching': dict(seq=9),
    'sleeping': dict(seq=10),
    'first-turn': dict(seq=0, turn=0),
    'first-turn-dying': dict(seq=5, turn=0),
    'last-turn': dict(seq=5, left=1),
    'over': dict(seq=9, left=0),
    'over-standing': dict(seq=1, left=0),
    'negative': dict(seq=9, left=-1),
}
